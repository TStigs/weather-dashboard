import os
import calendar
from typing import List, Optional
from fastapi import APIRouter, HTTPException, Query
import pandas as pd
import numpy as np

from src.ingestion import CITIES
from src.statistics import (
    calculate_climatology,
    calculate_rolling_anomalies,
    calculate_monthly_precipitation_comparison,
    calculate_hot_days
)
from backend.schemas import (
    CityInfo, CityListResponse, YearRangeResponse,
    SummaryCard, SummaryResponse,
    ClimatologyPoint, ClimatologyResponse,
    AnomalyPoint, AnomalyResponse,
    MonthlyPrecipPoint, MonthlyPrecipResponse,
    HotDaysResponse
)

router = APIRouter(prefix="/api", tags=["weather"])

# Global in-memory cache for loaded city DataFrames
DATA_STORE = {}

def load_data_store(data_dir: str = "data"):
    """
    Pre-loads all city CSV datasets into memory at application startup.
    """
    global DATA_STORE
    DATA_STORE.clear()
    
    for city_name in CITIES.keys():
        key = city_name.lower()
        csv_path = os.path.join(data_dir, f"{key}.csv")
        if os.path.exists(csv_path) and os.path.getsize(csv_path) > 100:
            df = pd.read_csv(csv_path)
            df['date'] = pd.to_datetime(df['date'])
            if 'year' not in df.columns:
                df['year'] = df['date'].dt.year
            if 'month' not in df.columns:
                df['month'] = df['date'].dt.month
            if 'day_of_year' not in df.columns:
                df['day_of_year'] = df['date'].dt.dayofyear
            DATA_STORE[key] = df

def get_city_df(city: str) -> pd.DataFrame:
    key = city.lower()
    if key not in DATA_STORE:
        raise HTTPException(
            status_code=404,
            detail=f"City '{city}' not found or dataset unavailable. Available cities: {list(DATA_STORE.keys())}"
        )
    return DATA_STORE[key]

@router.get("/cities", response_model=CityListResponse)
def list_cities():
    result = []
    for city_name, meta in CITIES.items():
        key = city_name.lower()
        if key in DATA_STORE:
            df = DATA_STORE[key]
            min_y = int(df['year'].min())
            max_y = int(df['year'].max())
            points = len(df)
        else:
            min_y, max_y, points = 0, 0, 0
        
        result.append(CityInfo(
            key=key,
            name=city_name,
            latitude=meta["latitude"],
            longitude=meta["longitude"],
            elevation=meta.get("elevation"),
            data_points=points,
            min_year=min_y,
            max_year=max_y
        ))
    return CityListResponse(cities=result)

@router.get("/cities/{city}/years", response_model=YearRangeResponse)
def get_city_years(city: str):
    df = get_city_df(city)
    years = sorted([int(y) for y in df['year'].unique()])
    return YearRangeResponse(
        city=city.lower(),
        min_year=min(years),
        max_year=max(years),
        years=years
    )

@router.get("/cities/{city}/summary", response_model=SummaryResponse)
def get_summary(
    city: str,
    target_year: int = Query(2024, description="Target year for analysis"),
    baseline_start: int = Query(1980, description="Baseline start year"),
    baseline_end: int = Query(2019, description="Baseline end year"),
    threshold: float = Query(25.0, description="Hot day threshold in degrees C")
):
    df = get_city_df(city)
    baseline_years = list(range(baseline_start, baseline_end + 1))
    
    df_target = df[df['year'] == target_year]
    if df_target.empty:
        raise HTTPException(status_code=404, detail=f"No data for target year {target_year} in city '{city}'")
        
    df_baseline = df[df['year'].isin(baseline_years)]
    
    # 1. Mean Temperature
    target_temp = float(df_target['temperature_2m_mean'].mean())
    baseline_temp = float(df_baseline['temperature_2m_mean'].mean()) if not df_baseline.empty else target_temp
    temp_diff = target_temp - baseline_temp
    
    # 2. Total Precipitation
    target_precip = float(df_target['precipitation_sum'].sum())
    # Baseline avg annual precip
    baseline_annual_precip = df_baseline.groupby('year')['precipitation_sum'].sum().mean() if not df_baseline.empty else target_precip
    precip_diff = target_precip - baseline_annual_precip
    
    # 3. Sunshine duration
    target_sun = float(df_target['sunshine_duration'].sum() / 3600.0) # hours
    baseline_sun = (df_baseline.groupby('year')['sunshine_duration'].sum() / 3600.0).mean() if not df_baseline.empty else target_sun
    sun_diff = target_sun - baseline_sun
    
    # 4. Hot Days
    hot_days_count = int((df_target['temperature_2m_max'] > threshold).sum())
    baseline_hot_days = (df_baseline.groupby('year')['temperature_2m_max'].apply(lambda s: (s > threshold).sum())).mean() if not df_baseline.empty else hot_days_count
    hot_days_diff = hot_days_count - baseline_hot_days
    
    cards = {
        "mean_temp": SummaryCard(
            title="Mean Annual Temp",
            value=f"{target_temp:.1f}",
            unit="°C",
            diff_text=f"{temp_diff:+.1f}°C vs Baseline",
            is_positive=temp_diff > 0
        ),
        "total_precip": SummaryCard(
            title="Total Precipitation",
            value=f"{target_precip:.0f}",
            unit="mm",
            diff_text=f"{precip_diff:+.0f}mm vs Baseline",
            is_positive=precip_diff > 0
        ),
        "sunshine": SummaryCard(
            title="Total Sunshine",
            value=f"{target_sun:.0f}",
            unit="hrs",
            diff_text=f"{sun_diff:+.0f}hrs vs Baseline",
            is_positive=sun_diff > 0
        ),
        "hot_days": SummaryCard(
            title=f"Hot Days (>{threshold:.0f}°C)",
            value=str(hot_days_count),
            unit="days",
            diff_text=f"{hot_days_diff:+.1f} days vs Baseline",
            is_positive=hot_days_diff > 0
        )
    }
    
    return SummaryResponse(
        city=city.lower(),
        target_year=target_year,
        baseline_start=baseline_start,
        baseline_end=baseline_end,
        cards=cards
    )

@router.get("/cities/{city}/climatology", response_model=ClimatologyResponse)
def get_climatology(
    city: str,
    target_year: int = Query(2024),
    baseline_start: int = Query(1980),
    baseline_end: int = Query(2019)
):
    df = get_city_df(city)
    baseline_years = list(range(baseline_start, baseline_end + 1))
    
    clim_df = calculate_climatology(df, baseline_years)
    df_target = df[df['year'] == target_year]
    
    # Merge climatology with target year data
    merged = clim_df.merge(
        df_target[['day_of_year', 'date', 'temperature_2m_mean', 'precipitation_sum']],
        on='day_of_year',
        how='left'
    )
    
    data_points = []
    for _, row in merged.iterrows():
        date_str = row['date'].strftime('%Y-%m-%d') if pd.notnull(row.get('date')) else None
        data_points.append(ClimatologyPoint(
            day_of_year=int(row['day_of_year']),
            date=date_str,
            temp_target=float(row['temperature_2m_mean']) if pd.notnull(row.get('temperature_2m_mean')) else None,
            temp_climatology=float(row['temp_climatology']),
            precip_target=float(row['precipitation_sum']) if pd.notnull(row.get('precipitation_sum')) else None,
            precip_climatology=float(row['precip_climatology'])
        ))
        
    return ClimatologyResponse(
        city=city.lower(),
        target_year=target_year,
        baseline_start=baseline_start,
        baseline_end=baseline_end,
        data=data_points
    )

@router.get("/cities/{city}/anomalies", response_model=AnomalyResponse)
def get_anomalies(
    city: str,
    target_year: int = Query(2024),
    baseline_start: int = Query(1980),
    baseline_end: int = Query(2019),
    window: int = Query(30)
):
    df = get_city_df(city)
    baseline_years = list(range(baseline_start, baseline_end + 1))
    clim_df = calculate_climatology(df, baseline_years)
    
    anom_df = calculate_rolling_anomalies(df, target_year, clim_df, window=window)
    
    if anom_df.empty:
        raise HTTPException(status_code=404, detail=f"No data for target year {target_year} in city '{city}'")
        
    data_points = []
    for _, row in anom_df.iterrows():
        date_str = row['date'].strftime('%Y-%m-%d') if pd.notnull(row.get('date')) else None
        data_points.append(AnomalyPoint(
            day_of_year=int(row['day_of_year']),
            date=date_str,
            temp_roll=float(row['temp_roll']) if pd.notnull(row.get('temp_roll')) else None,
            temp_clim_roll=float(row['temp_clim_roll']) if pd.notnull(row.get('temp_clim_roll')) else None,
            temp_anomaly_roll=float(row['temp_anomaly_roll']) if pd.notnull(row.get('temp_anomaly_roll')) else None,
            precip_roll=float(row['precip_roll']) if pd.notnull(row.get('precip_roll')) else None,
            precip_clim_roll=float(row['precip_clim_roll']) if pd.notnull(row.get('precip_clim_roll')) else None,
            precip_anomaly_roll=float(row['precip_anomaly_roll']) if pd.notnull(row.get('precip_anomaly_roll')) else None,
        ))
        
    return AnomalyResponse(
        city=city.lower(),
        target_year=target_year,
        baseline_start=baseline_start,
        baseline_end=baseline_end,
        window=window,
        data=data_points
    )

@router.get("/cities/{city}/monthly-precipitation", response_model=MonthlyPrecipResponse)
def get_monthly_precipitation(
    city: str,
    target_year: int = Query(2024),
    baseline_start: int = Query(1980),
    baseline_end: int = Query(2019)
):
    df = get_city_df(city)
    baseline_years = list(range(baseline_start, baseline_end + 1))
    
    comp_df = calculate_monthly_precipitation_comparison(df, target_year, baseline_years)
    
    if comp_df.empty:
        raise HTTPException(status_code=404, detail=f"No data for target year {target_year} in city '{city}'")
        
    data_points = []
    for _, row in comp_df.iterrows():
        m_idx = int(row['month'])
        m_name = calendar.month_abbr[m_idx]
        data_points.append(MonthlyPrecipPoint(
            month=m_idx,
            month_name=m_name,
            precip_target=float(row['precip_target']),
            precip_climatology=float(row['precip_climatology']),
            difference_mm=float(row['difference_mm']),
            percent_diff=float(row['percent_diff'])
        ))
        
    return MonthlyPrecipResponse(
        city=city.lower(),
        target_year=target_year,
        baseline_start=baseline_start,
        baseline_end=baseline_end,
        data=data_points
    )

@router.get("/cities/{city}/hot-days", response_model=HotDaysResponse)
def get_hot_days(
    city: str,
    threshold: float = Query(25.0)
):
    df = get_city_df(city)
    pivoted = calculate_hot_days(df, threshold=threshold)
    
    years = [int(y) for y in pivoted.index]
    matrix = {}
    
    for y in years:
        matrix[y] = {}
        for m in range(1, 13):
            matrix[y][m] = int(pivoted.loc[y, m])
            
    return HotDaysResponse(
        city=city.lower(),
        threshold=threshold,
        years=years,
        matrix=matrix
    )
