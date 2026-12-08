'use client';

import dynamic from 'next/dynamic';
import React from 'react';

const Plot = dynamic(() => import('react-plotly.js'), {
  ssr: false,
  loading: () => (
    <div className="w-full h-80 flex items-center justify-center bg-slate-900/40 rounded-xl border border-slate-800 animate-pulse">
      <span className="text-slate-400 text-sm font-medium">Loading interactive chart...</span>
    </div>
  ),
});

export default Plot;
