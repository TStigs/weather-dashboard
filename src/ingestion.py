import argparse
from datetime import date, timedelta
import logging
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path
import sys
import time
from typing import Dict, List, Optional, Sequence, Union

import pandas as pd

from src.validation import (
    CORE_OBSERVED_COLUMNS,
    WEATHER_VALUE_COLUMNS,
    configure_validation_logging,
    validate_weather_data,
)

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DATA_DIR = BASE_DIR / "data"
DEFAULT_CACHE_PATH = BASE_DIR / ".cache"
DEFAULT_INGESTION_LOG = BASE_DIR / "ingestion.log"

ARCHIVE_API_URL = "https://archive-api.open-meteo.com/v1/archive"
DEFAULT_START_DATE = "1980-01-01"
# ERA5 historical reanalysis typically lags ~5 days behind today
DEFAULT_LAG_DAYS = 5
# Re-fetch a short trailing window on delta runs so revised provisional days update
DEFAULT_OVERLAP_DAYS = 7
# Expire local HTTP cache after 24 hours so stale or provisional responses don't stick forever
DEFAULT_CACHE_TTL_SECONDS = 86400
BULK_THRESHOLD_DAYS = 365

CSV_COLUMNS = [
    "date",
    *WEATHER_VALUE_COLUMNS,
    "year",
    "month",
    "day_of_year",
]

# Supported Canadian cities with coordinates and local timezones
CITIES: Dict[str, Dict[str, Union[float, str]]] = {
    "Victoria": {
        "latitude": 48.4359,
        "longitude": -123.3516,
        "timezone": "America/Vancouver",
    },
    "Vancouver": {
        "latitude": 49.2827,
        "longitude": -123.1207,
        "timezone": "America/Vancouver",
    },
    "Calgary": {
        "latitude": 51.0447,
        "longitude": -114.0719,
        "timezone": "America/Edmonton",
    },
    "Toronto": {
        "latitude": 43.6532,
        "longitude": -79.3832,
        "timezone": "America/Toronto",
    },
    "Halifax": {
        "latitude": 44.6488,
        "longitude": -63.5752,
        "timezone": "America/Halifax",
    },
    "Penticton": {
        "latitude": 49.4991,
        "longitude": -119.5937,
        "timezone": "America/Vancouver",
    },
}

logger = logging.getLogger("weather.ingestion")
logger.setLevel(logging.INFO)
logger.propagate = False
if not logger.handlers:
    logger.addHandler(logging.NullHandler())

_CLIENT_CACHE: Dict[tuple, object] = {}


def configure_logging(
    log_to_file: bool = True,
    log_path: Optional[Path] = None,
) -> logging.Logger:
    """Configure stdout and optional rotating file handlers without side effects on import."""
    has_stream = any(
        type(h) is logging.StreamHandler for h in logger.handlers
    )
    if not has_stream:
        sh = logging.StreamHandler()
        sh.setFormatter(logging.Formatter("%(levelname)s: %(message)s"))
        logger.addHandler(sh)

    has_file = any(isinstance(h, RotatingFileHandler) for h in logger.handlers)
    if log_to_file and not has_file:
        target = Path(log_path) if log_path is not None else DEFAULT_INGESTION_LOG
        fh = RotatingFileHandler(target, maxBytes=1_000_000, backupCount=3)
        fh.setFormatter(
            logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")
        )
        logger.addHandler(fh)

    configure_validation_logging(log_to_file=log_to_file)
    return logger


def resolve_city_name(city_name: str) -> str:
    """Resolve a city name case-insensitively against CITIES."""
    lookup = {name.lower(): name for name in CITIES}
    key = city_name.strip().lower()
    if key not in lookup:
        raise ValueError(
            f"City '{city_name}' is not in the supported CITIES list: {list(CITIES.keys())}"
        )
    return lookup[key]


def get_openmeteo_client(
    use_cache: bool = True,
    expire_after: int = DEFAULT_CACHE_TTL_SECONDS,
    cache_path: Optional[Path] = None,
):
    """Lazily construct an Open-Meteo API client (avoids touching disk on import)."""
    resolved_cache = str(cache_path or DEFAULT_CACHE_PATH) if use_cache else None
    cache_key = (use_cache, expire_after, resolved_cache)
    if cache_key in _CLIENT_CACHE:
        return _CLIENT_CACHE[cache_key]

    import openmeteo_requests
    from retry_requests import retry

    if use_cache:
        import requests_cache

        base_session = requests_cache.CachedSession(
            resolved_cache,
            expire_after=expire_after,
        )
    else:
        import requests

        base_session = requests.Session()

    retry_session = retry(base_session, retries=5, backoff_factor=0.5)
    client = openmeteo_requests.Client(session=retry_session)
    _CLIENT_CACHE[cache_key] = client
    return client


def _is_rate_limit_error(exc: Exception) -> bool:
    msg = str(exc).lower()
    return "rate limit" in msg or "request limit exceeded" in msg or "429" in msg


def _atomic_write_csv(df: pd.DataFrame, csv_path: Path) -> None:
    """Write CSV to a sibling temp file and atomically swap into place."""
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = csv_path.parent / f".{csv_path.name}.{os.getpid()}.tmp"
    try:
        df[CSV_COLUMNS].to_csv(tmp_path, index=False, date_format="%Y-%m-%d")
        os.replace(tmp_path, csv_path)
    except Exception:
        if tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass
        raise


def fetch_from_api(
    city_name: str,
    start_date: str,
    end_date: str,
    *,
    client=None,
    use_cache: bool = True,
    max_rate_limit_retries: int = 2,
    rate_limit_wait_seconds: int = 65,
) -> pd.DataFrame:
    """
    Query the Open-Meteo Archive API for historical daily weather data of a city.
    Returns a DataFrame ordered by canonical CSV_COLUMNS.
    """
    canonical_city = resolve_city_name(city_name)
    city_info = CITIES[canonical_city]
    api_client = client if client is not None else get_openmeteo_client(use_cache=use_cache)

    logger.info(
        "Querying Open-Meteo API for %s from %s to %s",
        canonical_city,
        start_date,
        end_date,
    )

    params = {
        "latitude": city_info["latitude"],
        "longitude": city_info["longitude"],
        "start_date": start_date,
        "end_date": end_date,
        "daily": list(WEATHER_VALUE_COLUMNS),
        "timezone": city_info["timezone"],
    }

    responses = None
    for attempt in range(max_rate_limit_retries + 1):
        try:
            responses = api_client.weather_api(ARCHIVE_API_URL, params=params)
            break
        except Exception as exc:
            if _is_rate_limit_error(exc) and attempt < max_rate_limit_retries:
                logger.warning(
                    "Rate limit hit for %s (attempt %d/%d). Sleeping %ds before retry...",
                    canonical_city,
                    attempt + 1,
                    max_rate_limit_retries,
                    rate_limit_wait_seconds,
                )
                time.sleep(rate_limit_wait_seconds)
                continue
            raise

    if not responses:
        raise ValueError(f"No response received from Open-Meteo API for {canonical_city}")

    response = responses[0]
    daily = response.Daily()
    utc_offset = int(response.UtcOffsetSeconds())

    daily_data: Dict[str, object] = {
        "date": pd.date_range(
            start=pd.to_datetime(daily.Time() + utc_offset, unit="s", utc=True),
            end=pd.to_datetime(daily.TimeEnd() + utc_offset, unit="s", utc=True),
            freq=pd.Timedelta(seconds=daily.Interval()),
            inclusive="left",
        )
    }

    for idx, col in enumerate(WEATHER_VALUE_COLUMNS):
        daily_data[col] = daily.Variables(idx).ValuesAsNumpy()

    df = pd.DataFrame(data=daily_data)
    df["date"] = pd.to_datetime(df["date"]).dt.tz_localize(None).dt.normalize()
    df["year"] = df["date"].dt.year.astype(int)
    df["month"] = df["date"].dt.month.astype(int)
    df["day_of_year"] = df["date"].dt.dayofyear.astype(int)

    return df[CSV_COLUMNS]


def ingest_city_data(
    city_name: str,
    force_rebuild: bool = False,
    *,
    data_dir: Union[str, Path] = DEFAULT_DATA_DIR,
    lag_days: int = DEFAULT_LAG_DAYS,
    overlap_days: int = DEFAULT_OVERLAP_DAYS,
    use_cache: bool = True,
    client=None,
    today: Optional[date] = None,
) -> Dict[str, object]:
    """
    Perform safe bulk or incremental ingestion for a single city.

    - Preserves the existing CSV untouched if fetching or validation fails.
    - Re-fetches a small overlap window on delta runs and keeps the newer rows
      so revised recent ERA5 reanalysis values replace provisional data.
    - Writes atomically with canonical column ordering.
    """
    if lag_days < 0:
        raise ValueError("lag_days must be >= 0")
    if overlap_days < 0:
        raise ValueError("overlap_days must be >= 0")

    canonical_city = resolve_city_name(city_name)
    out_dir = Path(data_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / f"{canonical_city.lower()}.csv"

    ref_today = today if today is not None else date.today()
    target_end = ref_today - timedelta(days=lag_days)
    target_end_str = target_end.isoformat()
    earliest_start = date.fromisoformat(DEFAULT_START_DATE)

    df_existing: Optional[pd.DataFrame] = None
    if csv_path.exists() and csv_path.stat().st_size > 0 and not force_rebuild:
        try:
            df_existing = pd.read_csv(csv_path)
            df_existing["date"] = pd.to_datetime(df_existing["date"]).dt.normalize()
        except Exception as exc:
            logger.error(
                "Error reading existing CSV for %s (%s): %s. Will perform bulk rebuild (keeping old file until replacement validates).",
                canonical_city,
                csv_path,
                exc,
            )
            df_existing = None

    if df_existing is not None and not df_existing.empty:
        latest_date = df_existing["date"].max().date()
        logger.info("%s has existing data through %s", canonical_city, latest_date.isoformat())

        if latest_date >= target_end:
            logger.info(
                "%s is already up to date (latest: %s, target: %s).",
                canonical_city,
                latest_date.isoformat(),
                target_end_str,
            )
            return {
                "city": canonical_city,
                "status": "up_to_date",
                "requested_days": 0,
                "new_rows": 0,
                "total_rows": len(df_existing),
                "latest_date": latest_date.isoformat(),
            }

        if overlap_days > 0:
            delta_start = max(
                earliest_start,
                latest_date - timedelta(days=overlap_days - 1),
            )
        else:
            delta_start = latest_date + timedelta(days=1)

        delta_start_str = delta_start.isoformat()
        requested_days = (target_end - delta_start).days + 1

        try:
            df_new = fetch_from_api(
                canonical_city,
                delta_start_str,
                target_end_str,
                client=client,
                use_cache=use_cache,
            )
            df_new_validated = validate_weather_data(df_new, canonical_city)
            if df_new_validated.empty:
                logger.warning(
                    "No valid published data returned for %s between %s and %s; keeping existing dataset unchanged.",
                    canonical_city,
                    delta_start_str,
                    target_end_str,
                )
                return {
                    "city": canonical_city,
                    "status": "no_new_data",
                    "requested_days": requested_days,
                    "new_rows": 0,
                    "total_rows": len(df_existing),
                    "latest_date": latest_date.isoformat(),
                }

            df_existing_dedup = df_existing.drop_duplicates(subset=["date"], keep="last")
            df_combined = pd.concat(
                [df_existing_dedup, df_new_validated],
                ignore_index=True,
            )
            df_combined["date"] = pd.to_datetime(df_combined["date"]).dt.normalize()
            df_combined = (
                df_combined.drop_duplicates(subset=["date"], keep="last")
                .sort_values("date", kind="mergesort")
                .reset_index(drop=True)
            )
            df_combined["year"] = df_combined["date"].dt.year.astype(int)
            df_combined["month"] = df_combined["date"].dt.month.astype(int)
            df_combined["day_of_year"] = df_combined["date"].dt.dayofyear.astype(int)

            if len(df_combined) < len(df_existing_dedup):
                raise ValueError(
                    f"Refusing to shrink {canonical_city} dataset from {len(df_existing_dedup)} to {len(df_combined)} rows."
                )

            _atomic_write_csv(df_combined, csv_path)
            new_rows = len(df_combined) - len(df_existing_dedup)
            new_latest = df_combined["date"].max().date().isoformat()
            logger.info(
                "Updated %s: +%d new row(s), %d refreshed window row(s), total %d rows (through %s).",
                canonical_city,
                new_rows,
                len(df_new_validated) - new_rows,
                len(df_combined),
                new_latest,
            )
            return {
                "city": canonical_city,
                "status": "updated",
                "requested_days": requested_days,
                "new_rows": new_rows,
                "total_rows": len(df_combined),
                "latest_date": new_latest,
            }
        except Exception as exc:
            logger.error("Failed delta ingestion for %s: %s", canonical_city, exc)
            raise

    # Bulk ingestion (new file, corrupt file, or --force)
    requested_days = (target_end - earliest_start).days + 1
    logger.info(
        "Performing bulk ingestion for %s from %s to %s",
        canonical_city,
        DEFAULT_START_DATE,
        target_end_str,
    )
    try:
        df_bulk = fetch_from_api(
            canonical_city,
            DEFAULT_START_DATE,
            target_end_str,
            client=client,
            use_cache=use_cache,
        )
        df_validated = validate_weather_data(df_bulk, canonical_city)
        if df_validated.empty:
            raise ValueError(
                f"Bulk ingestion returned zero valid rows for {canonical_city}."
            )
        df_validated = (
            df_validated.drop_duplicates(subset=["date"], keep="last")
            .sort_values("date", kind="mergesort")
            .reset_index(drop=True)
        )
        _atomic_write_csv(df_validated, csv_path)
        new_latest = df_validated["date"].max().date().isoformat()
        logger.info(
            "Wrote bulk weather data (%d rows, through %s) to %s",
            len(df_validated),
            new_latest,
            csv_path,
        )
        return {
            "city": canonical_city,
            "status": "rebuilt",
            "requested_days": requested_days,
            "new_rows": len(df_validated),
            "total_rows": len(df_validated),
            "latest_date": new_latest,
        }
    except Exception as exc:
        logger.error("Failed bulk ingestion for %s: %s", canonical_city, exc)
        raise


def ingest_all_cities(
    force_rebuild: bool = False,
    *,
    cities: Optional[Sequence[str]] = None,
    data_dir: Union[str, Path] = DEFAULT_DATA_DIR,
    lag_days: int = DEFAULT_LAG_DAYS,
    overlap_days: int = DEFAULT_OVERLAP_DAYS,
    use_cache: bool = True,
    bulk_sleep_seconds: int = 30,
    delta_sleep_seconds: int = 2,
    log_to_file: bool = True,
    client=None,
    today: Optional[date] = None,
) -> Dict[str, object]:
    """
    Ingest weather data for all (or selected) supported cities.
    Captures per-city failures so remaining cities still update, and returns a summary.
    """
    configure_logging(log_to_file=log_to_file)

    target_cities = (
        [resolve_city_name(c) for c in cities] if cities else list(CITIES.keys())
    )
    logger.info(
        "Starting weather data ingestion for %d city/cities: %s",
        len(target_cities),
        ", ".join(target_cities),
    )

    success_count = 0
    failure_count = 0
    results: List[Dict[str, object]] = []

    for idx, city in enumerate(target_cities):
        is_last = idx == len(target_cities) - 1
        try:
            result = ingest_city_data(
                city,
                force_rebuild=force_rebuild,
                data_dir=data_dir,
                lag_days=lag_days,
                overlap_days=overlap_days,
                use_cache=use_cache,
                client=client,
                today=today,
            )
            results.append(result)
            success_count += 1

            requested_days = int(result["requested_days"])
            if not is_last and requested_days > 0:
                pause = (
                    bulk_sleep_seconds
                    if requested_days > BULK_THRESHOLD_DAYS
                    else delta_sleep_seconds
                )
                if pause > 0:
                    logger.info("Sleeping %ds to respect API rate limits...", pause)
                    time.sleep(pause)
        except Exception as exc:
            logger.error("Ingestion failed for city %s: %s", city, exc)
            results.append({"city": city, "status": "failed", "error": str(exc)})
            failure_count += 1
            if not is_last and bulk_sleep_seconds > 0:
                logger.info(
                    "Sleeping %ds after failure before next city...",
                    bulk_sleep_seconds,
                )
                time.sleep(bulk_sleep_seconds)

    logger.info(
        "Ingestion completed. Success: %d, Failures: %d",
        success_count,
        failure_count,
    )
    return {
        "success": success_count,
        "failures": failure_count,
        "results": results,
    }


def check_data_status(
    data_dir: Union[str, Path] = DEFAULT_DATA_DIR,
    lag_days: int = DEFAULT_LAG_DAYS,
    today: Optional[date] = None,
) -> List[Dict[str, object]]:
    """Return read-only freshness and integrity metadata for all supported cities."""
    out_dir = Path(data_dir)
    ref_today = today if today is not None else date.today()
    target_end = ref_today - timedelta(days=lag_days)
    statuses: List[Dict[str, object]] = []

    for city in CITIES:
        csv_path = out_dir / f"{city.lower()}.csv"
        if not csv_path.exists() or csv_path.stat().st_size < 100:
            statuses.append(
                {
                    "city": city,
                    "status": "missing",
                    "rows": 0,
                    "min_date": None,
                    "max_date": None,
                    "core_nulls": 0,
                    "duplicate_dates": 0,
                    "canonical_columns": False,
                }
            )
            continue

        try:
            df = pd.read_csv(csv_path)
            dates = pd.to_datetime(df["date"], errors="coerce").dt.normalize()
            if df.empty or dates.isna().any():
                raise ValueError("empty dataset or unparseable dates")
            min_d = dates.min().date()
            max_d = dates.max().date()
            core_nulls = int(df[CORE_OBSERVED_COLUMNS].isna().sum().sum())
            dup_dates = int(dates.duplicated().sum())
            canonical = list(df.columns) == CSV_COLUMNS
            state = "up_to_date" if max_d >= target_end else "stale"
            statuses.append(
                {
                    "city": city,
                    "status": state,
                    "rows": len(df),
                    "min_date": min_d.isoformat(),
                    "max_date": max_d.isoformat(),
                    "core_nulls": core_nulls,
                    "duplicate_dates": dup_dates,
                    "canonical_columns": canonical,
                }
            )
        except Exception as exc:
            statuses.append(
                {
                    "city": city,
                    "status": "corrupt",
                    "error": str(exc),
                    "rows": 0,
                    "min_date": None,
                    "max_date": None,
                    "core_nulls": 0,
                    "duplicate_dates": 0,
                    "canonical_columns": False,
                }
            )

    return statuses


def _build_parser() -> argparse.ArgumentParser:
    city_names = ", ".join(CITIES.keys())
    parser = argparse.ArgumentParser(
        description=f"Ingest and verify historical weather data for: {city_names}."
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help=f"Force full rebuild from {DEFAULT_START_DATE}.",
    )
    parser.add_argument(
        "--city",
        action="append",
        dest="cities",
        help="Update only the specified city (case-insensitive; repeatable).",
    )
    parser.add_argument(
        "--lag-days",
        type=int,
        default=DEFAULT_LAG_DAYS,
        help=f"Archive lag days before today (default: {DEFAULT_LAG_DAYS}).",
    )
    parser.add_argument(
        "--overlap-days",
        type=int,
        default=DEFAULT_OVERLAP_DAYS,
        help=f"Trailing days re-fetched on delta updates (default: {DEFAULT_OVERLAP_DAYS}).",
    )
    parser.add_argument(
        "--no-cache",
        action="store_true",
        help="Disable local SQLite HTTP response cache.",
    )
    parser.add_argument(
        "--no-log-file",
        action="store_true",
        help="Log only to stdout/stderr without writing local .log files.",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Inspect local CSV freshness and integrity without calling the API.",
    )
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.check:
        statuses = check_data_status(lag_days=args.lag_days)
        has_error = False
        for item in statuses:
            status = item["status"]
            if status in ("missing", "corrupt") or item["duplicate_dates"] > 0:
                has_error = True
            print(
                f"{item['city']:<12} status={status:<10} rows={item['rows']:<6} "
                f"range={item['min_date']}..{item['max_date']} "
                f"core_nulls={item['core_nulls']} dups={item['duplicate_dates']} "
                f"canonical_cols={item['canonical_columns']}"
            )
        return 1 if has_error else 0

    summary = ingest_all_cities(
        force_rebuild=args.force,
        cities=args.cities,
        lag_days=args.lag_days,
        overlap_days=args.overlap_days,
        use_cache=not args.no_cache,
        log_to_file=not args.no_log_file,
    )
    return 1 if summary["failures"] > 0 else 0


if __name__ == "__main__":
    sys.exit(main())
