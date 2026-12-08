export default function Footer() {
  return (
    <footer className="border-t border-slate-800/80 bg-slate-950/60 py-8 mt-16">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 text-center sm:text-left flex flex-col sm:flex-row items-center justify-between gap-4">
        <div>
          <p className="text-sm text-slate-400 font-medium">
            WeatherVis &copy; {new Date().getFullYear()} &mdash; Historical Weather & Climatology Explorer
          </p>
          <p className="text-xs text-slate-500 mt-1">
            Data sourced from Open-Meteo Historical Weather API (1980–Present).
          </p>
        </div>
        <div className="flex items-center gap-6 text-xs text-slate-400 font-medium">
          <a href="/methodology" className="hover:text-blue-400 transition-colors">
            Methodology
          </a>
          <a href="/about" className="hover:text-blue-400 transition-colors">
            About Project
          </a>
          <a
            href="https://github.com/TStigs/weather-dashboard"
            target="_blank"
            rel="noreferrer"
            className="hover:text-blue-400 transition-colors"
          >
            GitHub
          </a>
        </div>
      </div>
    </footer>
  );
}
