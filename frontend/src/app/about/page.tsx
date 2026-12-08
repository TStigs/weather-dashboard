import { Info, Github, Cpu, Code2, Globe } from 'lucide-react';

export default function AboutPage() {
  return (
    <div className="max-w-4xl mx-auto space-y-12 py-4">
      {/* Header */}
      <div>
        <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-pink-500/10 border border-pink-500/20 text-xs font-semibold text-pink-400 mb-4">
          <Info className="w-4 h-4" />
          <span>Project Background</span>
        </div>
        <h1 className="font-outfit font-bold text-4xl text-white">About WeatherVis</h1>
        <p className="text-slate-400 text-base mt-2">
          Evolving a local Python Streamlit dashboard into a modern, decoupled web application.
        </p>
      </div>

      {/* Overview */}
      <section className="glass-panel p-8 space-y-4">
        <h2 className="font-outfit font-bold text-2xl text-white flex items-center gap-3">
          <Globe className="w-6 h-6 text-blue-400" />
          <span>Project Mission</span>
        </h2>
        <p className="text-slate-300 text-sm leading-relaxed">
          WeatherVis is designed to make multi-decadal historical climate data intuitive and accessible for non-technical visitors. By preserving verified Python statistical algorithms in a high-performance FastAPI backend, the web app replaces static server-side charts with responsive, client-side Plotly.js visualizations.
        </p>
      </section>

      {/* Tech Stack */}
      <section className="glass-panel p-8 space-y-6">
        <h2 className="font-outfit font-bold text-2xl text-white flex items-center gap-3">
          <Cpu className="w-6 h-6 text-indigo-400" />
          <span>Architecture & Stack</span>
        </h2>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
          <div className="bg-slate-900/80 p-5 rounded-xl border border-slate-800 space-y-2">
            <span className="font-outfit font-semibold text-blue-400 text-base">Frontend Web Application</span>
            <ul className="text-slate-300 text-xs space-y-1.5 list-disc list-inside">
              <li>Next.js (App Router, TypeScript)</li>
              <li>Tailwind CSS (v4) with dark glassmorphism</li>
              <li>Plotly.js for interactive line, bar & heatmap charts</li>
              <li>URL Query Parameter state synchronization</li>
            </ul>
          </div>

          <div className="bg-slate-900/80 p-5 rounded-xl border border-slate-800 space-y-2">
            <span className="font-outfit font-semibold text-emerald-400 text-base">Backend & Data Engine</span>
            <ul className="text-slate-300 text-xs space-y-1.5 list-disc list-inside">
              <li>FastAPI REST API with Pydantic schemas</li>
              <li>In-Memory dataset preloader (&lt;10ms responses)</li>
              <li>Reusable Python Pandas & NumPy statistics engine</li>
              <li>Automated Open-Meteo API ingestion & validation</li>
            </ul>
          </div>
        </div>
      </section>

      {/* GitHub & Source */}
      <section className="glass-panel p-8 flex flex-col sm:flex-row items-center justify-between gap-6">
        <div>
          <h3 className="font-outfit font-bold text-xl text-white flex items-center gap-2">
            <Code2 className="w-5 h-5 text-purple-400" />
            <span>Open Source Repository</span>
          </h3>
          <p className="text-xs text-slate-400 mt-1">
            Explore the codebase, backend API handlers, and test suites on GitHub.
          </p>
        </div>
        <a
          href="https://github.com/TStigs/weather-dashboard"
          target="_blank"
          rel="noreferrer"
          className="px-5 py-3 rounded-xl font-semibold text-white bg-slate-900 border border-slate-800 hover:bg-slate-800 transition-all flex items-center gap-2 text-xs"
        >
          <Github className="w-4 h-4" />
          <span>View on GitHub</span>
        </a>
      </section>
    </div>
  );
}
