import React from 'react';

export const ScoreGauge = ({ score = 100, size = 120, strokeWidth = 10 }) => {
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const clampedScore = Math.max(0, Math.min(100, score));
  const strokeDashoffset = circumference - (clampedScore / 100) * circumference;

  let color = '#10b981'; // emerald
  let statusText = 'Excellent';
  if (clampedScore < 50) {
    color = '#f43f5e'; // rose
    statusText = 'Critical';
  } else if (clampedScore < 75) {
    color = '#f59e0b'; // amber
    statusText = 'Warning';
  } else if (clampedScore < 90) {
    color = '#00d2ff'; // cyan
    statusText = 'Good';
  }

  return (
    <div className="relative inline-flex flex-col items-center justify-center">
      <svg width={size} height={size} className="transform -rotate-90">
        {/* Background track */}
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          stroke="#1e2336"
          strokeWidth={strokeWidth}
          fill="transparent"
        />
        {/* Progress bar */}
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          stroke={color}
          strokeWidth={strokeWidth}
          strokeDasharray={circumference}
          strokeDashoffset={strokeDashoffset}
          strokeLinecap="round"
          fill="transparent"
          style={{ transition: 'stroke-dashoffset 0.8s ease-in-out' }}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
        <span className="text-3xl font-bold font-mono tracking-tight text-white">
          {clampedScore}
        </span>
        <span className="text-[10px] uppercase tracking-wider font-semibold" style={{ color }}>
          {statusText}
        </span>
      </div>
    </div>
  );
};
