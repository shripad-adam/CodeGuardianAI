import React from 'react';

export const Badge = ({ children, variant = 'info', size = 'sm', className = '' }) => {
  const variantStyles = {
    critical: 'bg-rose-500/15 text-rose-400 border border-rose-500/30',
    major: 'bg-amber-500/15 text-amber-400 border border-amber-500/30',
    minor: 'bg-yellow-500/15 text-yellow-400 border border-yellow-500/30',
    info: 'bg-cyan-500/15 text-cyan-400 border border-cyan-500/30',
    success: 'bg-emerald-500/15 text-emerald-400 border border-emerald-500/30',
    neutral: 'bg-slate-800 text-slate-300 border border-slate-700',
  };

  const sizeStyles = {
    xs: 'px-1.5 py-0.5 text-xs',
    sm: 'px-2 py-0.5 text-xs font-medium',
    md: 'px-3 py-1 text-sm font-medium',
  };

  const style = variantStyles[variant.toLowerCase()] || variantStyles.neutral;
  const sizeStyle = sizeStyles[size] || sizeStyles.sm;

  return (
    <span className={`inline-flex items-center rounded-full font-mono uppercase tracking-wider ${style} ${sizeStyle} ${className}`}>
      {children}
    </span>
  );
};
