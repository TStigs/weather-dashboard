'use client';

import { useState, useEffect, Suspense } from 'react';
import { useSearchParams, useRouter } from 'next/navigation';
import {
  getCities, getCityYears, getSummary, getClimatology,
  getAnomalies, getMonthlyPrecipitation, getHotDays,
  CityInfo, SummaryResponse, ClimatologyResponse,
  AnomalyResponse, MonthlyPrecipResponse, HotDaysResponse
} from '@/lib/api';
import SummaryCards from '@/components/SummaryCards';
import ClimatologyChart from '@/components/ClimatologyChart';
import AnomaliesChart from '@/components/AnomaliesChart';
import MonthlyPrecipChart from '@/components/MonthlyPrecipChart';
import HotDaysHeatmap from '@/components/HotDaysHeatmap';
import { SlidersHorizontal, Share2, Check, RefreshCw } from 'lucide-react';

function ExplorerContent() {
  const searchParams = useSearchParams();
  const router = useRouter();

  // URL state defaults
  const initialCity = searchParams.get('city') || 'vancouver';
  const initialYear = parseInt(searchParams.get('year') || '2024', 10);
  const initialBaselineStart = parseInt(searchParams.get('baselineStart') || '1980', 10);
  const initialBaselineEnd = parseInt(searchParams.get('baselineEnd') || '2019', 10);
  const initialWindow = parseInt(searchParams.get('window') || '30', 10);
  const initialThreshold = parseFloat(searchParams.get('hotDays') || '25.0');

  // Form controls state
  const [city, setCity] = useState(initialCity);
  const [targetYear, setTargetYear] = useState(initialYear);
  const [baselineStart, setBaselineStart] = useState(initialBaselineStart);
  const [baselineEnd, setBaselineEnd] = useState(initialBaselineEnd);
  const [windowSize, setWindowSize] = useState(initialWindow);
  const [threshold, setThreshold] = useState(initialThreshold);

  // Available metadata
  const [citiesList, setCitiesList] = useState<CityInfo[]>([]);
  const [availableYears, setAvailableYears] = useState<number[]>([]);
  const [copied, setCopied] = useState(false);

  // API Data state
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [summaryData, setSummaryData] = useState<SummaryResponse | null>(null);
  const [climData, setClimData] = useState<ClimatologyResponse | null>(null);
  const [anomData, setAnomData] = useState<AnomalyResponse | null>(null);
  const [precipData, setPrecipData] = useState<MonthlyPrecipResponse | null>(null);
  const [hotDaysData, setHotDaysData] = useState<HotDaysResponse | null>(null);

  // Load cities list on mount
  useEffect(() => {
    getCities()
      .then((res) => setCitiesList(res.cities))
      .catch((err) => console.error('Failed to load cities:', err));
  }, []);

  // Update available years when city changes
  useEffect(() => {
    getCityYears(city)
      .then((res) => {
        setAvailableYears(res.years);
        if (!res.years.includes(targetYear) && res.years.length > 0) {
          setTargetYear(res.years[res.years.length - 1]);
        }
      })
      .catch((err) => console.error('Failed to load years:', err));
  }, [city]);

  // Sync state to URL search parameters
  const syncUrlParams = (c: string, y: number, bStart: number, bEnd: number, w: number, t: number) => {
    const params = new URLSearchParams();
    params.set('city', c);
    params.set('year', y.toString());
    params.set('baselineStart', bStart.toString());
    params.set('baselineEnd', bEnd.toString());
    params.set('window', w.toString());
    params.set('hotDays', t.toString());
    router.replace(`/explore?${params.toString()}`, { scroll: false });
  };

  // Main data fetch effect
  const fetchAllData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [sum, clim, anom, precip, hot] = await Promise.all([
        getSummary(city, targetYear, baselineStart, baselineEnd, threshold),
        getClimatology(city, targetYear, baselineStart, baselineEnd),
        getAnomalies(city, targetYear, baselineStart, baselineEnd, windowSize),
        getMonthlyPrecipitation(city, targetYear, baselineStart, baselineEnd),
        getHotDays(city, threshold),
      ]);
      setSummaryData(sum);
      setClimData(clim);
      setAnomData(anom);
      setPrecipData(precip);
      setHotDaysData(hot);
    } catch (err: any) {
      setError(err.message || 'Failed to fetch weather analytics.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAllData();
    syncUrlParams(city, targetYear, baselineStart, baselineEnd, windowSize, threshold);
  }, [city, targetYear, baselineStart, baselineEnd, windowSize, threshold]);

  const handleShare = () => {
    navigator.clipboard.writeText(window.location.href);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="space-y-8">
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="font-outfit font-bold text-3xl text-white">Weather Analytics Explorer</h1>
          <p className="text-sm text-slate-400 mt-1">
            Interactive climate statistics, baseline anomalies, and heat events.
          </p>
        </div>
        <button
          onClick={handleShare}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-semibold text-slate-200 bg-slate-900 border border-slate-800 hover:bg-slate-800 hover:text-white transition-all shadow-sm self-start sm:self-auto"
        >
          {copied ? <Check className="w-4 h-4 text-emerald-400" /> : <Share2 className="w-4 h-4 text-blue-400" />}
          <span>{copied ? 'URL Copied to Clipboard!' : 'Share Analysis URL'}</span>
        </button>
      </div>

      {/* Control Panel */}
      <div className="glass-panel p-6">
        <div className="flex items-center gap-2 mb-4 pb-3 border-b border-slate-800/80">
          <SlidersHorizontal className="w-4 h-4 text-blue-400" />
          <h2 className="font-outfit font-semibold text-white text-base">Analysis Controls</h2>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-4 text-sm">
          {/* City Selection */}
          <div>
            <label className="block text-xs font-medium text-slate-400 mb-1">Target City</label>
            <select
              value={city}
              onChange={(e) => setCity(e.target.value)}
              className="w-full bg-slate-900 border border-slate-700/80 rounded-lg px-3 py-2 text-white focus:outline-none focus:border-blue-500 font-medium"
            >
              {citiesList.length > 0 ? (
                citiesList.map((c) => (
                  <option key={c.key} value={c.key}>
                    {c.name}
                  </option>
                ))
              ) : (
                <option value={city}>{city.toUpperCase()}</option>
              )}
            </select>
          </div>

          {/* Target Year */}
          <div>
            <label className="block text-xs font-medium text-slate-400 mb-1">Target Year</label>
            <select
              value={targetYear}
              onChange={(e) => setTargetYear(parseInt(e.target.value, 10))}
              className="w-full bg-slate-900 border border-slate-700/80 rounded-lg px-3 py-2 text-white focus:outline-none focus:border-blue-500 font-medium"
            >
              {availableYears.map((y) => (
                <option key={y} value={y}>
                  {y}
                </option>
              ))}
            </select>
          </div>

          {/* Baseline Start */}
          <div>
            <label className="block text-xs font-medium text-slate-400 mb-1">Baseline Start</label>
            <input
              type="number"
              value={baselineStart}
              onChange={(e) => setBaselineStart(parseInt(e.target.value, 10))}
              className="w-full bg-slate-900 border border-slate-700/80 rounded-lg px-3 py-2 text-white focus:outline-none focus:border-blue-500 font-medium"
            />
          </div>

          {/* Baseline End */}
          <div>
            <label className="block text-xs font-medium text-slate-400 mb-1">Baseline End</label>
            <input
              type="number"
              value={baselineEnd}
              onChange={(e) => setBaselineEnd(parseInt(e.target.value, 10))}
              className="w-full bg-slate-900 border border-slate-700/80 rounded-lg px-3 py-2 text-white focus:outline-none focus:border-blue-500 font-medium"
            />
          </div>

          {/* Rolling Window */}
          <div>
            <label className="block text-xs font-medium text-slate-400 mb-1">Window (Days)</label>
            <input
              type="number"
              value={windowSize}
              onChange={(e) => setWindowSize(parseInt(e.target.value, 10))}
              className="w-full bg-slate-900 border border-slate-700/80 rounded-lg px-3 py-2 text-white focus:outline-none focus:border-blue-500 font-medium"
            />
          </div>

          {/* Hot Day Threshold */}
          <div>
            <label className="block text-xs font-medium text-slate-400 mb-1">Hot Threshold (°C)</label>
            <input
              type="number"
              step="0.5"
              value={threshold}
              onChange={(e) => setThreshold(parseFloat(e.target.value))}
              className="w-full bg-slate-900 border border-slate-700/80 rounded-lg px-3 py-2 text-white focus:outline-none focus:border-blue-500 font-medium"
            />
          </div>
        </div>
      </div>

      {/* Error Banner */}
      {error && (
        <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-400 flex items-center justify-between">
          <p className="text-sm font-medium">{error}</p>
          <button
            onClick={fetchAllData}
            className="px-3 py-1 rounded bg-rose-500/20 text-xs font-semibold hover:bg-rose-500/30 transition-colors flex items-center gap-1"
          >
            <RefreshCw className="w-3.5 h-3.5" /> Retry
          </button>
        </div>
      )}

      {/* 4 KPI Summary Cards */}
      <SummaryCards summary={summaryData} loading={loading} />

      {/* Visualizations */}
      <ClimatologyChart data={climData} loading={loading} />
      <AnomaliesChart data={anomData} loading={loading} />
      <MonthlyPrecipChart data={precipData} loading={loading} />
      <HotDaysHeatmap data={hotDaysData} loading={loading} />
    </div>
  );
}

export default function ExplorerPage() {
  return (
    <Suspense fallback={<div className="text-slate-400 text-sm p-8 text-center">Loading Weather Explorer...</div>}>
      <ExplorerContent />
    </Suspense>
  );
}
