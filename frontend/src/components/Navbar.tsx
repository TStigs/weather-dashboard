'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { CloudSun, BarChart3, BookOpen, Info, Github } from 'lucide-react';

export default function Navbar() {
  const pathname = usePathname();

  const navItems = [
    { href: '/', label: 'Home', icon: CloudSun },
    { href: '/explore', label: 'Explorer', icon: BarChart3 },
    { href: '/methodology', label: 'Methodology', icon: BookOpen },
    { href: '/about', label: 'About', icon: Info },
  ];

  return (
    <header className="sticky top-0 z-50 backdrop-blur-md bg-slate-950/70 border-b border-slate-800/80">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-16">
          {/* Logo */}
          <Link href="/" className="flex items-center gap-3 group">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-blue-600 via-indigo-500 to-pink-500 p-0.5 shadow-lg shadow-blue-500/20 group-hover:scale-105 transition-transform">
              <div className="w-full h-full bg-slate-950 rounded-[10px] flex items-center justify-center">
                <CloudSun className="w-5 h-5 text-blue-400 group-hover:text-pink-400 transition-colors" />
              </div>
            </div>
            <div>
              <span className="font-outfit font-bold text-xl tracking-tight text-white group-hover:text-blue-400 transition-colors">
                Weather<span className="text-blue-500">Vis</span>
              </span>
              <span className="block text-[10px] font-medium text-slate-400 tracking-wider uppercase -mt-1">
                Historical Climate Analytics
              </span>
            </div>
          </Link>

          {/* Navigation links */}
          <nav className="flex items-center gap-1 sm:gap-2">
            {navItems.map((item) => {
              const Icon = item.icon;
              const isActive = pathname === item.href;
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`flex items-center gap-2 px-3 py-2 rounded-lg text-sm font-medium transition-all ${
                    isActive
                      ? 'bg-blue-600/20 text-blue-400 border border-blue-500/30 shadow-sm'
                      : 'text-slate-300 hover:text-white hover:bg-slate-800/60'
                  }`}
                >
                  <Icon className="w-4 h-4" />
                  <span className="hidden sm:inline">{item.label}</span>
                </Link>
              );
            })}

            <a
              href="https://github.com/TStigs/weather-dashboard"
              target="_blank"
              rel="noreferrer"
              className="ml-2 p-2 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800/60 transition-colors"
              title="GitHub Repository"
            >
              <Github className="w-5 h-5" />
            </a>
          </nav>
        </div>
      </div>
    </header>
  );
}
