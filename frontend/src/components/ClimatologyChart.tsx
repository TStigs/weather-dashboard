'use client';

import Plot from './PlotlyWrapper';
import { ClimatologyResponse } from '@/lib/api';

interface ClimatologyChartProps {
  data: ClimatologyResponse | null;
  loading: boolean;
}

export default function ClimatologyChart({ data, loading }: ClimatologyChartProps) {
  if (loading) {
    return (
      <div className="glass-panel p-6 mb-8 animate-pulse">
        <div className="h-6 bg-slate-700/50 rounded w-1/3 mb-4"></div>
        <div className="h-80 bg-slate-900/60 rounded-xl"></div>
      </div>
    );
  }

  if (!data || !data.data || data.data.length === 0) return null;

  const days = data.data.map((d) => d.day_of_year);
  const targetTemps = data.data.map((d) => d.temp_target);
  const climTemps = data.data.map((d) => d.temp_climatology);

  const plotData: any[] = [
    {
      x: days,
      y: targetTemps,
      type: 'scatter',
      mode: 'lines',
      name: `${data.target_year} Daily Temp (°C)`,
      line: { color: '#FF6B6B', width: 2.2 },
    },
    {
      x: days,
      y: climTemps,
      type: 'scatter',
      mode: 'lines',
      name: `Baseline Avg (${data.baseline_start}–${data.baseline_end})`,
      line: { color: '#4D96FF', width: 2, dash: 'dash' },
    },
  ];

  const layout: any = {
    title: {
      text: `Daily Temperature vs Climatology — ${data.city.toUpperCase()} (${data.target_year})`,
      font: { family: 'Outfit, sans-serif', size: 16, color: '#f8fafc' },
    },
    paper_bgcolor: 'transparent',
    plot_bgcolor: 'transparent',
    autosize: true,
    height: 400,
    margin: { l: 50, r: 30, t: 50, b: 50 },
    xaxis: {
      title: { text: 'Day of Year', font: { color: '#94a3b8', size: 12 } },
      tickfont: { color: '#94a3b8' },
      gridcolor: 'rgba(255,255,255,0.06)',
      zerolinecolor: 'rgba(255,255,255,0.1)',
    },
    yaxis: {
      title: { text: 'Temperature (°C)', font: { color: '#94a3b8', size: 12 } },
      tickfont: { color: '#94a3b8' },
      gridcolor: 'rgba(255,255,255,0.06)',
      zerolinecolor: 'rgba(255,255,255,0.1)',
    },
    legend: {
      font: { color: '#cbd5e1' },
      orientation: 'h',
      y: -0.2,
      x: 0.5,
      xanchor: 'center',
    },
  };

  return (
    <div className="glass-panel p-6 mb-8">
      <div className="mb-4">
        <h3 className="font-outfit text-lg font-bold text-white flex items-center gap-2">
          <span>Daily Temperature Climatology</span>
        </h3>
        <p className="text-xs text-slate-400 mt-0.5">
          Compares day-by-day temperatures in {data.target_year} against the {data.baseline_start}–{data.baseline_end} baseline mean.
        </p>
      </div>
      <Plot
        data={plotData}
        layout={layout}
        useResizeHandler
        style={{ width: '100%', height: '100%' }}
        config={{ responsive: true, displayModeBar: false }}
      />
    </div>
  );
}
