import numpy as np
import pandas as pd
import pytest

from src.validation import logger as validation_logger
from src.validation import validate_weather_data


def _make_df(days: int = 10, start: str = "2026-01-01") -> pd.DataFrame:
    dates = pd.date_range(start=start, periods=days, freq="D")
    return pd.DataFrame(
        {
            "date": dates,
            "temperature_2m_mean": np.linspace(5.0, 14.0, days),
            "temperature_2m_max": np.linspace(10.0, 19.0, days),
            "temperature_2m_min": np.linspace(0.0, 9.0, days),
            "precipitation_sum": np.ones(days) * 2.0,
            "daylight_duration": np.ones(days) * 32000.0,
            "sunshine_duration": np.ones(days) * 18000.0,
            "wind_speed_10m_max": np.ones(days) * 15.0,
            "wind_gusts_10m_max": np.ones(days) * 30.0,
        }
    )


def test_missing_required_column_raises():
    df = _make_df(5).drop(columns=["precipitation_sum"])
    with pytest.raises(ValueError, match="Missing required column"):
        validate_weather_data(df, "Victoria")


def test_invalid_date_raises():
    df = _make_df(5)
    df["date"] = df["date"].astype(str)
    df.loc[2, "date"] = "not-a-date"
    with pytest.raises(ValueError, match="invalid or null date"):
        validate_weather_data(df, "Victoria")


def test_trailing_unpublished_rows_dropped_even_with_daylight():
    df = _make_df(7)
    # Simulate Open-Meteo unpublished trailing days: daylight populated, observed NaN
    for col in [
        "temperature_2m_mean",
        "temperature_2m_max",
        "temperature_2m_min",
        "precipitation_sum",
        "sunshine_duration",
        "wind_speed_10m_max",
        "wind_gusts_10m_max",
    ]:
        df.loc[5:6, col] = np.nan

    cleaned = validate_weather_data(df, "Victoria")
    assert len(cleaned) == 5
    assert cleaned["date"].max().strftime("%Y-%m-%d") == "2026-01-05"


def test_all_unpublished_rows_returns_empty():
    df = _make_df(3)
    for col in [
        "temperature_2m_mean",
        "temperature_2m_max",
        "temperature_2m_min",
        "precipitation_sum",
    ]:
        df[col] = np.nan

    cleaned = validate_weather_data(df, "Victoria")
    assert cleaned.empty


def test_internal_short_gap_interpolated_but_leading_edge_not_extrapolated():
    df = _make_df(8)
    expected_temp = float(df.loc[3, "temperature_2m_mean"])
    # 1-day internal gap should be interpolated
    df.loc[3, "temperature_2m_mean"] = np.nan
    # Leading edge missing value should NOT be backward-filled
    df.loc[0, "sunshine_duration"] = np.nan

    cleaned = validate_weather_data(df, "Victoria", max_interp_gap=3)
    assert np.isclose(cleaned.loc[3, "temperature_2m_mean"], expected_temp)
    assert pd.isna(cleaned.loc[0, "sunshine_duration"])


def test_long_internal_gap_respects_limit():
    df = _make_df(10)
    df.loc[2:6, "precipitation_sum"] = np.nan  # 5-day gap > limit=2
    cleaned = validate_weather_data(df, "Victoria", max_interp_gap=2)
    assert cleaned["precipitation_sum"].isna().sum() == 3


def test_physical_bounds_clamped():
    df = _make_df(4)
    df.loc[0, "precipitation_sum"] = -1.5
    df.loc[1, "wind_speed_10m_max"] = -4.0
    df.loc[1, "wind_gusts_10m_max"] = -8.0
    df.loc[2, "sunshine_duration"] = 90000.0
    df.loc[3, "daylight_duration"] = -100.0

    cleaned = validate_weather_data(df, "Victoria")
    assert cleaned.loc[0, "precipitation_sum"] == 0.0
    assert cleaned.loc[1, "wind_speed_10m_max"] == 0.0
    assert cleaned.loc[1, "wind_gusts_10m_max"] == 0.0
    assert cleaned.loc[2, "sunshine_duration"] == 86400.0
    assert cleaned.loc[3, "daylight_duration"] == 0.0


def test_validation_logger_does_not_propagate():
    assert validation_logger.propagate is False
