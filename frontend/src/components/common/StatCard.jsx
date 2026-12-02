import React from 'react';

export const StatCard = ({ title, value, icon: Icon, color = 'cyan', subtitle }) => {
  const colorMap = {
    cyan: 'text-cyan-400 bg-cyan-500/10 border-cyan-500/20',
    emerald: 'text-emerald-400 bg-emerald-500/10 border-emerald-500/20',
    amber: 'text-amber-400 bg-amber-500/10 border-amber-500/20',
    rose: 'text-rose-400 bg-rose-500/10 border-rose-500/20',
    purple: 'text-purple-400 bg-purple-500/10 border-purple-500/20',
  };

  const badgeClass = colorMap[color] || colorMap.cyan;

  return (
    <div className="bg-[#141724] border border-[#23283b] rounded-xl p-4 sm:p-5 hover:border-[#2d344d] transition-all duration-200 w-full min-w-0">
      <div className="flex items-center justify-between mb-2.5 sm:mb-3">
        <span className="text-xs sm:text-sm font-medium text-slate-400">{title}</span>
        {Icon && (
          <div className={`p-2 rounded-lg border ${badgeClass} flex-shrink-0`}>
            <Icon className="w-4 h-4 sm:w-5 sm:h-5" />
          </div>
        )}
      </div>
      <div className="flex items-baseline gap-2">
        <span className="text-2xl sm:text-3xl font-bold font-mono text-white tracking-tight truncate">
          {value}
        </span>
      </div>
      {subtitle && <p className="text-[11px] sm:text-xs text-slate-500 mt-1.5 sm:mt-2 truncate">{subtitle}</p>}
    </div>
  );
};
