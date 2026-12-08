import Link from 'next/link';
import { ArrowRight, BarChart3, CloudSun, Flame, ShieldCheck, ThermometerSnowflake, LineChart } from 'lucide-react';

export default function HomePage() {
  const cities = [
    { name: 'Vancouver', province: 'BC', desc: 'Coastal Pacific climate with mild winters & dry summers.' },
    { name: 'Victoria', province: 'BC', desc: 'Mild maritime climate with rain-shadow effects.' },
    { name: 'Calgary', province: 'AB', desc: 'High altitude, sunny winters, and rapid Chinook warming.' },
    { name: 'Toronto', province: 'ON', desc: 'Humid continental climate with hot summers & cold winters.' },
    { name: 'Halifax', province: 'NS', desc: 'Atlantic maritime weather with coastal storms & humidity.' },
    { name: 'Penticton', province: 'BC', desc: 'Okanagan valley climate with hot summers & low rainfall.' },
  ];

  return (
    <div className="space-y-16">
      {/* Hero Section */}
      <section className="relative pt-6 pb-12 text-center sm:text-left flex flex-col lg:flex-row items-center justify-between gap-12">
        <div className="max-w-2xl space-y-6">
          <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-blue-500/10 border border-blue-500/20 text-xs font-semibold text-blue-400">
            <CloudSun className="w-4 h-4 text-blue-400" />
            <span>Historical Open-Meteo Climate Archive (1980–Present)</span>
          </div>

          <h1 className="font-outfit font-extrabold text-4xl sm:text-5xl lg:text-6xl tracking-tight leading-tight text-white">
            Explore 40+ Years of <span className="gradient-title">Canadian Climate Trends</span>
          </h1>

          <p className="text-lg text-slate-300 leading-relaxed">
            Preserving existing Python statistical calculations while providing interactive browser visualizations, shareable URLs, temperature climatologies, and extreme heat analysis.
          </p>

          <div className="flex flex-wrap items-center justify-center sm:justify-start gap-4 pt-2">
            <Link
              href="/explore"
              className="px-6 py-3.5 rounded-xl font-semibold text-white bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 shadow-lg shadow-blue-500/25 transition-all flex items-center gap-2"
            >
              <span>Launch Weather Explorer</span>
              <ArrowRight className="w-4 h-4" />
            </Link>
            <Link
              href="/methodology"
              className="px-6 py-3.5 rounded-xl font-semibold text-slate-300 bg-slate-900 border border-slate-800 hover:bg-slate-800 hover:text-white transition-all"
            >
              Read Methodology
            </Link>
          </div>
        </div>

        {/* Feature Cards Grid */}
        <div className="w-full lg:w-96 grid grid-cols-1 gap-4">
          <div className="glass-panel p-5 flex items-start gap-4">
            <div className="p-2.5 rounded-lg bg-red-500/10 border border-red-500/20 text-red-400">
              <ThermometerSnowflake className="w-5 h-5" />
            </div>
            <div>
              <h3 className="font-outfit font-semibold text-white text-base">Climatology Baselines</h3>
              <p className="text-xs text-slate-400 mt-1">
                Compare daily temperatures against the 1980–2019 historical baseline mean.
              </p>
            </div>
          </div>

          <div className="glass-panel p-5 flex items-start gap-4">
            <div className="p-2.5 rounded-lg bg-amber-500/10 border border-amber-500/20 text-amber-400">
              <LineChart className="w-5 h-5" />
            </div>
            <div>
              <h3 className="font-outfit font-semibold text-white text-base">30-Day Rolling Anomalies</h3>
              <p className="text-xs text-slate-400 mt-1">
                Smooth short-term noise to isolate temperature and precipitation trends.
              </p>
            </div>
          </div>

          <div className="glass-panel p-5 flex items-start gap-4">
            <div className="p-2.5 rounded-lg bg-rose-500/10 border border-rose-500/20 text-rose-400">
              <Flame className="w-5 h-5" />
            </div>
            <div>
              <h3 className="font-outfit font-semibold text-white text-base">Extreme Heat Heatmaps</h3>
              <p className="text-xs text-slate-400 mt-1">
                Visualize monthly hot days exceeding custom temperature thresholds across decades.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Available Cities Grid */}
      <section className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-2">
          <div>
            <h2 className="font-outfit font-bold text-2xl text-white">Supported Station Locations</h2>
            <p className="text-sm text-slate-400 mt-1">
              Select a city to jump directly into historical analysis.
            </p>
          </div>
          <Link
            href="/explore"
            className="text-xs font-semibold text-blue-400 hover:text-blue-300 flex items-center gap-1"
          >
            <span>View All in Explorer</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {cities.map((c) => (
            <Link
              key={c.name}
              href={`/explore?city=${c.name.toLowerCase()}`}
              className="glass-panel glass-panel-hover p-6 block group"
            >
              <div className="flex items-center justify-between mb-2">
                <h3 className="font-outfit font-bold text-xl text-white group-hover:text-blue-400 transition-colors">
                  {c.name}
                </h3>
                <span className="text-xs font-semibold px-2 py-0.5 rounded bg-slate-800 text-slate-400">
                  {c.province}
                </span>
              </div>
              <p className="text-xs text-slate-400 line-clamp-2">{c.desc}</p>
            </Link>
          ))}
        </div>
      </section>
    </div>
  );
}
