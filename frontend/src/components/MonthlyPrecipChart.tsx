'use client';

import Plot from './PlotlyWrapper';
import { MonthlyPrecipResponse } from '@/lib/api';

interface MonthlyPrecipChartProps {
  data: MonthlyPrecipResponse | null;
  loading: boolean;
}

export default function MonthlyPrecipChart({ data, loading }: MonthlyPrecipChartProps) {
  if (loading) {
    return (
      <div className="glass-panel p-6 mb-8 animate-pulse">
        <div className="h-6 bg-slate-700/50 rounded w-1/3 mb-4"></div>
        <div className="h-80 bg-slate-900/60 rounded-xl"></div>
      </div>
    );
  }

  if (!data || !data.data || data.data.length === 0) return null;

  const months = data.data.map((d) => d.month_name);
  const targetPrecip = data.data.map((d) => d.precip_target);
  const climPrecip = data.data.map((d) => d.precip_climatology);

  const plotData: any[] = [
    {
      x: months,
      y: targetPrecip,
      type: 'bar',
      name: `${data.target_year} Precip (mm)`,
      marker: { color: '#4D96FF', opacity: 0.9 },
    },
    {
      x: months,
      y: climPrecip,
      type: 'scatter',
      mode: 'lines+markers',
      name: `Baseline Avg (${data.baseline_start}–${data.baseline_end})`,
      line: { color: '#9D4EDD', width: 2.5 },
      marker: { size: 6 },
    },
  ];

  const layout: any = {
    title: {
      text: `Monthly Precipitation Comparison — ${data.city.toUpperCase()} (${data.target_year})`,
      font: { family: 'Outfit, sans-serif', size: 16, color: '#f8fafc' },
    },
    paper_bgcolor: 'transparent',
    plot_bgcolor: 'transparent',
    autosize: true,
    height: 400,
    margin: { l: 50, r: 30, t: 50, b: 50 },
    barmode: 'group',
    xaxis: {
      title: { text: 'Month', font: { color: '#94a3b8', size: 12 } },
      tickfont: { color: '#94a3b8' },
      gridcolor: 'rgba(255,255,255,0.06)',
    },
    yaxis: {
      title: { text: 'Precipitation (mm)', font: { color: '#94a3b8', size: 12 } },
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
          <span>Monthly Precipitation Totals</span>
        </h3>
        <p className="text-xs text-slate-400 mt-0.5">
          Compares total monthly precipitation for {data.target_year} against the baseline historical average.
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
