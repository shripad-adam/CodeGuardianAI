import React from 'react';
import { Terminal, ShieldCheck, Menu, X } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';

export const Topbar = ({ onToggleSidebar, isSidebarOpen = false }) => {
  const { user } = useAuth();

  return (
    <header className="h-16 bg-[#121522]/90 backdrop-blur border-b border-[#202538] flex items-center justify-between px-4 sm:px-6 lg:px-8 sticky top-0 z-20">
      <div className="flex items-center gap-3">
        {/* Hamburger Menu Toggle Button (Mobile & Tablet) */}
        <button
          type="button"
          onClick={onToggleSidebar}
          className="lg:hidden p-2 -ml-1 rounded-lg text-slate-300 hover:text-white hover:bg-[#1b2033] border border-[#23283b] transition-colors focus:outline-none focus:ring-2 focus:ring-cyan-500/40"
          aria-label={isSidebarOpen ? 'Close navigation menu' : 'Open navigation menu'}
          aria-expanded={isSidebarOpen}
        >
          {isSidebarOpen ? <X className="w-5 h-5 text-cyan-400" /> : <Menu className="w-5 h-5 text-cyan-400" />}
        </button>

        <span className="flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] sm:text-xs font-mono bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 whitespace-nowrap">
          <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse"></span>
          AI Engine Online
        </span>

        <span className="text-xs text-slate-500 font-mono hidden md:inline truncate">
          FastAPI + Gemini + Static Analyzers
        </span>
      </div>

      <div className="flex items-center gap-2.5 sm:gap-4">
        <div className="flex items-center gap-1.5 sm:gap-2 px-2.5 sm:px-3 py-1.5 rounded-lg bg-[#181c2c] border border-[#23283b] text-xs font-mono text-slate-300">
          <Terminal className="w-3.5 h-3.5 text-cyan-400" />
          <span>v1.0.0</span>
        </div>

        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-full bg-cyan-500/10 border border-cyan-500/20 flex items-center justify-center text-cyan-400 font-bold text-xs" title="CodeGuardian AI Shield Active">
            <ShieldCheck className="w-4 h-4" />
          </div>
        </div>
      </div>
    </header>
  );
};
