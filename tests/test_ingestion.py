from datetime import date

import numpy as np
import pandas as pd
import pytest

from src import ingestion


class _FakeVariable:
    def __init__(self, values):
        self._values = np.asarray(values, dtype=float)

    def ValuesAsNumpy(self):
        return self._values


class _FakeDaily:
    def __init__(self, start_str: str, end_str: str, utc_offset: int, columns: dict):
        dates = pd.date_range(start=start_str, end=end_str, freq="D", tz="UTC")
        self._start = int(dates[0].timestamp()) - utc_offset
        self._end = int((dates[-1] + pd.Timedelta(days=1)).timestamp()) - utc_offset
        self._interval = 86400
        self._vars = [
            _FakeVariable(columns[col]) for col in ingestion.WEATHER_VALUE_COLUMNS
        ]

    def Time(self):
        return self._start

    def TimeEnd(self):
        return self._end

    def Interval(self):
        return self._interval

    def Variables(self, idx: int):
        return self._vars[idx]


class _FakeResponse:
    def __init__(self, start_str: str, end_str: str, utc_offset: int, columns: dict):
        self._offset = utc_offset
        self._daily = _FakeDaily(start_str, end_str, utc_offset, columns)

    def UtcOffsetSeconds(self):
        return self._offset

    def Daily(self):
        return self._daily


class _FakeClient:
    def __init__(self, builder):
        self._builder = builder
        self.calls = []

    def weather_api(self, url, params):
        self.calls.append((url, params))
        return [self._builder(params)]


def _constant_columns(n: int, temp_mean: float = 10.0, precip: float = 1.0) -> dict:
    return {
        "temperature_2m_mean": np.full(n, temp_mean),
        "temperature_2m_max": np.full(n, temp_mean + 5.0),
        "temperature_2m_min": np.full(n, temp_mean - 5.0),
        "precipitation_sum": np.full(n, precip),
        "daylight_duration": np.full(n, 36000.0),
        "sunshine_duration": np.full(n, 18000.0),
        "wind_speed_10m_max": np.full(n, 12.0),
        "wind_gusts_10m_max": np.full(n, 24.0),
    }


def _write_seed_csv(path, start: str, end: str, temp_mean: float = 10.0, legacy_order: bool = False):
    dates = pd.date_range(start=start, end=end, freq="D")
    cols = _constant_columns(len(dates), temp_mean=temp_mean)
    df = pd.DataFrame({"date": dates, **cols})
    df["year"] = df["date"].dt.year
    df["month"] = df["date"].dt.month
    df["day_of_year"] = df["date"].dt.dayofyear
    if legacy_order:
        order = [c for c in ingestion.CSV_COLUMNS if c not in ("month", "day_of_year")] + [
            "day_of_year",
            "month",
        ]
        df = df[order]
    else:
        df = df[ingestion.CSV_COLUMNS]
    df.to_csv(path, index=False, date_format="%Y-%m-%d")


def test_resolve_city_name_case_insensitive():
    assert ingestion.resolve_city_name("victoria") == "Victoria"
    assert ingestion.resolve_city_name(" CALGARY ") == "Calgary"
    with pytest.raises(ValueError, match="not in the supported CITIES list"):
        ingestion.resolve_city_name("Atlantis")


def test_delta_update_overlap_replaces_revised_rows_and_normalizes_columns(tmp_path):
    csv_path = tmp_path / "victoria.csv"
    _write_seed_csv(csv_path, "2026-07-01", "2026-07-10", temp_mean=15.0, legacy_order=True)

    def build_resp(params):
        dates = pd.date_range(params["start_date"], params["end_date"], freq="D")
        return _FakeResponse(
            params["start_date"],
            params["end_date"],
            utc_offset=-25200,
            columns=_constant_columns(len(dates), temp_mean=18.5, precip=0.5),
        )

    client = _FakeClient(build_resp)
    res = ingestion.ingest_city_data(
        "Victoria",
        data_dir=tmp_path,
        lag_days=5,
        overlap_days=3,
        use_cache=False,
        client=client,
        today=date(2026, 7, 20),  # target end = 2026-07-15
    )

    assert res["status"] == "updated"
    assert res["new_rows"] == 5
    assert res["total_rows"] == 15
    assert res["latest_date"] == "2026-07-15"
    # Requested 3-day overlap: 2026-07-08..2026-07-15
    assert client.calls[0][1]["start_date"] == "2026-07-08"
    assert client.calls[0][1]["end_date"] == "2026-07-15"

    updated = pd.read_csv(csv_path)
    assert list(updated.columns) == ingestion.CSV_COLUMNS
    # Before overlap kept old value; overlap & new dates got revised value
    assert updated.loc[updated["date"] == "2026-07-07", "temperature_2m_mean"].iloc[0] == 15.0
    assert updated.loc[updated["date"] == "2026-07-08", "temperature_2m_mean"].iloc[0] == 18.5
    assert updated.loc[updated["date"] == "2026-07-15", "temperature_2m_mean"].iloc[0] == 18.5
    # Ensure no leftover temporary files
    assert list(tmp_path.glob("*.tmp")) == []


def test_delta_update_preserves_existing_csv_on_api_error(tmp_path):
    csv_path = tmp_path / "calgary.csv"
    _write_seed_csv(csv_path, "2026-07-01", "2026-07-10", temp_mean=12.0)
    original_bytes = csv_path.read_bytes()

    class _BrokenClient:
        def weather_api(self, url, params):
            raise RuntimeError("network down")

    with pytest.raises(RuntimeError, match="network down"):
        ingestion.ingest_city_data(
            "Calgary",
            data_dir=tmp_path,
            lag_days=5,
            use_cache=False,
            client=_BrokenClient(),
            today=date(2026, 7, 20),
        )

    assert csv_path.read_bytes() == original_bytes
    assert list(tmp_path.glob("*.tmp")) == []


def test_delta_update_skips_when_up_to_date(tmp_path):
    csv_path = tmp_path / "halifax.csv"
    _write_seed_csv(csv_path, "2026-07-01", "2026-07-15")
    client = _FakeClient(lambda p: None)

    res = ingestion.ingest_city_data(
        "Halifax",
        data_dir=tmp_path,
        lag_days=5,
        use_cache=False,
        client=client,
        today=date(2026, 7, 20),
    )

    assert res["status"] == "up_to_date"
    assert len(client.calls) == 0


def test_delta_update_drops_unpublished_trailing_days(tmp_path):
    csv_path = tmp_path / "toronto.csv"
    _write_seed_csv(csv_path, "2026-07-01", "2026-07-10")

    def build_resp(params):
        dates = pd.date_range(params["start_date"], params["end_date"], freq="D")
        cols = _constant_columns(len(dates), temp_mean=22.0)
        # Last 2 days unpublished (daylight still populated)
        for key in ingestion.CORE_OBSERVED_COLUMNS:
            cols[key][-2:] = np.nan
        return _FakeResponse(params["start_date"], params["end_date"], -14400, cols)

    res = ingestion.ingest_city_data(
        "Toronto",
        data_dir=tmp_path,
        lag_days=2,
        overlap_days=0,
        use_cache=False,
        client=_FakeClient(build_resp),
        today=date(2026, 7, 17),  # target end = 2026-07-15, last 2 NaN -> ends 2026-07-13
    )

    assert res["status"] == "updated"
    assert res["latest_date"] == "2026-07-13"
    assert res["total_rows"] == 13


def test_ingest_all_cities_reports_failures_and_cli_exits_nonzero(tmp_path, monkeypatch):
    class _FailingClient:
        def weather_api(self, url, params):
            raise RuntimeError("boom")

    summary = ingestion.ingest_all_cities(
        cities=["Victoria", "Calgary"],
        data_dir=tmp_path,
        use_cache=False,
        bulk_sleep_seconds=0,
        delta_sleep_seconds=0,
        log_to_file=False,
        client=_FailingClient(),
        today=date(2026, 7, 20),
    )
    assert summary["success"] == 0
    assert summary["failures"] == 2

    monkeypatch.setattr(
        ingestion,
        "ingest_all_cities",
        lambda **kwargs: {"success": 0, "failures": 1, "results": []},
    )
    assert ingestion.main(["--city", "Victoria", "--no-cache", "--no-log-file"]) == 1


def test_check_data_status(tmp_path):
    _write_seed_csv(tmp_path / "victoria.csv", "2026-07-01", "2026-07-15")
    _write_seed_csv(tmp_path / "vancouver.csv", "2026-07-01", "2026-07-10", legacy_order=True)

    statuses = {
        s["city"]: s
        for s in ingestion.check_data_status(
            data_dir=tmp_path,
            lag_days=5,
            today=date(2026, 7, 20),
        )
    }
    assert statuses["Victoria"]["status"] == "up_to_date"
    assert statuses["Victoria"]["canonical_columns"] is True
    assert statuses["Vancouver"]["status"] == "stale"
    assert statuses["Vancouver"]["canonical_columns"] is False
    assert statuses["Calgary"]["status"] == "missing"


def test_delta_update_overlap_replaces_every_row_in_large_dataset(tmp_path):
    """Regression test: unstable sort_values must never let old overlap rows beat new ones."""
    csv_path = tmp_path / "victoria.csv"
    _write_seed_csv(csv_path, "2020-01-01", "2026-07-12", temp_mean=10.0)

    def build_resp(params):
        dates = pd.date_range(params["start_date"], params["end_date"], freq="D")
        return _FakeResponse(
            params["start_date"],
            params["end_date"],
            utc_offset=-25200,
            columns=_constant_columns(len(dates), temp_mean=19.25, precip=0.25),
        )

    res = ingestion.ingest_city_data(
        "Victoria",
        data_dir=tmp_path,
        lag_days=5,
        overlap_days=14,
        use_cache=False,
        client=_FakeClient(build_resp),
        today=date(2026, 7, 25),  # target end = 2026-07-20
    )
    assert res["status"] == "updated"
    updated = pd.read_csv(csv_path)
    overlap_slice = updated[updated["date"] >= "2026-06-29"]
    assert len(overlap_slice) == 22
    assert (overlap_slice["temperature_2m_mean"] == 19.25).all()
    assert updated["date"].is_monotonic_increasing


def test_ingestion_logger_isolated():
    assert ingestion.logger.propagate is False
