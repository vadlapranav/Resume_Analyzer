"use client";

import { useEffect, useState } from "react";
import { motion } from "framer-motion";

interface ScoreGaugeProps {
  score: number;
  maxScore?: number;
  size?: number;
  strokeWidth?: number;
  label: string;
  sublabel?: string;
  colorClass?: string;
}

function getScoreColor(score: number): string {
  if (score >= 80) return "#22c55e";
  if (score >= 60) return "#f59e0b";
  if (score >= 40) return "#f97316";
  return "#ef4444";
}

function getScoreLabel(score: number): string {
  if (score >= 85) return "Excellent";
  if (score >= 70) return "Good";
  if (score >= 55) return "Fair";
  if (score >= 40) return "Needs Work";
  return "Low";
}

export default function ScoreGauge({
  score,
  maxScore = 100,
  size = 160,
  strokeWidth = 10,
  label,
  sublabel,
}: ScoreGaugeProps) {
  const [animatedScore, setAnimatedScore] = useState(0);
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const normalizedScore = Math.min(score, maxScore);
  const offset = circumference - (normalizedScore / maxScore) * circumference;
  const color = getScoreColor(normalizedScore);

  useEffect(() => {
    const timer = setTimeout(() => setAnimatedScore(normalizedScore), 100);
    return () => clearTimeout(timer);
  }, [normalizedScore]);

  return (
    <div className="flex flex-col items-center">
      <div className="relative" style={{ width: size, height: size }}>
        <svg width={size} height={size} className="score-ring">
          {/* Background ring */}
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="none"
            stroke="rgba(255,255,255,0.06)"
            strokeWidth={strokeWidth}
          />
          {/* Score fill ring */}
          <motion.circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="none"
            stroke={color}
            strokeWidth={strokeWidth}
            strokeLinecap="round"
            strokeDasharray={circumference}
            initial={{ strokeDashoffset: circumference }}
            animate={{ strokeDashoffset: offset }}
            transition={{ duration: 1.5, ease: [0.4, 0, 0.2, 1], delay: 0.2 }}
            style={{ filter: `drop-shadow(0 0 8px ${color}40)` }}
          />
        </svg>
        {/* Center score text */}
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <motion.span
            className="text-3xl font-bold"
            style={{ color }}
            initial={{ opacity: 0, scale: 0.5 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.5, delay: 0.5 }}
          >
            {Math.round(animatedScore)}
          </motion.span>
          <span className="text-xs text-zinc-500 mt-0.5">/ {maxScore}</span>
        </div>
      </div>
      <p className="text-sm font-medium text-zinc-200 mt-3">{label}</p>
      {sublabel ? (
        <p className="text-xs text-zinc-500 mt-0.5">{sublabel}</p>
      ) : (
        <p className="text-xs mt-0.5" style={{ color }}>
          {getScoreLabel(normalizedScore)}
        </p>
      )}
    </div>
  );
}

/* ── Sub-Score Bar ─────────────────────────────────── */

interface SubScoreBarProps {
  label: string;
  score: number;
  weight: number;
  maxScore?: number;
}

export function SubScoreBar({ label, score, weight, maxScore = 100 }: SubScoreBarProps) {
  const color = getScoreColor(score);
  const percentage = (score / maxScore) * 100;

  return (
    <div className="space-y-1.5">
      <div className="flex items-center justify-between text-sm">
        <span className="text-zinc-300">{label}</span>
        <div className="flex items-center gap-2">
          <span className="text-xs text-zinc-500">{(weight * 100).toFixed(0)}% weight</span>
          <span className="font-semibold" style={{ color }}>
            {score.toFixed(1)}
          </span>
        </div>
      </div>
      <div className="progress-bar">
        <motion.div
          className="progress-bar-fill"
          style={{ backgroundColor: color }}
          initial={{ width: 0 }}
          animate={{ width: `${percentage}%` }}
          transition={{ duration: 1.2, ease: [0.4, 0, 0.2, 1], delay: 0.3 }}
        />
      </div>
    </div>
  );
}
