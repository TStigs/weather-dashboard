'use client';

import Plot from './PlotlyWrapper';
import { AnomalyResponse } from '@/lib/api';

interface AnomaliesChartProps {
  data: AnomalyResponse | null;
  loading: boolean;
}

export default function AnomaliesChart({ data, loading }: AnomaliesChartProps) {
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
  const tempAnomalies = data.data.map((d) => d.temp_anomaly_roll);
  const precipAnomalies = data.data.map((d) => d.precip_anomaly_roll);

  const plotData: any[] = [
    {
      x: days,
      y: tempAnomalies,
      type: 'scatter',
      mode: 'lines',
      name: `Temp Anomaly (${data.window}-day rolling °C)`,
      line: { color: '#FFD93D', width: 2.2 },
      fill: 'tozeroy',
      fillcolor: 'rgba(255, 217, 61, 0.12)',
    },
    {
      x: days,
      y: precipAnomalies,
      type: 'scatter',
      mode: 'lines',
      name: `Precip Anomaly (${data.window}-day rolling mm)`,
      line: { color: '#6BCB77', width: 2 },
      fill: 'tozeroy',
      fillcolor: 'rgba(107, 203, 119, 0.12)',
      yaxis: 'y2',
    },
  ];

  const layout: any = {
    title: {
      text: `${data.window}-Day Rolling Anomalies — ${data.city.toUpperCase()} (${data.target_year})`,
      font: { family: 'Outfit, sans-serif', size: 16, color: '#f8fafc' },
    },
    paper_bgcolor: 'transparent',
    plot_bgcolor: 'transparent',
    autosize: true,
    height: 400,
    margin: { l: 50, r: 50, t: 50, b: 50 },
    xaxis: {
      title: { text: 'Day of Year', font: { color: '#94a3b8', size: 12 } },
      tickfont: { color: '#94a3b8' },
      gridcolor: 'rgba(255,255,255,0.06)',
      zerolinecolor: 'rgba(255,255,255,0.1)',
    },
    yaxis: {
      title: { text: 'Temp Anomaly (°C)', font: { color: '#FFD93D', size: 12 } },
      tickfont: { color: '#FFD93D' },
      gridcolor: 'rgba(255,255,255,0.06)',
      zerolinecolor: 'rgba(255,255,255,0.1)',
    },
    yaxis2: {
      title: { text: 'Precip Anomaly (mm)', font: { color: '#6BCB77', size: 12 } },
      tickfont: { color: '#6BCB77' },
      overlaying: 'y',
      side: 'right',
      showgrid: false,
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
          <span>Rolling Temperature & Precipitation Anomalies</span>
        </h3>
        <p className="text-xs text-slate-400 mt-0.5">
          Deviations from baseline climatology using a {data.window}-day centered rolling window.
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
