"use client";

import { motion } from "framer-motion";
import { CheckCircle, XCircle, AlertTriangle, Target, ArrowUp, Minus } from "lucide-react";
import type { KeywordGapReport } from "@/lib/types";

interface KeywordGapProps {
  data: KeywordGapReport;
}

export default function KeywordGapView({ data }: KeywordGapProps) {
  const { matched_keywords, missing_keywords, weak_keywords, overused_keywords, impact_ranked_actions, summary } = data;

  return (
    <div className="space-y-6">
      {/* Summary Stats Row */}
      <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
        <StatBox label="Total JD Keywords" value={summary.total_jd_keywords} color="text-zinc-300" />
        <StatBox label="Matched" value={summary.matched_count} color="text-emerald-400" />
        <StatBox label="Missing" value={summary.missing_count} color="text-red-400" />
        <StatBox label="Weak" value={summary.weak_count} color="text-amber-400" />
        <StatBox label="Coverage" value={`${summary.coverage_percentage.toFixed(0)}%`} color="text-indigo-400" />
      </div>

      {/* Impact Actions */}
      {impact_ranked_actions.length > 0 && (
        <div className="glass-card p-5">
          <h4 className="text-sm font-semibold text-zinc-200 flex items-center gap-2 mb-4">
            <Target size={16} className="text-indigo-400" />
            Top Impact Actions
          </h4>
          <div className="space-y-2">
            {impact_ranked_actions.slice(0, 5).map((action, i) => (
              <motion.div
                key={i}
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: i * 0.1 }}
                className="flex items-center gap-3 p-3 rounded-lg bg-white/[0.02] border border-white/[0.04]"
              >
                <span className="w-7 h-7 rounded-lg bg-indigo-500/10 text-indigo-400 text-xs font-bold flex items-center justify-center flex-shrink-0">
                  {action.rank}
                </span>
                <span className="text-sm text-zinc-300 flex-1">{action.action}</span>
                <span className="badge badge-success text-xs flex items-center gap-1">
                  <ArrowUp size={10} />
                  +{action.estimated_score_boost.toFixed(1)}
                </span>
              </motion.div>
            ))}
          </div>
        </div>
      )}

      {/* Keyword Lists */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {/* Matched */}
        {matched_keywords.length > 0 && (
          <KeywordSection
            title="Matched Keywords"
            icon={<CheckCircle size={15} className="text-emerald-400" />}
            borderColor="border-emerald-500/20"
          >
            <div className="flex flex-wrap gap-2">
              {matched_keywords.map((kw, i) => (
                <span key={i} className="chip text-xs border-emerald-500/20 text-emerald-300 bg-emerald-500/5">
                  {kw.keyword}
                  <span className="text-emerald-500/60">×{kw.frequency_resume}</span>
                </span>
              ))}
            </div>
          </KeywordSection>
        )}

        {/* Missing */}
        {missing_keywords.length > 0 && (
          <KeywordSection
            title="Missing Keywords"
            icon={<XCircle size={15} className="text-red-400" />}
            borderColor="border-red-500/20"
          >
            <div className="space-y-2">
              {missing_keywords.slice(0, 8).map((kw, i) => (
                <div key={i} className="flex items-start gap-2 text-xs">
                  <Minus size={12} className="text-red-400 mt-0.5 flex-shrink-0" />
                  <div>
                    <span className="text-zinc-200 font-medium">{kw.keyword}</span>
                    {kw.recommendation && (
                      <p className="text-zinc-500 mt-0.5">{kw.recommendation}</p>
                    )}
                  </div>
                  <span className={`badge ml-auto flex-shrink-0 ${
                    kw.importance === "critical" ? "badge-danger" :
                    kw.importance === "high" ? "badge-warning" : "badge-accent"
                  }`}>
                    {kw.importance}
                  </span>
                </div>
              ))}
            </div>
          </KeywordSection>
        )}

        {/* Weak */}
        {weak_keywords.length > 0 && (
          <KeywordSection
            title="Weak Keywords"
            icon={<AlertTriangle size={15} className="text-amber-400" />}
            borderColor="border-amber-500/20"
          >
            <div className="space-y-2">
              {weak_keywords.slice(0, 6).map((kw, i) => (
                <div key={i} className="text-xs">
                  <div className="flex items-center justify-between">
                    <span className="text-zinc-200 font-medium">{kw.keyword}</span>
                    <span className="text-zinc-500">You: {kw.frequency_resume} | JD: {kw.frequency_jd}</span>
                  </div>
                  {kw.recommendation && (
                    <p className="text-zinc-500 mt-0.5">{kw.recommendation}</p>
                  )}
                </div>
              ))}
            </div>
          </KeywordSection>
        )}

        {/* Overused */}
        {overused_keywords.length > 0 && (
          <KeywordSection
            title="Overused Keywords"
            icon={<AlertTriangle size={15} className="text-orange-400" />}
            borderColor="border-orange-500/20"
          >
            <div className="flex flex-wrap gap-2">
              {overused_keywords.map((kw, i) => (
                <span key={i} className="chip text-xs border-orange-500/20 text-orange-300 bg-orange-500/5">
                  {kw.keyword}
                  <span className="text-orange-500/60">×{kw.frequency_resume}</span>
                </span>
              ))}
            </div>
          </KeywordSection>
        )}
      </div>
    </div>
  );
}

function StatBox({ label, value, color }: { label: string; value: string | number; color: string }) {
  return (
    <div className="glass-card p-3 text-center">
      <p className={`text-xl font-bold ${color}`}>{value}</p>
      <p className="text-xs text-zinc-500 mt-1">{label}</p>
    </div>
  );
}

function KeywordSection({
  title,
  icon,
  borderColor,
  children,
}: {
  title: string;
  icon: React.ReactNode;
  borderColor: string;
  children: React.ReactNode;
}) {
  return (
    <div className={`glass-card p-4 border ${borderColor}`}>
      <h4 className="text-sm font-semibold text-zinc-200 flex items-center gap-2 mb-3">
        {icon} {title}
      </h4>
      {children}
    </div>
  );
}
