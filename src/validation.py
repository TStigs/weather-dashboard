import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Optional

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_VALIDATION_LOG = BASE_DIR / "data_validation.log"

CORE_OBSERVED_COLUMNS = [
    "temperature_2m_mean",
    "temperature_2m_max",
    "temperature_2m_min",
    "precipitation_sum",
]

WEATHER_VALUE_COLUMNS = [
    "temperature_2m_mean",
    "temperature_2m_max",
    "temperature_2m_min",
    "precipitation_sum",
    "daylight_duration",
    "sunshine_duration",
    "wind_speed_10m_max",
    "wind_gusts_10m_max",
]

REQUIRED_COLUMNS = ["date", *WEATHER_VALUE_COLUMNS]

logger = logging.getLogger("weather.validation")
logger.setLevel(logging.INFO)
logger.propagate = False
if not logger.handlers:
    logger.addHandler(logging.NullHandler())


def configure_validation_logging(
    log_to_file: bool = True,
    log_path: Optional[Path] = None,
) -> logging.Logger:
    """Configure dedicated validation logging without touching the root logger."""
    # Remove previously added non-Null handlers only if reconfiguring file path
    has_file_handler = any(
        isinstance(h, RotatingFileHandler) for h in logger.handlers
    )
    if log_to_file and not has_file_handler:
        target = Path(log_path) if log_path is not None else DEFAULT_VALIDATION_LOG
        fh = RotatingFileHandler(target, maxBytes=1_000_000, backupCount=3)
        fh.setFormatter(
            logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")
        )
        logger.addHandler(fh)
    return logger


def _normalize_dates(series: pd.Series) -> pd.Series:
    """Convert a date series to timezone-naive midnight timestamps."""
    dt = pd.to_datetime(series, errors="coerce")
    if getattr(dt.dt, "tz", None) is not None:
        dt = dt.dt.tz_localize(None)
    return dt.dt.normalize()


def drop_trailing_empty_rows(df: pd.DataFrame, city_name: str) -> pd.DataFrame:
    """
    Drop trailing rows where all core observed weather variables are NaN.

    Open-Meteo still populates astronomical daylight_duration for recent dates
    whose ERA5 reanalysis variables have not yet been published; trimming those
    rows prevents forward-filling unpublished days into the historical archive.
    """
    if df.empty:
        return df.copy()

    df = df.sort_values("date").reset_index(drop=True)
    has_observed = df[CORE_OBSERVED_COLUMNS].notna().any(axis=1)

    if not has_observed.any():
        logger.warning(
            "City %s: All %d fetched rows are missing core observed weather values; dropping.",
            city_name,
            len(df),
        )
        return df.iloc[0:0].copy()

    last_valid_pos = int(has_observed[has_observed].index.max())
    dropped = len(df) - 1 - last_valid_pos
    if dropped > 0:
        first_dropped = df.loc[last_valid_pos + 1, "date"].strftime("%Y-%m-%d")
        last_dropped = df.loc[len(df) - 1, "date"].strftime("%Y-%m-%d")
        logger.warning(
            "City %s: Dropped %d trailing unpublished row(s) (%s to %s) with missing observed values.",
            city_name,
            dropped,
            first_dropped,
            last_dropped,
        )
        return df.iloc[: last_valid_pos + 1].copy()

    return df


def validate_weather_data(
    df: pd.DataFrame,
    city_name: str,
    max_interp_gap: int = 3,
) -> pd.DataFrame:
    """
    Validate weather data columns, trim unpublished trailing rows, interpolate
    short internal gaps, check physical bounds, and clamp impossible negatives
    or >24h durations. Returns a cleaned DataFrame sorted by date.
    """
    df = df.copy()

    # 1. Required columns check
    missing_cols = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_cols:
        msg = f"City {city_name}: Missing required column(s) {missing_cols} in fetched data."
        logger.error(msg)
        raise ValueError(msg)

    if df.empty:
        return df

    # 2. Normalize and validate dates
    df["date"] = _normalize_dates(df["date"])
    if df["date"].isna().any():
        bad_count = int(df["date"].isna().sum())
        msg = f"City {city_name}: Found {bad_count} invalid or null date value(s)."
        logger.error(msg)
        raise ValueError(msg)

    # 3. Drop unpublished trailing rows before interpolation
    df = drop_trailing_empty_rows(df, city_name)
    if df.empty:
        return df

    # 4. Ensure no core observed column is completely empty
    empty_core = [
        col for col in CORE_OBSERVED_COLUMNS if df[col].isna().all()
    ]
    if empty_core:
        msg = f"City {city_name}: Core column(s) {empty_core} are entirely NaN."
        logger.error(msg)
        raise ValueError(msg)

    # 5. Interpolate only short *internal* gaps (never extrapolate edges)
    total_nans = int(df[WEATHER_VALUE_COLUMNS].isna().sum().sum())
    if total_nans > 0:
        logger.warning(
            "City %s: Found %d missing value(s). Interpolating internal gaps up to %d day(s).",
            city_name,
            total_nans,
            max_interp_gap,
        )
        for col in WEATHER_VALUE_COLUMNS:
            if df[col].isna().any():
                missing_dates = (
                    df.loc[df[col].isna(), "date"]
                    .dt.strftime("%Y-%m-%d")
                    .tolist()
                )
                sample = missing_dates[:10]
                suffix = "..." if len(missing_dates) > 10 else ""
                logger.info(
                    "City %s: Column '%s' missing %d value(s) on %s%s",
                    city_name,
                    col,
                    len(missing_dates),
                    sample,
                    suffix,
                )
                df[col] = df[col].interpolate(
                    method="linear",
                    limit=max_interp_gap,
                    limit_area="inside",
                )

        remaining_nans = int(df[WEATHER_VALUE_COLUMNS].isna().sum().sum())
        if remaining_nans > 0:
            logger.warning(
                "City %s: %d missing value(s) remain after short-gap internal interpolation.",
                city_name,
                remaining_nans,
            )

    # 6. Value bounds checks
    # Temperature bounds: -60.0°C to 55.0°C (warn only; preserve real extremes)
    temp_cols = ["temperature_2m_mean", "temperature_2m_max", "temperature_2m_min"]
    for col in temp_cols:
        outliers = df[(df[col] < -60.0) | (df[col] > 55.0)]
        for _, row in outliers.iterrows():
            logger.warning(
                "City %s: Extreme temperature on %s in '%s': %.2f°C",
                city_name,
                row["date"].strftime("%Y-%m-%d"),
                col,
                row[col],
            )

    # Temperature consistency checks (tolerance accounts for float32 rounding)
    tol = 1e-4
    temp_mismatch = df[df["temperature_2m_max"] + tol < df["temperature_2m_min"]]
    for _, row in temp_mismatch.iterrows():
        logger.warning(
            "City %s: Temperature inversion on %s: Max (%.2f°C) < Min (%.2f°C).",
            city_name,
            row["date"].strftime("%Y-%m-%d"),
            row["temperature_2m_max"],
            row["temperature_2m_min"],
        )

    mean_outside = df[
        (df["temperature_2m_mean"] > df["temperature_2m_max"] + tol)
        | (df["temperature_2m_mean"] < df["temperature_2m_min"] - tol)
    ]
    for _, row in mean_outside.iterrows():
        logger.warning(
            "City %s: Mean temperature outside [min, max] on %s: min=%.2f, mean=%.2f, max=%.2f°C.",
            city_name,
            row["date"].strftime("%Y-%m-%d"),
            row["temperature_2m_min"],
            row["temperature_2m_mean"],
            row["temperature_2m_max"],
        )

    # Precipitation bounds: must be >= 0
    neg_precip_mask = df["precipitation_sum"] < 0
    if neg_precip_mask.any():
        for _, row in df[neg_precip_mask].iterrows():
            logger.warning(
                "City %s: Negative precipitation (%.3f mm) on %s. Clamping to 0.",
                city_name,
                row["precipitation_sum"],
                row["date"].strftime("%Y-%m-%d"),
            )
        df.loc[neg_precip_mask, "precipitation_sum"] = 0.0

    # Wind speed bounds: must be >= 0
    for col in ["wind_speed_10m_max", "wind_gusts_10m_max"]:
        neg_wind_mask = df[col] < 0
        if neg_wind_mask.any():
            for _, row in df[neg_wind_mask].iterrows():
                logger.warning(
                    "City %s: Negative wind speed in '%s' (%.3f km/h) on %s. Clamping to 0.",
                    city_name,
                    col,
                    row[col],
                    row["date"].strftime("%Y-%m-%d"),
                )
            df.loc[neg_wind_mask, col] = 0.0

    # Daylight and sunshine duration bounds: 0 to 86400 seconds (24 hours)
    for col in ["daylight_duration", "sunshine_duration"]:
        neg_dur_mask = df[col] < 0
        if neg_dur_mask.any():
            for _, row in df[neg_dur_mask].iterrows():
                logger.warning(
                    "City %s: Negative duration in '%s' (%.1f s) on %s. Clamping to 0.",
                    city_name,
                    col,
                    row[col],
                    row["date"].strftime("%Y-%m-%d"),
                )
            df.loc[neg_dur_mask, col] = 0.0

        over_dur_mask = df[col] > 86400.0
        if over_dur_mask.any():
            for _, row in df[over_dur_mask].iterrows():
                logger.warning(
                    "City %s: Duration > 24h in '%s' (%.1f s) on %s. Clamping to 86400.",
                    city_name,
                    col,
                    row[col],
                    row["date"].strftime("%Y-%m-%d"),
                )
            df.loc[over_dur_mask, col] = 86400.0

    # 7. Ensure calendar columns match normalized dates
    df["year"] = df["date"].dt.year.astype(int)
    df["month"] = df["date"].dt.month.astype(int)
    df["day_of_year"] = df["date"].dt.dayofyear.astype(int)

    return df.reset_index(drop=True)
