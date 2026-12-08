import { BookOpen, Database, ShieldCheck, Thermometer, Layers, ExternalLink } from 'lucide-react';

export default function MethodologyPage() {
  return (
    <div className="max-w-4xl mx-auto space-y-12 py-4">
      {/* Header */}
      <div>
        <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-indigo-500/10 border border-indigo-500/20 text-xs font-semibold text-indigo-400 mb-4">
          <BookOpen className="w-4 h-4" />
          <span>Analytical Definitions & Principles</span>
        </div>
        <h1 className="font-outfit font-bold text-4xl text-white">Methodology & Calculations</h1>
        <p className="text-slate-400 text-base mt-2">
          Documentation of data ingestion, baseline periods, statistical smoothing, leap day handling, and open data sources.
        </p>
      </div>

      {/* 1. Baseline & Climatology */}
      <section className="glass-panel p-8 space-y-4">
        <div className="flex items-center gap-3 text-indigo-400">
          <Thermometer className="w-6 h-6" />
          <h2 className="font-outfit font-bold text-2xl text-white">1. Climatology Baseline (1980–2019)</h2>
        </div>
        <p className="text-slate-300 text-sm leading-relaxed">
          Climatology represents the historical multi-decadal average weather for a specific location and day of the year. In accordance with WMO (World Meteorological Organization) standards, a multi-decade baseline period is used to represent historical normal climate.
        </p>
        <div className="bg-slate-900/80 p-4 rounded-xl border border-slate-800 text-xs text-slate-300 space-y-2">
          <p className="font-mono text-blue-400">Formula: Daily Climatology (DOY)</p>
          <p>
            For any given day of year <code className="text-pink-400">{'d ∈ [1, 366]'}</code>, climatological mean temperature is computed across baseline years <code className="text-pink-400">{'Y_base'}</code>:
          </p>
          <p className="font-mono bg-slate-950 p-2 rounded text-emerald-400">
            {'T_clim(d) = (1 / |Y_base|) * ∑_{y ∈ Y_base} T_mean(y, d)'}
          </p>
        </div>
      </section>

      {/* 2. Rolling Anomalies */}
      <section className="glass-panel p-8 space-y-4">
        <div className="flex items-center gap-3 text-amber-400">
          <Layers className="w-6 h-6" />
          <h2 className="font-outfit font-bold text-2xl text-white">2. Rolling Anomaly Smoothing</h2>
        </div>
        <p className="text-slate-300 text-sm leading-relaxed">
          Daily weather observations exhibit high short-term noise. To isolate seasonal and annual trends, both the target year observations and daily climatology are smoothed using a <strong>centered rolling window</strong> (default 30 days).
        </p>
        <p className="text-slate-300 text-sm leading-relaxed">
          The temperature anomaly for day <code className="text-pink-400">d</code> is defined as the difference between smoothed target year values and smoothed climatology:
        </p>
        <div className="bg-slate-950 p-3 rounded-lg font-mono text-xs text-amber-400">
          {'Temp_Anomaly(d) = Temp_Roll_30d(d) - Temp_Clim_Roll_30d(d)'}
        </div>
      </section>

      {/* 3. Hot Days & Extreme Heat */}
      <section className="glass-panel p-8 space-y-4">
        <div className="flex items-center gap-3 text-rose-400">
          <ShieldCheck className="w-6 h-6" />
          <h2 className="font-outfit font-bold text-2xl text-white">3. Extreme Heat & Thresholding</h2>
        </div>
        <p className="text-slate-300 text-sm leading-relaxed">
          A &ldquo;Hot Day&rdquo; is defined strictly as any calendar day where the daily maximum temperature exceeds the selected threshold (<code className="text-pink-400">{'Tmax > threshold'}</code>). Hot days are aggregated by year and month into heatmap matrices to reveal decadal shifts in heat frequency.
        </p>
      </section>

      {/* 4. Data Quality & Attribution */}
      <section className="glass-panel p-8 space-y-4">
        <div className="flex items-center gap-3 text-blue-400">
          <Database className="w-6 h-6" />
          <h2 className="font-outfit font-bold text-2xl text-white">4. Data Source & Attribution</h2>
        </div>
        <p className="text-slate-300 text-sm leading-relaxed">
          Weather data is ingested from the <strong>Open-Meteo Historical Weather Archive API</strong> using ERA5 reanalysis and observational station data. Data ingestion validates bounds, checks missing entries, and ensures physical bounds before dataset publishing.
        </p>
        <div className="pt-2">
          <a
            href="https://open-meteo.com/"
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-2 text-xs font-semibold text-blue-400 hover:text-blue-300 transition-colors"
          >
            <span>Learn more at Open-Meteo.com</span>
            <ExternalLink className="w-3.5 h-3.5" />
          </a>
        </div>
      </section>
    </div>
  );
}
