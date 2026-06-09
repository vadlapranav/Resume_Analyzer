"use client";

import { motion } from "framer-motion";
import {
  Eye, AlertTriangle, ShieldCheck, ShieldAlert,
  Clock, ThumbsUp, ThumbsDown
} from "lucide-react";
import type { RecruiterReviewData } from "@/lib/types";

interface RecruiterReviewProps {
  data: RecruiterReviewData;
}

export default function RecruiterReviewCard({ data }: RecruiterReviewProps) {
  const probability = data.interview_probability * 100;
  const probColor = probability >= 70 ? "#22c55e" : probability >= 45 ? "#f59e0b" : "#ef4444";

  return (
    <div className="space-y-5">
      {/* Header: Interview Probability */}
      <div className="glass-card p-6 flex flex-col sm:flex-row items-center gap-6">
        <div className="flex items-center gap-4">
          <div className="w-14 h-14 rounded-2xl bg-violet-500/10 border border-violet-500/20 flex items-center justify-center">
            <Eye size={24} className="text-violet-400" />
          </div>
          <div>
            <p className="text-xs text-zinc-500 uppercase tracking-wide font-medium">Interview Probability</p>
            <motion.p
              className="text-3xl font-bold"
              style={{ color: probColor }}
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: 0.3 }}
            >
              {probability.toFixed(0)}%
            </motion.p>
          </div>
        </div>
        <div className="flex-1 w-full">
          <div className="progress-bar h-3 rounded-full">
            <motion.div
              className="progress-bar-fill rounded-full"
              style={{ backgroundColor: probColor }}
              initial={{ width: 0 }}
              animate={{ width: `${probability}%` }}
              transition={{ duration: 1.5, ease: [0.4, 0, 0.2, 1] }}
            />
          </div>
        </div>
      </div>

      {/* Scan Simulation Scores */}
      {Object.keys(data.scan_simulation).length > 0 && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {Object.entries(data.scan_simulation).map(([key, dim], i) => (
            <motion.div
              key={key}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: i * 0.08 }}
              className="glass-card p-4"
            >
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs text-zinc-400 capitalize">{key.replace(/_/g, " ")}</span>
                <span
                  className="text-sm font-bold"
                  style={{ color: dim.score >= 7 ? "#22c55e" : dim.score >= 5 ? "#f59e0b" : "#ef4444" }}
                >
                  {dim.score}/{dim.max}
                </span>
              </div>
              <div className="progress-bar h-1.5">
                <motion.div
                  className="progress-bar-fill"
                  style={{
                    backgroundColor: dim.score >= 7 ? "#22c55e" : dim.score >= 5 ? "#f59e0b" : "#ef4444",
                  }}
                  initial={{ width: 0 }}
                  animate={{ width: `${(dim.score / dim.max) * 100}%` }}
                  transition={{ duration: 1, delay: 0.3 + i * 0.1 }}
                />
              </div>
              {dim.issues.length > 0 && (
                <ul className="mt-2 space-y-1">
                  {dim.issues.slice(0, 2).map((issue, j) => (
                    <li key={j} className="text-xs text-zinc-500 flex items-start gap-1.5">
                      <AlertTriangle size={10} className="text-amber-400 mt-0.5 flex-shrink-0" />
                      {issue}
                    </li>
                  ))}
                </ul>
              )}
              {dim.strengths.length > 0 && (
                <ul className="mt-2 space-y-1">
                  {dim.strengths.slice(0, 2).map((s, j) => (
                    <li key={j} className="text-xs text-zinc-500 flex items-start gap-1.5">
                      <ThumbsUp size={10} className="text-emerald-400 mt-0.5 flex-shrink-0" />
                      {s}
                    </li>
                  ))}
                </ul>
              )}
            </motion.div>
          ))}
        </div>
      )}

      {/* Red Flags */}
      {data.red_flags.length > 0 && (
        <div className="glass-card p-5 border border-red-500/10">
          <h4 className="text-sm font-semibold text-zinc-200 flex items-center gap-2 mb-3">
            <ShieldAlert size={16} className="text-red-400" />
            Red Flags
          </h4>
          <div className="space-y-3">
            {data.red_flags.map((flag, i) => (
              <div key={i} className="flex items-start gap-3 p-3 rounded-lg bg-red-500/5 border border-red-500/10">
                <AlertTriangle
                  size={14}
                  className={`mt-0.5 flex-shrink-0 ${
                    flag.severity === "high" ? "text-red-400" : "text-amber-400"
                  }`}
                />
                <div className="flex-1">
                  <p className="text-sm text-zinc-200">{flag.flag}</p>
                  {flag.suggestion && (
                    <p className="text-xs text-zinc-500 mt-1">💡 {flag.suggestion}</p>
                  )}
                </div>
                <span className={`badge ${
                  flag.severity === "high" ? "badge-danger" : "badge-warning"
                }`}>
                  {flag.severity}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Strong / Weak Sections */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {data.strong_sections.length > 0 && (
          <div className="glass-card p-4 border border-emerald-500/10">
            <h4 className="text-sm font-semibold text-zinc-200 flex items-center gap-2 mb-3">
              <ShieldCheck size={15} className="text-emerald-400" />
              Strong Sections
            </h4>
            <ul className="space-y-2">
              {data.strong_sections.map((s, i) => (
                <li key={i} className="text-xs text-zinc-400 flex items-start gap-2">
                  <ThumbsUp size={11} className="text-emerald-400 mt-0.5" />
                  {s}
                </li>
              ))}
            </ul>
          </div>
        )}

        {data.weak_sections.length > 0 && (
          <div className="glass-card p-4 border border-amber-500/10">
            <h4 className="text-sm font-semibold text-zinc-200 flex items-center gap-2 mb-3">
              <AlertTriangle size={15} className="text-amber-400" />
              Weak Sections
            </h4>
            <ul className="space-y-2">
              {data.weak_sections.map((s, i) => (
                <li key={i} className="text-xs text-zinc-400 flex items-start gap-2">
                  <ThumbsDown size={11} className="text-amber-400 mt-0.5" />
                  {s}
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>

      {/* Detailed Reasoning */}
      {data.detailed_reasoning && (
        <div className="glass-card p-5">
          <h4 className="text-sm font-semibold text-zinc-200 flex items-center gap-2 mb-3">
            <Clock size={15} className="text-zinc-400" />
            7-Second Scan Analysis
          </h4>
          <p className="text-sm text-zinc-400 leading-relaxed whitespace-pre-wrap">
            {data.detailed_reasoning}
          </p>
        </div>
      )}
    </div>
  );
}
