import React from 'react';
import { Terminal, ShieldCheck } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';

export const Topbar = () => {
  const { user } = useAuth();

  return (
    <header className="h-16 bg-[#121522]/80 backdrop-blur border-b border-[#202538] flex items-center justify-between px-8 sticky top-0 z-20">
      <div className="flex items-center gap-3">
        <span className="flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-mono bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
          <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse"></span>
          AI Engine Online
        </span>
        <span className="text-xs text-slate-500 font-mono hidden md:inline">
          FastAPI + Gemini 1.5 + Static Analyzers
        </span>
      </div>

      <div className="flex items-center gap-4">
        <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-[#181c2c] border border-[#23283b] text-xs font-mono text-slate-300">
          <Terminal className="w-3.5 h-3.5 text-cyan-400" />
          <span>v1.0.0</span>
        </div>

        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-full bg-cyan-500/10 border border-cyan-500/20 flex items-center justify-center text-cyan-400 font-bold text-xs">
            <ShieldCheck className="w-4 h-4" />
          </div>
        </div>
      </div>
    </header>
  );
};
