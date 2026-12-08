'use client';

import { SummaryResponse } from '@/lib/api';
import { Thermometer, Droplets, Sun, Flame } from 'lucide-react';

interface SummaryCardsProps {
  summary: SummaryResponse | null;
  loading: boolean;
}

export default function SummaryCards({ summary, loading }: SummaryCardsProps) {
  if (loading) {
    return (
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        {[1, 2, 3, 4].map((i) => (
          <div key={i} className="glass-panel p-6 animate-pulse">
            <div className="h-4 bg-slate-700/50 rounded w-1/2 mb-4"></div>
            <div className="h-8 bg-slate-700/50 rounded w-3/4 mb-2"></div>
            <div className="h-3 bg-slate-700/50 rounded w-2/3"></div>
          </div>
        ))}
      </div>
    );
  }

  if (!summary) return null;

  const cardConfig = [
    { key: 'mean_temp', icon: Thermometer, color: 'text-amber-400', bg: 'bg-amber-500/10 border-amber-500/20' },
    { key: 'total_precip', icon: Droplets, color: 'text-blue-400', bg: 'bg-blue-500/10 border-blue-500/20' },
    { key: 'sunshine', icon: Sun, color: 'text-yellow-400', bg: 'bg-yellow-500/10 border-yellow-500/20' },
    { key: 'hot_days', icon: Flame, color: 'text-rose-400', bg: 'bg-rose-500/10 border-rose-500/20' },
  ];

  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
      {cardConfig.map(({ key, icon: Icon, color, bg }) => {
        const card = summary.cards[key];
        if (!card) return null;

        return (
          <div key={key} className="glass-panel glass-panel-hover p-5 flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between mb-3">
                <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                  {card.title}
                </span>
                <div className={`p-2 rounded-lg border ${bg}`}>
                  <Icon className={`w-4 h-4 ${color}`} />
                </div>
              </div>
              <div className="flex items-baseline gap-1.5">
                <span className="font-outfit font-bold text-3xl text-white tracking-tight">
                  {card.value}
                </span>
                <span className="text-sm font-medium text-slate-400">{card.unit}</span>
              </div>
            </div>
            <div className="mt-3 pt-3 border-t border-slate-800/80">
              <span
                className={`text-xs font-semibold flex items-center gap-1 ${
                  card.is_positive ? 'text-emerald-400' : 'text-rose-400'
                }`}
              >
                {card.diff_text}
              </span>
            </div>
          </div>
        );
      })}
    </div>
  );
}
