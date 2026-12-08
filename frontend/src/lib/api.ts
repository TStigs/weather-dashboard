const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL || '/api';

export interface CityInfo {
  key: string;
  name: string;
  latitude: number;
  longitude: number;
  elevation?: number;
  data_points: number;
  min_year: number;
  max_year: number;
}

export interface SummaryCard {
  title: string;
  value: string;
  unit: string;
  diff_text: string;
  is_positive: boolean;
}

export interface SummaryResponse {
  city: string;
  target_year: number;
  baseline_start: number;
  baseline_end: number;
  cards: Record<string, SummaryCard>;
}

export interface ClimatologyPoint {
  day_of_year: number;
  date?: string;
  temp_target?: number;
  temp_climatology: number;
  precip_target?: number;
  precip_climatology: number;
}

export interface ClimatologyResponse {
  city: string;
  target_year: number;
  baseline_start: number;
  baseline_end: number;
  data: ClimatologyPoint[];
}

export interface AnomalyPoint {
  day_of_year: number;
  date?: string;
  temp_roll?: number;
  temp_clim_roll?: number;
  temp_anomaly_roll?: number;
  precip_roll?: number;
  precip_clim_roll?: number;
  precip_anomaly_roll?: number;
}

export interface AnomalyResponse {
  city: string;
  target_year: number;
  baseline_start: number;
  baseline_end: number;
  window: number;
  data: AnomalyPoint[];
}

export interface MonthlyPrecipPoint {
  month: number;
  month_name: string;
  precip_target: number;
  precip_climatology: number;
  difference_mm: number;
  percent_diff: number;
}

export interface MonthlyPrecipResponse {
  city: string;
  target_year: number;
  baseline_start: number;
  baseline_end: number;
  data: MonthlyPrecipPoint[];
}

export interface HotDaysResponse {
  city: string;
  threshold: number;
  years: number[];
  matrix: Record<number, Record<number, number>>;
}

async function fetchJson<T>(url: string): Promise<T> {
  const res = await fetch(url);
  if (!res.ok) {
    const errorText = await res.text();
    throw new Error(`API error ${res.status}: ${errorText}`);
  }
  return res.json();
}

export async function getCities(): Promise<{ cities: CityInfo[] }> {
  return fetchJson<{ cities: CityInfo[] }>(`${API_BASE}/cities`);
}

export async function getCityYears(city: string): Promise<{ city: string; min_year: number; max_year: number; years: number[] }> {
  return fetchJson(`${API_BASE}/cities/${city}/years`);
}

export async function getSummary(
  city: string,
  targetYear: number = 2024,
  baselineStart: number = 1980,
  baselineEnd: number = 2019,
  threshold: number = 25.0
): Promise<SummaryResponse> {
  const query = new URLSearchParams({
    target_year: targetYear.toString(),
    baseline_start: baselineStart.toString(),
    baseline_end: baselineEnd.toString(),
    threshold: threshold.toString()
  });
  return fetchJson<SummaryResponse>(`${API_BASE}/cities/${city}/summary?${query}`);
}

export async function getClimatology(
  city: string,
  targetYear: number = 2024,
  baselineStart: number = 1980,
  baselineEnd: number = 2019
): Promise<ClimatologyResponse> {
  const query = new URLSearchParams({
    target_year: targetYear.toString(),
    baseline_start: baselineStart.toString(),
    baseline_end: baselineEnd.toString()
  });
  return fetchJson<ClimatologyResponse>(`${API_BASE}/cities/${city}/climatology?${query}`);
}

export async function getAnomalies(
  city: string,
  targetYear: number = 2024,
  baselineStart: number = 1980,
  baselineEnd: number = 2019,
  window: number = 30
): Promise<AnomalyResponse> {
  const query = new URLSearchParams({
    target_year: targetYear.toString(),
    baseline_start: baselineStart.toString(),
    baseline_end: baselineEnd.toString(),
    window: window.toString()
  });
  return fetchJson<AnomalyResponse>(`${API_BASE}/cities/${city}/anomalies?${query}`);
}

export async function getMonthlyPrecipitation(
  city: string,
  targetYear: number = 2024,
  baselineStart: number = 1980,
  baselineEnd: number = 2019
): Promise<MonthlyPrecipResponse> {
  const query = new URLSearchParams({
    target_year: targetYear.toString(),
    baseline_start: baselineStart.toString(),
    baseline_end: baselineEnd.toString()
  });
  return fetchJson<MonthlyPrecipResponse>(`${API_BASE}/cities/${city}/monthly-precipitation?${query}`);
}

export async function getHotDays(
  city: string,
  threshold: number = 25.0
): Promise<HotDaysResponse> {
  const query = new URLSearchParams({
    threshold: threshold.toString()
  });
  return fetchJson<HotDaysResponse>(`${API_BASE}/cities/${city}/hot-days?${query}`);
}
