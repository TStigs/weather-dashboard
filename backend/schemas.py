from pydantic import BaseModel, Field
from typing import List, Dict, Optional, Any

class CityInfo(BaseModel):
    key: str
    name: str
    latitude: float
    longitude: float
    elevation: Optional[float] = None
    data_points: int
    min_year: int
    max_year: int

class CityListResponse(BaseModel):
    cities: List[CityInfo]

class YearRangeResponse(BaseModel):
    city: str
    min_year: int
    max_year: int
    years: List[int]

class SummaryCard(BaseModel):
    title: str
    value: str
    unit: str
    diff_text: str
    is_positive: bool

class SummaryResponse(BaseModel):
    city: str
    target_year: int
    baseline_start: int
    baseline_end: int
    cards: Dict[str, SummaryCard]

class ClimatologyPoint(BaseModel):
    day_of_year: int
    date: Optional[str] = None
    temp_target: Optional[float] = None
    temp_climatology: float
    precip_target: Optional[float] = None
    precip_climatology: float

class ClimatologyResponse(BaseModel):
    city: str
    target_year: int
    baseline_start: int
    baseline_end: int
    data: List[ClimatologyPoint]

class AnomalyPoint(BaseModel):
    day_of_year: int
    date: Optional[str] = None
    temp_roll: Optional[float] = None
    temp_clim_roll: Optional[float] = None
    temp_anomaly_roll: Optional[float] = None
    precip_roll: Optional[float] = None
    precip_clim_roll: Optional[float] = None
    precip_anomaly_roll: Optional[float] = None

class AnomalyResponse(BaseModel):
    city: str
    target_year: int
    baseline_start: int
    baseline_end: int
    window: int
    data: List[AnomalyPoint]

class MonthlyPrecipPoint(BaseModel):
    month: int
    month_name: str
    precip_target: float
    precip_climatology: float
    difference_mm: float
    percent_diff: float

class MonthlyPrecipResponse(BaseModel):
    city: str
    target_year: int
    baseline_start: int
    baseline_end: int
    data: List[MonthlyPrecipPoint]

class HotDaysResponse(BaseModel):
    city: str
    threshold: float
    years: List[int]
    matrix: Dict[int, Dict[int, int]]  # year -> month -> count
