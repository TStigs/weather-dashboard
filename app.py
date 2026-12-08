from __future__ import annotations

import calendar
import html
import os
from pathlib import Path
import sys
from typing import Dict, List, Tuple

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import streamlit as st

# Ensure repo root is on sys.path when executed directly
REPO_ROOT = Path(__file__).resolve().parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.ingestion import CITIES, DEFAULT_DATA_DIR
from src.statistics import (
    calculate_annual_summary,
    calculate_climatology,
    calculate_hot_days,
    calculate_monthly_precipitation_comparison,
    calculate_rolling_anomalies,
    get_partial_months,
)

MONTH_NAMES = [
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
]
MONTH_START_DOY = [1, 32, 60, 91, 121, 152, 182, 213, 244, 274, 305, 335]

# Page layout and metadata
st.set_page_config(
    page_title="Weather Analytics Dashboard",
    page_icon="🌤️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS for typography and metric card panels
st.markdown(
    """
<link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;800&family=Plus+Jakarta+Sans:wght@300;400;600;700&display=swap" rel="stylesheet">
<style>
    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', sans-serif;
    }

    .main-title {
        font-family: 'Outfit', sans-serif;
        font-weight: 800;
        font-size: 2.8rem;
        background: linear-gradient(135deg, #FF6B6B 0%, #4D96FF 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.25rem;
    }

    .sub-title {
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-weight: 300;
        color: #8A99AD;
        font-size: 1.05rem;
        margin-bottom: 1.5rem;
    }

    .metric-card {
        background: var(--st-secondary-background-color, rgba(255, 255, 255, 0.05));
        border: 1px solid rgba(128, 128, 128, 0.2);
        border-radius: 16px;
        padding: 1.35rem 1.5rem;
        box-shadow: 0 4px 20px 0 rgba(0, 0, 0, 0.08);
        transition: transform 0.2s ease, border 0.2s ease;
        margin-bottom: 1rem;
    }

    .metric-card:hover {
        transform: translateY(-2px);
        border: 1px solid rgba(77, 150, 255, 0.4);
    }

    .metric-title {
        color: var(--st-text-color, #8A99AD);
        opacity: 0.78;
        font-size: 0.8rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        margin-bottom: 0.45rem;
    }

    .metric-value {
        font-family: 'Outfit', sans-serif;
        font-size: 2.05rem;
        font-weight: 700;
        color: var(--st-text-color, #FFFFFF);
        line-height: 1.15;
    }

    .metric-sub {
        font-size: 0.88rem;
        font-weight: 600;
        margin-top: 0.5rem;
    }

    .delta-warm { color: #FF6B6B; }
    .delta-cool { color: #4D96FF; }
    .delta-wet { color: #6BCB77; }
    .delta-dry { color: #FFD93D; }
    .delta-neutral { color: #8A99AD; }

    .freshness-box {
        background: rgba(77, 150, 255, 0.08);
        border: 1px solid rgba(77, 150, 255, 0.25);
        border-radius: 10px;
        padding: 0.75rem 0.9rem;
        font-size: 0.82rem;
        color: #CBD5E1;
        line-height: 1.5;
    }
</style>
""",
    unsafe_allow_html=True,
)


@st.cache_resource
def _init_plot_theme() -> bool:
    """Configure Matplotlib/Seaborn dark theme once per server process."""
    plt.style.use("dark_background")
    sns.set_theme(
        style="darkgrid",
        rc={
            "grid.color": "#2D3748",
            "grid.linestyle": "--",
            "axes.facecolor": "#1A202C",
            "figure.facecolor": "#0F172A",
            "axes.edgecolor": "#2D3748",
            "text.color": "#E2E8F0",
            "xtick.color": "#A0AEC0",
            "ytick.color": "#A0AEC0",
            "font.family": "sans-serif",
        },
    )
    return True


def render_figure(fig: plt.Figure) -> None:
    """Render a Matplotlib figure in Streamlit and always close it to prevent memory leaks."""
    try:
        fig.tight_layout()
        st.pyplot(fig)
    finally:
        plt.close(fig)


def apply_month_xaxis(ax: plt.Axes, max_doy: int = 366) -> None:
    """Format a day-of-year axis with readable calendar month labels."""
    ax.set_xticks(MONTH_START_DOY)
    ax.set_xticklabels(MONTH_NAMES)
    ax.set_xlim(1, max_doy)
    ax.set_xlabel("Month", labelpad=10)


def get_city_file_status() -> Tuple[Dict[str, Path], List[str]]:
    """Return available city CSV paths and a list of missing city names."""
    available: Dict[str, Path] = {}
    missing: List[str] = []
    for city in CITIES:
        csv_path = DEFAULT_DATA_DIR / f"{city.lower()}.csv"
        if csv_path.exists() and csv_path.stat().st_size >= 100:
            available[city] = csv_path
        else:
            missing.append(city)
    return available, missing


@st.cache_data(show_spinner="Loading historical weather dataset...")
def load_city_data(csv_path_str: str, file_mtime: float) -> pd.DataFrame:
    """
    Load and normalize a city's weather CSV.
    Keyed by file modification time so offline dataset updates reload automatically.
    """
    _ = file_mtime  # Used as cache invalidation key
    df = pd.read_csv(csv_path_str)
    df["date"] = pd.to_datetime(df["date"]).dt.normalize()
    df = (
        df.drop_duplicates(subset=["date"], keep="last")
        .sort_values("date", kind="mergesort")
        .reset_index(drop=True)
    )
    if "year" not in df.columns:
        df["year"] = df["date"].dt.year
    if "month" not in df.columns:
        df["month"] = df["date"].dt.month
    if "day_of_year" not in df.columns:
        df["day_of_year"] = df["date"].dt.dayofyear
    df["year"] = df["year"].astype(int)
    df["month"] = df["month"].astype(int)
    df["day_of_year"] = df["day_of_year"].astype(int)
    return df


@st.cache_data
def get_cached_climatology(
    csv_path_str: str,
    file_mtime: float,
    baseline_start: int,
    baseline_end: int,
) -> pd.DataFrame:
    df = load_city_data(csv_path_str, file_mtime)
    return calculate_climatology(df, list(range(baseline_start, baseline_end + 1)))


@st.cache_data
def get_cached_hot_days(
    csv_path_str: str,
    file_mtime: float,
    threshold: float,
) -> pd.DataFrame:
    df = load_city_data(csv_path_str, file_mtime)
    return calculate_hot_days(df, threshold)


def find_partial_years(df: pd.DataFrame) -> set:
    """Identify years in df with fewer observed unique dates than calendar days."""
    counts = df.groupby("year")["date"].nunique()
    partial = set()
    for yr, observed in counts.items():
        y = int(yr)
        expected = 366 if calendar.isleap(y) else 365
        if int(observed) < expected:
            partial.add(y)
    return partial


_init_plot_theme()

# Read-only data check (ingestion runs offline / via scheduled pipeline, never from public UI)
available_cities, missing_cities = get_city_file_status()
if not available_cities:
    st.error(
        "Historical weather datasets are currently unavailable. "
        "Data updates run offline on a scheduled pipeline (`python -m src.ingestion`)."
    )
    st.stop()

# Sidebar navigation & settings
st.sidebar.markdown("### Navigation & Settings")

selected_city = st.sidebar.selectbox(
    "Select Target City:",
    options=list(available_cities.keys()),
    index=0,
)

if missing_cities:
    st.sidebar.warning(
        f"Unavailable dataset(s): {', '.join(missing_cities)}."
    )

csv_path = available_cities[selected_city]
file_mtime = os.path.getmtime(csv_path)
df = load_city_data(str(csv_path), file_mtime)

if df.empty:
    st.error(f"Dataset for {selected_city} is empty.")
    st.stop()

min_date = df["date"].min().date()
max_date = df["date"].max().date()
min_year = int(df["year"].min())
max_year = int(df["year"].max())
years_desc = sorted((int(y) for y in df["year"].unique()), reverse=True)
partial_years = find_partial_years(df)

# Default to the most recent complete year when available
complete_years_desc = [y for y in years_desc if y not in partial_years]
default_year = complete_years_desc[0] if complete_years_desc else years_desc[0]
default_year_idx = years_desc.index(default_year)

target_year = st.sidebar.selectbox(
    "Select Target Year to Analyze:",
    options=years_desc,
    index=default_year_idx,
    format_func=lambda y: f"{y} (YTD)" if y in partial_years else str(y),
)

# Baseline years selection
st.sidebar.markdown("---")
st.sidebar.markdown("### Climatology Reference Baseline")
if min_year < max_year:
    default_base_start = max(min_year, 1980)
    default_base_end = min(max_year, 2019)
    if default_base_start > default_base_end:
        default_base_start, default_base_end = min_year, max_year
    baseline_range = st.sidebar.slider(
        "Select Baseline Years Range:",
        min_value=min_year,
        max_value=max_year,
        value=(default_base_start, default_base_end),
    )
else:
    baseline_range = (min_year, max_year)
    st.sidebar.caption(f"Baseline year: {min_year}")

if baseline_range[0] <= target_year <= baseline_range[1]:
    st.sidebar.caption(
        f"Note: {target_year} is included inside the selected {baseline_range[0]}–{baseline_range[1]} baseline."
    )

# Analysis parameters
st.sidebar.markdown("---")
st.sidebar.markdown("### Parameters")
anomaly_window = st.sidebar.slider(
    "Smoothing Window (Days):",
    min_value=7,
    max_value=90,
    value=30,
    step=1,
)

hot_day_threshold = st.sidebar.slider(
    "Hot Day Threshold (°C):",
    min_value=15.0,
    max_value=40.0,
    value=25.0,
    step=0.5,
)

# Data coverage / freshness panel (read-only)
st.sidebar.markdown("---")
st.sidebar.markdown("### Dataset Info")
st.sidebar.markdown(
    f"""
    <div class="freshness-box">
        <strong>{html.escape(selected_city)}</strong><br/>
        <strong>Coverage:</strong> {min_date.isoformat()} to {max_date.isoformat()}<br/>
        <strong>Records:</strong> {len(df):,} daily rows<br/>
        <span style="opacity: 0.78;">ERA5 archive (~5-day lag). Refreshed weekly offline.</span>
    </div>
    """,
    unsafe_allow_html=True,
)

# Title banner
city_label = "City" if len(available_cities) == 1 else "Cities"
st.markdown(
    '<div class="main-title">Weather Analytics Dashboard</div>',
    unsafe_allow_html=True,
)
st.markdown(
    f'<div class="sub-title">Historical Weather: {min_year} – {max_year} · '
    f'{len(available_cities)} Canadian {city_label} · Data through {max_date.isoformat()}</div>',
    unsafe_allow_html=True,
)

# Core computations
baseline_years = list(range(baseline_range[0], baseline_range[1] + 1))
climatology = get_cached_climatology(
    str(csv_path), file_mtime, baseline_range[0], baseline_range[1]
)
df_target_year = df[df["year"] == target_year]
summary = calculate_annual_summary(df, target_year, baseline_years, hot_day_threshold)

# Partial-year notice & summary KPI cards
if summary is not None:
    is_partial = bool(summary["is_partial"])
    norm_label = "YTD Norm" if is_partial else "Norm"
    year_badge = f"{target_year} YTD" if is_partial else str(target_year)

    if is_partial:
        st.info(
            f"**{target_year} is a partial year** ({summary['observed_days']} of "
            f"{summary['expected_days']} days, {summary['start_date']} to {summary['end_date']}). "
            f"Summary cards compare against **year-to-date** baseline normals "
            f"({baseline_range[0]}–{baseline_range[1]}) covering the same calendar days."
        )

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        temp_diff = summary["temp_diff"]
        if pd.notna(temp_diff):
            temp_class = "delta-warm" if temp_diff > 0 else ("delta-cool" if temp_diff < 0 else "delta-neutral")
            temp_sub = f"{temp_diff:+.2f}°C vs {norm_label} ({summary['normal_mean_temp']:.2f}°C)"
        else:
            temp_class = "delta-neutral"
            temp_sub = f"No baseline data"
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-title">Mean Temp ({year_badge})</div>
                <div class="metric-value">{summary['mean_temp']:.2f}°C</div>
                <div class="metric-sub {temp_class}">{temp_sub}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col2:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-title">Max / Min Temp ({year_badge})</div>
                <div class="metric-value" style="font-size: 1.75rem; padding-top: 0.25rem;">
                    {summary['max_temp']:.1f}°C / {summary['min_temp']:.1f}°C
                </div>
                <div class="metric-sub delta-neutral">Observed Extremes</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col3:
        precip_pct = summary["precip_pct_diff"]
        norm_precip = summary["normal_total_precip"]
        if pd.notna(precip_pct) and pd.notna(norm_precip):
            precip_class = "delta-wet" if precip_pct > 0 else ("delta-dry" if precip_pct < 0 else "delta-neutral")
            precip_sub = f"{precip_pct:+.1f}% vs {norm_label} ({norm_precip:.1f} mm)"
        elif pd.notna(norm_precip):
            precip_class = "delta-neutral"
            precip_sub = f"{norm_label}: {norm_precip:.1f} mm"
        else:
            precip_class = "delta-neutral"
            precip_sub = "No baseline data"
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-title">Total Precip ({year_badge})</div>
                <div class="metric-value">{summary['total_precip']:.1f} mm</div>
                <div class="metric-sub {precip_class}">{precip_sub}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col4:
        norm_hot = summary["normal_hot_days"]
        if pd.notna(norm_hot):
            hot_diff = summary["hot_days"] - norm_hot
            hot_class = "delta-warm" if hot_diff > 0 else ("delta-cool" if hot_diff < 0 else "delta-neutral")
            hot_sub = f"{hot_diff:+.1f} vs {norm_label} ({norm_hot:.1f} days)"
        else:
            hot_class = "delta-neutral"
            hot_sub = f"Daily max > {hot_day_threshold:.1f}°C"
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-title">Hot Days (&gt;{hot_day_threshold:.1f}°C)</div>
                <div class="metric-value">{summary['hot_days']} Days</div>
                <div class="metric-sub {hot_class}">{hot_sub}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

# Visualization tabs
tab1, tab2, tab3, tab4 = st.tabs(
    [
        "Climatology Comparison",
        "Rolling Anomalies",
        "Monthly Summaries",
        "Heatwave Heatmaps",
    ]
)

# Tab 1: Climatology comparison
with tab1:
    st.markdown("### Daily Temperature & Precipitation vs Historical Normals")
    st.caption(
        f"Baseline reference: {baseline_range[0]}–{baseline_range[1]} daily mean. "
        "Shaded band shows the target year's daily min-to-max temperature range."
    )

    if df_target_year.empty:
        st.warning("No data found for the selected target year.")
    else:
        # Merge onto full climatology curve so partial years display in full-year context
        comp_df = climatology.merge(
            df_target_year[
                [
                    "day_of_year",
                    "temperature_2m_mean",
                    "temperature_2m_max",
                    "temperature_2m_min",
                    "precipitation_sum",
                ]
            ],
            on="day_of_year",
            how="outer",
        ).sort_values("day_of_year")

        col_c1, col_c2 = st.columns(2)

        with col_c1:
            fig, ax = plt.subplots(figsize=(10, 5))
            ax.plot(
                comp_df["day_of_year"],
                comp_df["temperature_2m_mean"],
                label=f"{target_year} Daily Mean",
                color="#4D96FF",
                alpha=0.9,
                linewidth=1.5,
            )
            ax.plot(
                comp_df["day_of_year"],
                comp_df["temp_climatology"],
                label=f"Historical Normal ({baseline_range[0]}–{baseline_range[1]})",
                color="#FF6B6B",
                alpha=0.9,
                linestyle="--",
                linewidth=2,
            )
            ax.fill_between(
                comp_df["day_of_year"],
                comp_df["temperature_2m_min"],
                comp_df["temperature_2m_max"],
                color="#4D96FF",
                alpha=0.12,
                label="Target Year Min–Max Range",
            )
            ax.set_title(
                f"{selected_city}: {target_year} Temperature vs Climatology Norm",
                fontsize=12,
                fontweight="bold",
                pad=15,
            )
            apply_month_xaxis(ax)
            ax.set_ylabel("Temperature (°C)", labelpad=10)
            ax.legend(frameon=True, facecolor="#1A202C", edgecolor="none")
            render_figure(fig)

        with col_c2:
            fig, ax = plt.subplots(figsize=(10, 5))
            target_precip_smooth = (
                comp_df["precipitation_sum"].rolling(7, center=True).mean()
            )
            clim_precip_smooth = (
                comp_df["precip_climatology"].rolling(7, center=True).mean()
            )

            ax.plot(
                comp_df["day_of_year"],
                target_precip_smooth,
                label=f"{target_year} (7-Day Smooth)",
                color="#6BCB77",
                alpha=0.9,
                linewidth=2,
            )
            ax.plot(
                comp_df["day_of_year"],
                clim_precip_smooth,
                label=f"Normal (7-Day Smooth)",
                color="#FFD93D",
                alpha=0.85,
                linestyle="--",
                linewidth=2,
            )
            ax.set_title(
                f"{selected_city}: Daily Precipitation vs Climatology Norm",
                fontsize=12,
                fontweight="bold",
                pad=15,
            )
            apply_month_xaxis(ax)
            ax.set_ylabel("Precipitation (mm/day)", labelpad=10)
            ax.legend(frameon=True, facecolor="#1A202C", edgecolor="none")
            render_figure(fig)

# Tab 2: Rolling anomalies
with tab2:
    st.markdown(f"### {anomaly_window}-Day Rolling Anomalies")
    st.write(
        "Centered moving-average deviations show whether temperature or precipitation "
        "was consistently above (positive) or below (negative) the baseline norm."
    )

    anom_df = calculate_rolling_anomalies(df, target_year, climatology, anomaly_window)

    if anom_df.empty:
        st.warning("Could not calculate anomalies. Make sure the target year contains data.")
    elif not anom_df["temp_anomaly_roll"].notna().any():
        st.info(
            f"{target_year} currently has {len(anom_df)} day(s) of data, which is fewer than the "
            f"{anomaly_window}-day smoothing window. Lower the smoothing window in the sidebar to view anomalies."
        )
    else:
        col_a1, col_a2 = st.columns(2)

        with col_a1:
            fig, ax = plt.subplots(figsize=(10, 5))
            ax.plot(
                anom_df["day_of_year"],
                anom_df["temp_anomaly_roll"],
                color="#FF6B6B",
                linewidth=2,
                label="Temperature Anomaly",
            )
            ax.axhline(0, color="#8A99AD", linestyle="--", alpha=0.7)
            ax.fill_between(
                anom_df["day_of_year"],
                0,
                anom_df["temp_anomaly_roll"],
                where=(anom_df["temp_anomaly_roll"] >= 0),
                color="#FF6B6B",
                alpha=0.22,
            )
            ax.fill_between(
                anom_df["day_of_year"],
                0,
                anom_df["temp_anomaly_roll"],
                where=(anom_df["temp_anomaly_roll"] < 0),
                color="#4D96FF",
                alpha=0.22,
            )
            ax.set_title(
                f"{selected_city}: {target_year} Temperature Anomaly vs Normal",
                fontsize=12,
                fontweight="bold",
                pad=15,
            )
            ax.set_ylabel("Temperature Anomaly (°C)", labelpad=10)
            apply_month_xaxis(ax)
            render_figure(fig)

        with col_a2:
            fig, ax = plt.subplots(figsize=(10, 5))
            ax.plot(
                anom_df["day_of_year"],
                anom_df["precip_anomaly_roll"],
                color="#6BCB77",
                linewidth=2,
                label="Precipitation Anomaly",
            )
            ax.axhline(0, color="#8A99AD", linestyle="--", alpha=0.7)
            ax.fill_between(
                anom_df["day_of_year"],
                0,
                anom_df["precip_anomaly_roll"],
                where=(anom_df["precip_anomaly_roll"] >= 0),
                color="#6BCB77",
                alpha=0.22,
            )
            ax.fill_between(
                anom_df["day_of_year"],
                0,
                anom_df["precip_anomaly_roll"],
                where=(anom_df["precip_anomaly_roll"] < 0),
                color="#FFD93D",
                alpha=0.22,
            )
            ax.set_title(
                f"{selected_city}: {target_year} Precipitation Anomaly vs Normal",
                fontsize=12,
                fontweight="bold",
                pad=15,
            )
            ax.set_ylabel("Precipitation Anomaly (mm/day)", labelpad=10)
            apply_month_xaxis(ax)
            render_figure(fig)

        st.caption(
            f"Edges ({anomaly_window // 2} days at start/end of available data) are omitted by the centered rolling window."
        )

# Tab 3: Monthly summaries
with tab3:
    st.markdown("### Monthly Precipitation Summary")

    monthly_comp = calculate_monthly_precipitation_comparison(
        df, target_year, baseline_years
    )
    partial_months = get_partial_months(df_target_year)

    if monthly_comp.empty:
        st.warning("Could not compute monthly comparisons.")
    else:
        if partial_months:
            parts = [
                f"{MONTH_NAMES[m - 1]} ({obs}/{exp} days)"
                for m, (obs, exp) in sorted(partial_months.items())
            ]
            st.caption(
                f"* Partial month(s) in {target_year}: {', '.join(parts)}. "
                "Monthly totals for partial months are compared against full-month baseline averages."
            )

        col_m1, col_m2 = st.columns([3, 2])

        with col_m1:
            fig, ax = plt.subplots(figsize=(10, 5))
            plot_vals = monthly_comp["percent_diff"].replace([np.inf, -np.inf], np.nan)
            finite_vals = plot_vals.dropna()

            colors = [
                "#FFD93D" if (pd.notna(val) and val < 0) else "#6BCB77"
                for val in plot_vals
            ]
            bars = ax.bar(
                monthly_comp["month"],
                plot_vals.fillna(0.0),
                color=colors,
                alpha=0.85,
                width=0.6,
            )
            ax.axhline(0, color="#FFFFFF", linestyle="-", linewidth=0.8, alpha=0.7)

            for bar, raw_val, m_num in zip(bars, plot_vals, monthly_comp["month"]):
                if pd.isna(raw_val):
                    label = "N/A"
                    y_pos = 1.5
                    va = "bottom"
                else:
                    star = "*" if int(m_num) in partial_months else ""
                    label = f"{raw_val:.1f}%{star}"
                    if raw_val >= 0:
                        y_pos = raw_val + 1.5
                        va = "bottom"
                    else:
                        y_pos = raw_val - 1.5
                        va = "top"
                ax.annotate(
                    label,
                    xy=(bar.get_x() + bar.get_width() / 2, y_pos),
                    ha="center",
                    va=va,
                    fontsize=8,
                    color="#E2E8F0",
                )

            x_labels = [
                f"{name}*" if idx in partial_months else name
                for idx, name in enumerate(MONTH_NAMES, start=1)
            ]
            ax.set_title(
                f"{selected_city}: Monthly Precipitation % Difference vs Normal ({target_year})",
                fontsize=11,
                fontweight="bold",
                pad=15,
            )
            ax.set_xticks(range(1, 13))
            ax.set_xticklabels(x_labels)
            ax.set_ylabel("% Difference", labelpad=10)
            if not finite_vals.empty:
                y_min = min(float(finite_vals.min()), 0.0) - 18.0
                y_max = max(float(finite_vals.max()), 0.0) + 18.0
                ax.set_ylim(y_min, y_max)
            render_figure(fig)

        with col_m2:
            st.markdown("#### Detailed Anomalies Summary")

            for _, row in monthly_comp.iterrows():
                m_num = int(row["month"])
                m_name = MONTH_NAMES[m_num - 1]
                diff = row["difference_mm"]
                pct = row["percent_diff"]
                partial_tag = ""
                if m_num in partial_months:
                    obs, exp = partial_months[m_num]
                    partial_tag = f' <span style="opacity:0.75;">({obs}/{exp}d)</span>'

                if pd.isna(diff):
                    icon = "—"
                    change_text = "No baseline data"
                    bg_color = "rgba(138, 153, 173, 0.12)"
                    border_color = "#8A99AD"
                elif diff > 0:
                    icon = "🌧️"
                    pct_text = f" ({pct:.1f}% <strong>above</strong> normal)" if pd.notna(pct) else ""
                    change_text = f"<strong>+{diff:.1f} mm</strong>{pct_text}"
                    bg_color = "rgba(107, 203, 119, 0.15)"
                    border_color = "#6BCB77"
                else:
                    icon = "☀️"
                    pct_text = f" ({-pct:.1f}% <strong>below</strong> normal)" if pd.notna(pct) else ""
                    change_text = f"<strong>{-diff:.1f} mm</strong>{pct_text}"
                    bg_color = "rgba(255, 217, 61, 0.12)"
                    border_color = "#FFD93D"

                st.markdown(
                    f"""
                    <div style="background: {bg_color}; border-left: 5px solid {border_color}; padding: 0.72rem 0.85rem; border-radius: 4px; margin-bottom: 0.45rem; font-size: 0.92rem;">
                        {icon} <strong>{m_name}</strong>{partial_tag}: {change_text}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

# Tab 4: Extreme heat heatmaps
with tab4:
    st.markdown("### Extreme Temperature Heatmap")
    st.write(
        "Monthly counts of days where the daily maximum temperature strictly exceeded "
        f"**{hot_day_threshold:.1f}°C** (`>`)."
    )

    hot_days_all = get_cached_hot_days(str(csv_path), file_mtime, hot_day_threshold)
    recent_years_limit = 10
    hot_days_recent = hot_days_all.tail(recent_years_limit).copy()
    hot_days_recent.index = [
        f"{int(y)}*" if int(y) in partial_years else str(int(y))
        for y in hot_days_recent.index
    ]

    fig, ax = plt.subplots(figsize=(12, 5))
    sns.heatmap(
        hot_days_recent,
        annot=True,
        fmt=".0f",
        cmap="YlOrRd",
        cbar_kws={"label": f"Days > {hot_day_threshold:.1f}°C"},
        linewidths=0.5,
        ax=ax,
        annot_kws={"fontsize": 10},
    )
    ax.set_title(
        f"{selected_city}: Hot Days Per Month (>{hot_day_threshold:.1f}°C) — Last {len(hot_days_recent)} Years",
        fontsize=12,
        fontweight="bold",
        pad=15,
    )
    ax.set_xlabel("Month", labelpad=10)
    ax.set_ylabel("Year", labelpad=10)
    ax.set_xticklabels(MONTH_NAMES)
    render_figure(fig)

    st.markdown("#### Long-Term Trend: Extreme Heat Days Per Year")
    yearly_totals = hot_days_all.sum(axis=1)
    bar_colors = [
        "#94A3B8" if int(y) in partial_years else "#FF9F43"
        for y in yearly_totals.index
    ]

    fig2, ax2 = plt.subplots(figsize=(12, 4))
    ax2.bar(yearly_totals.index, yearly_totals.values, color=bar_colors, alpha=0.88)
    ax2.set_title(
        f"{selected_city}: Annual Frequency of Extreme Heat Days (>{hot_day_threshold:.1f}°C)",
        fontsize=11,
        fontweight="bold",
        pad=15,
    )
    ax2.set_xlabel("Year")
    ax2.set_ylabel("Count of Days")
    render_figure(fig2)

    if partial_years:
        sorted_partial = ", ".join(str(y) for y in sorted(partial_years))
        st.caption(
            f"* Incomplete year(s) ({sorted_partial}) are shown in gray on the trend bar chart (data through {max_date.isoformat()})."
        )

# Footer
st.markdown("---")
st.markdown(
    f"<div style='text-align: center; color: #8A99AD; font-size: 0.8rem; margin-top: 1.5rem;'>"
    f"Data Source: Open-Meteo Historical Weather API (ERA5 reanalysis) · "
    f"Latest observation for {html.escape(selected_city)}: {max_date.isoformat()} · "
    f"Read-only dashboard updated via scheduled offline ingestion."
    f"</div>",
    unsafe_allow_html=True,
)
