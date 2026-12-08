'use client';

import Plot from './PlotlyWrapper';
import { HotDaysResponse } from '@/lib/api';

interface HotDaysHeatmapProps {
  data: HotDaysResponse | null;
  loading: boolean;
}

const MONTH_NAMES = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

export default function HotDaysHeatmap({ data, loading }: HotDaysHeatmapProps) {
  if (loading) {
    return (
      <div className="glass-panel p-6 mb-8 animate-pulse">
        <div className="h-6 bg-slate-700/50 rounded w-1/3 mb-4"></div>
        <div className="h-80 bg-slate-900/60 rounded-xl"></div>
      </div>
    );
  }

  if (!data || !data.matrix || !data.years || data.years.length === 0) return null;

  const years = data.years;
  const zMatrix: number[][] = [];

  years.forEach((y) => {
    const monthCounts: number[] = [];
    for (let m = 1; m <= 12; m++) {
      monthCounts.push(data.matrix[y]?.[m] || 0);
    }
    zMatrix.push(monthCounts);
  });

  const plotData: any[] = [
    {
      z: zMatrix,
      x: MONTH_NAMES,
      y: years,
      type: 'heatmap',
      colorscale: [
        [0, '#0f172a'],
        [0.1, '#1e293b'],
        [0.3, '#3b82f6'],
        [0.6, '#f97316'],
        [1.0, '#ef4444'],
      ],
      colorbar: {
        title: { text: 'Days', font: { color: '#94a3b8', size: 12 } },
        tickfont: { color: '#94a3b8' },
      },
      hoverongaps: false,
    },
  ];

  const layout: any = {
    title: {
      text: `Hot Days (> ${data.threshold}°C) Heatmap — ${data.city.toUpperCase()} (1980–Present)`,
      font: { family: 'Outfit, sans-serif', size: 16, color: '#f8fafc' },
    },
    paper_bgcolor: 'transparent',
    plot_bgcolor: 'transparent',
    autosize: true,
    height: 480,
    margin: { l: 60, r: 30, t: 50, b: 50 },
    xaxis: {
      title: { text: 'Month', font: { color: '#94a3b8', size: 12 } },
      tickfont: { color: '#94a3b8' },
    },
    yaxis: {
      title: { text: 'Year', font: { color: '#94a3b8', size: 12 } },
      tickfont: { color: '#94a3b8' },
      autorange: 'reversed',
    },
  };

  return (
    <div className="glass-panel p-6 mb-8">
      <div className="mb-4">
        <h3 className="font-outfit text-lg font-bold text-white flex items-center gap-2">
          <span>Historical Extreme Heat Heatmap</span>
        </h3>
        <p className="text-xs text-slate-400 mt-0.5">
          Count of daily maximum temperatures exceeding {data.threshold}°C grouped by year and month.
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
