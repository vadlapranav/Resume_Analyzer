
"use client";

import { motion } from "framer-motion";
import {
  UserCheck, Brain, Briefcase, TrendingUp, Shield, Target
} from "lucide-react";
import type { HMReviewData, HMDimension } from "@/lib/types";

interface HMReviewProps {
  data: HMReviewData;
}

const verdictConfig = {
  hire: {
    label: "HIRE",
    className: "verdict-hire",
    icon: <UserCheck size={20} />,
    description: "Strong candidate — proceed to interview",
  },
  maybe: {
    label: "MAYBE",
    className: "verdict-maybe",
    icon: <Target size={20} />,
    description: "Potential — needs further evaluation",
  },
  reject: {
    label: "REJECT",
    className: "verdict-reject",
    icon: <Shield size={20} />,
    description: "Not a strong fit for this role",
  },
};

const dimensionIcons: Record<string, React.ReactNode> = {
  technical_depth: <Brain size={16} className="text-indigo-400" />,
  project_complexity: <Briefcase size={16} className="text-violet-400" />,
  relevance: <Target size={16} className="text-cyan-400" />,
  business_impact: <TrendingUp size={16} className="text-emerald-400" />,
  ownership_signals: <Shield size={16} className="text-amber-400" />,
};

const dimensionLabels: Record<string, string> = {
  technical_depth: "Technical Depth",
  project_complexity: "Project Complexity",
  relevance: "Role Relevance",
  business_impact: "Business Impact",
  ownership_signals: "Ownership Signals",
};

export default function HMReviewCard({ data }: HMReviewProps) {
  const verdict = verdictConfig[data.verdict] || verdictConfig.maybe;
  const confidence = data.confidence * 100;

  const dimensions: [string, HMDimension][] = [
    ["technical_depth", data.technical_depth],
    ["project_complexity", data.project_complexity],
    ["relevance", data.relevance],
    ["business_impact", data.business_impact],
    ["ownership_signals", data.ownership_signals],
  ];

  return (
    <div className="space-y-5">
      {/* Verdict Header */}
      <motion.div
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        className={`glass-card p-6 ${verdict.className} rounded-xl`}
      >
        <div className="flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-white/5 flex items-center justify-center">
            {verdict.icon}
          </div>
          <div className="flex-1">
            <div className="flex items-center gap-3">
              <h3 className="text-xl font-bold">{verdict.label}</h3>
              <span className="badge bg-white/5 text-xs">
                {confidence.toFixed(0)}% confidence
              </span>
            </div>
            <p className="text-sm opacity-70 mt-0.5">{verdict.description}</p>
          </div>
        </div>
      </motion.div>

      {/* 5 Dimension Scores */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
        {dimensions.map(([key, dim], i) => {
          const scoreColor = dim.score >= 7 ? "#22c55e" : dim.score >= 5 ? "#f59e0b" : "#ef4444";
          return (
            <motion.div
              key={key}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: i * 0.08 }}
              className="glass-card p-4"
            >
              <div className="flex items-center gap-2 mb-2">
                {dimensionIcons[key]}
                <span className="text-sm font-medium text-zinc-300">
                  {dimensionLabels[key]}
                </span>
                <span
                  className="text-sm font-bold ml-auto"
                  style={{ color: scoreColor }}
                >
                  {dim.score}/{dim.max}
                </span>
              </div>
              <div className="progress-bar h-1.5 mb-2">
                <motion.div
                  className="progress-bar-fill"
                  style={{ backgroundColor: scoreColor }}
                  initial={{ width: 0 }}
                  animate={{ width: `${(dim.score / dim.max) * 100}%` }}
                  transition={{ duration: 1, delay: 0.3 + i * 0.1 }}
                />
              </div>
              {dim.assessment && (
                <p className="text-xs text-zinc-500 leading-relaxed">{dim.assessment}</p>
              )}
              {dim.evidence.length > 0 && (
                <ul className="mt-2 space-y-1">
                  {dim.evidence.slice(0, 2).map((e, j) => (
                    <li key={j} className="text-xs text-zinc-500 pl-3 border-l border-zinc-700">
                      {e}
                    </li>
                  ))}
                </ul>
              )}
              {dim.suggestion && (
                <p className="text-xs text-amber-400/80 mt-2">💡 {dim.suggestion}</p>
              )}
            </motion.div>
          );
        })}
      </div>

      {/* Detailed Reasoning */}
      {data.detailed_reasoning && (
        <div className="glass-card p-5">
          <h4 className="text-sm font-semibold text-zinc-200 flex items-center gap-2 mb-3">
            <Brain size={15} className="text-indigo-400" />
            Hiring Manager Assessment
          </h4>
          <p className="text-sm text-zinc-400 leading-relaxed whitespace-pre-wrap">
            {data.detailed_reasoning}
          </p>
        </div>
      )}
    </div>
  );
}
