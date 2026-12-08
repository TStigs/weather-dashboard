import calendar
from typing import Dict, Optional, Tuple

import numpy as np
import pandas as pd


def calculate_climatology(df: pd.DataFrame, baseline_years: list) -> pd.DataFrame:
    """
    Compute daily climatology (historical averages) for temperature, precipitation,
    and sunshine duration over a specified range of baseline years.

    Returns a DataFrame with columns:
      - day_of_year
      - temp_climatology
      - precip_climatology
      - sunshine_climatology
    """
    df_baseline = df[df["year"].isin(baseline_years)].copy()

    climatology = (
        df_baseline.groupby("day_of_year")
        .agg(
            {
                "temperature_2m_mean": "mean",
                "precipitation_sum": "mean",
                "sunshine_duration": "mean",
            }
        )
        .reset_index()
        .rename(
            columns={
                "temperature_2m_mean": "temp_climatology",
                "precipitation_sum": "precip_climatology",
                "sunshine_duration": "sunshine_climatology",
            }
        )
    )
    return climatology


def calculate_rolling_anomalies(
    df: pd.DataFrame,
    target_year: int,
    climatology: pd.DataFrame,
    window: int = 30,
) -> pd.DataFrame:
    """
    Compute anomalies (deviations from climatology) for a target year using
    centered rolling averages for both target year values and climatology.
    """
    recent_df = df[df["year"] == target_year].sort_values("date").copy()

    if recent_df.empty:
        return pd.DataFrame()

    recent_df["temp_roll"] = (
        recent_df["temperature_2m_mean"].rolling(window, center=True).mean()
    )
    recent_df["precip_roll"] = (
        recent_df["precipitation_sum"].rolling(window, center=True).mean()
    )

    clim_copy = climatology.sort_values("day_of_year").copy()
    clim_copy["temp_clim_roll"] = (
        clim_copy["temp_climatology"].rolling(window, center=True).mean()
    )
    clim_copy["precip_clim_roll"] = (
        clim_copy["precip_climatology"].rolling(window, center=True).mean()
    )

    comparison = recent_df.merge(
        clim_copy[["day_of_year", "temp_clim_roll", "precip_clim_roll"]],
        on="day_of_year",
        how="left",
    )

    comparison["temp_anomaly_roll"] = (
        comparison["temp_roll"] - comparison["temp_clim_roll"]
    )
    comparison["precip_anomaly_roll"] = (
        comparison["precip_roll"] - comparison["precip_clim_roll"]
    )

    return comparison


def calculate_monthly_precipitation_comparison(
    df: pd.DataFrame,
    target_year: int,
    baseline_years: list,
) -> pd.DataFrame:
    """
    Compare total monthly precipitation of a target year with the historical
    average monthly totals over baseline_years.

    Returns NaN for percent_diff when baseline monthly climatology is 0.
    """
    df_baseline = df[df["year"].isin(baseline_years)].copy()
    df_target = df[df["year"] == target_year].copy()

    if df_target.empty:
        return pd.DataFrame()

    monthly_hist_totals = (
        df_baseline.groupby(["year", "month"])["precipitation_sum"]
        .sum()
        .reset_index()
    )

    monthly_climatology = (
        monthly_hist_totals.groupby("month")["precipitation_sum"]
        .mean()
        .reset_index()
        .rename(columns={"precipitation_sum": "precip_climatology"})
    )

    monthly_target = (
        df_target.groupby("month")["precipitation_sum"]
        .sum()
        .reset_index()
        .rename(columns={"precipitation_sum": "precip_target"})
    )

    comparison = monthly_target.merge(monthly_climatology, on="month", how="left")
    comparison["difference_mm"] = (
        comparison["precip_target"] - comparison["precip_climatology"]
    )
    safe_denom = comparison["precip_climatology"].where(
        comparison["precip_climatology"] > 0
    )
    comparison["percent_diff"] = (comparison["difference_mm"] / safe_denom) * 100.0

    return comparison


def calculate_hot_days(df: pd.DataFrame, threshold: float = 25.0) -> pd.DataFrame:
    """
    Count days where daily maximum temperature strictly exceeds threshold (>),
    pivoted by year (rows) and month 1-12 (columns).
    """
    df = df.copy()
    df["hot_day"] = df["temperature_2m_max"] > threshold

    hot_days_grouped = (
        df.groupby(["year", "month"])["hot_day"].sum().unstack(fill_value=0)
    )
    hot_days_grouped = hot_days_grouped.reindex(columns=range(1, 13), fill_value=0)

    return hot_days_grouped


def compare_years(df: pd.DataFrame, year1: int, year2: int) -> pd.DataFrame:
    """Compare monthly precipitation totals between two specific years."""
    df = df.copy()

    y1 = (
        df[df["year"] == year1]
        .groupby("month")["precipitation_sum"]
        .sum()
        .reset_index()
        .rename(columns={"precipitation_sum": f"precip_{year1}"})
    )

    y2 = (
        df[df["year"] == year2]
        .groupby("month")["precipitation_sum"]
        .sum()
        .reset_index()
        .rename(columns={"precipitation_sum": f"precip_{year2}"})
    )

    compare = y1.merge(y2, on="month", how="outer").sort_values("month")
    col1 = f"precip_{year1}"
    col2 = f"precip_{year2}"
    compare["difference_mm"] = compare[col2] - compare[col1]
    safe_col1 = compare[col1].where(compare[col1] > 0)
    compare["percent_diff"] = (compare["difference_mm"] / safe_col1) * 100.0

    return compare


def get_partial_months(df_year: pd.DataFrame) -> Dict[int, Tuple[int, int]]:
    """
    Identify months in a single-year DataFrame with fewer observed unique dates
    than the calendar month length. Returns {month: (observed_days, expected_days)}.
    """
    if df_year.empty:
        return {}

    year = int(df_year["year"].iloc[0])
    counts = df_year.groupby("month")["date"].nunique()
    partial: Dict[int, Tuple[int, int]] = {}
    for month_num, observed in counts.items():
        m = int(month_num)
        expected = calendar.monthrange(year, m)[1]
        if int(observed) < expected:
            partial[m] = (int(observed), expected)
    return partial


def calculate_annual_summary(
    df: pd.DataFrame,
    target_year: int,
    baseline_years: list,
    threshold: float = 25.0,
) -> Optional[Dict[str, object]]:
    """
    Compute summary statistics for target_year against baseline_years.

    When target_year is incomplete (partial year), baseline metrics are restricted
    to the matching days of year (year-to-date) for a fair apples-to-apples comparison.
    """
    df_target = df[df["year"] == target_year]
    if df_target.empty:
        return None

    expected_days = 366 if calendar.isleap(target_year) else 365
    observed_days = int(df_target["date"].nunique())
    is_partial = observed_days < expected_days

    df_baseline = df[df["year"].isin(baseline_years)]
    if is_partial and not df_baseline.empty:
        target_doys = df_target["day_of_year"].unique()
        df_baseline_comp = df_baseline[df_baseline["day_of_year"].isin(target_doys)]
    else:
        df_baseline_comp = df_baseline

    mean_temp = float(df_target["temperature_2m_mean"].mean())
    max_temp = float(df_target["temperature_2m_max"].max())
    min_temp = float(df_target["temperature_2m_min"].min())
    total_precip = float(df_target["precipitation_sum"].sum())
    hot_days = int((df_target["temperature_2m_max"] > threshold).sum())

    if df_baseline_comp.empty:
        normal_mean_temp = np.nan
        normal_total_precip = np.nan
        normal_hot_days = np.nan
        temp_diff = np.nan
        precip_pct_diff = np.nan
    else:
        normal_mean_temp = float(df_baseline_comp["temperature_2m_mean"].mean())
        normal_total_precip = float(
            df_baseline_comp.groupby("year")["precipitation_sum"].sum().mean()
        )
        normal_hot_days = float(
            df_baseline_comp.groupby("year")["temperature_2m_max"]
            .apply(lambda s: (s > threshold).sum())
            .mean()
        )
        temp_diff = mean_temp - normal_mean_temp
        precip_pct_diff = (
            ((total_precip - normal_total_precip) / normal_total_precip) * 100.0
            if normal_total_precip > 0
            else np.nan
        )

    return {
        "mean_temp": mean_temp,
        "max_temp": max_temp,
        "min_temp": min_temp,
        "total_precip": total_precip,
        "hot_days": hot_days,
        "normal_mean_temp": normal_mean_temp,
        "normal_total_precip": normal_total_precip,
        "normal_hot_days": normal_hot_days,
        "temp_diff": temp_diff,
        "precip_pct_diff": precip_pct_diff,
        "is_partial": is_partial,
        "observed_days": observed_days,
        "expected_days": expected_days,
        "start_date": pd.to_datetime(df_target["date"].min()).date(),
        "end_date": pd.to_datetime(df_target["date"].max()).date(),
    }
