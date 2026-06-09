"use client";

import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  GitCompare, Check, X, ArrowUp, Sparkles, ChevronDown, ChevronUp,
  AlignLeft, AlignJustify, AlertTriangle, AlertCircle,
} from "lucide-react";
import type { DiffView as DiffViewType, DiffEntry, WordDiffToken, DuplicateReport } from "@/lib/types";

interface DiffViewProps {
  data: DiffViewType;
  onDecision: (diffId: string, status: "accepted" | "rejected") => void;
  decisions: Record<string, "accepted" | "rejected">;
  duplicateReport?: DuplicateReport | null;
}

export default function DiffViewComponent({ data, onDecision, decisions, duplicateReport }: DiffViewProps) {
  const { diffs, summary } = data;
  const [diffMode, setDiffMode] = useState<"word" | "block">("word");
  const acceptedCount = Object.values(decisions).filter((d) => d === "accepted").length;
  const rejectedCount = Object.values(decisions).filter((d) => d === "rejected").length;

  return (
    <div className="space-y-5">
      {/* Summary Bar */}
      <div className="glass-card p-5">
        <div className="flex flex-wrap items-center gap-4 justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-indigo-500/10 border border-indigo-500/20 flex items-center justify-center">
              <GitCompare size={18} className="text-indigo-400" />
            </div>
            <div>
              <p className="text-sm font-medium text-zinc-200">
                {summary.total_changes} Optimization{summary.total_changes !== 1 ? "s" : ""} Suggested
              </p>
              <p className="text-xs text-zinc-500">
                Review each change • Accept to include in export
              </p>
            </div>
          </div>
          <div className="flex items-center gap-4">
            {/* Diff Mode Toggle */}
            <div className="flex items-center gap-1 bg-white/[0.04] rounded-lg p-1 border border-white/[0.06]">
              <button
                onClick={() => setDiffMode("word")}
                className={`flex items-center gap-1.5 px-2.5 py-1 rounded-md text-xs font-medium transition-colors ${
                  diffMode === "word"
                    ? "bg-indigo-500/20 text-indigo-300"
                    : "text-zinc-500 hover:text-zinc-300"
                }`}
              >
                <AlignJustify size={12} /> Word diff
              </button>
              <button
                onClick={() => setDiffMode("block")}
                className={`flex items-center gap-1.5 px-2.5 py-1 rounded-md text-xs font-medium transition-colors ${
                  diffMode === "block"
                    ? "bg-indigo-500/20 text-indigo-300"
                    : "text-zinc-500 hover:text-zinc-300"
                }`}
              >
                <AlignLeft size={12} /> Block diff
              </button>
            </div>
            <div className="flex items-center gap-4 text-xs">
              <span className="flex items-center gap-1.5 text-emerald-400">
                <Check size={14} /> {acceptedCount} accepted
              </span>
              <span className="flex items-center gap-1.5 text-red-400">
                <X size={14} /> {rejectedCount} rejected
              </span>
              {summary.estimated_total_score_boost > 0 && (
                <span className="badge badge-success flex items-center gap-1">
                  <ArrowUp size={10} />
                  +{summary.estimated_total_score_boost.toFixed(1)} est. boost
                </span>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Duplicate Issues Panel */}
      {duplicateReport && duplicateReport.summary.total_issues > 0 && (
        <DuplicateIssuesPanel report={duplicateReport} />
      )}

      {/* Individual Diffs */}
      <div className="space-y-4">
        {diffs
          .sort((a, b) => a.display_order - b.display_order)
          .map((diff, i) => (
            <DiffCard
              key={diff.id}
              diff={diff}
              index={i}
              status={decisions[diff.id]}
              diffMode={diffMode}
              onAccept={() => onDecision(diff.id, "accepted")}
              onReject={() => onDecision(diff.id, "rejected")}
            />
          ))}
      </div>

      {/* Keywords Added */}
      {summary.all_keywords_added.length > 0 && (
        <div className="glass-card p-4">
          <h4 className="text-sm font-semibold text-zinc-200 flex items-center gap-2 mb-3">
            <Sparkles size={14} className="text-indigo-400" />
            Keywords Added by Optimizations
          </h4>
          <div className="flex flex-wrap gap-2">
            {summary.all_keywords_added.map((kw, i) => (
              <span key={i} className="chip text-xs border-indigo-500/20 text-indigo-300">
                {kw}
              </span>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

/* ── Duplicate Issues Panel ───────────────────────── */

function DuplicateIssuesPanel({ report }: { report: DuplicateReport }) {
  const [expanded, setExpanded] = useState(false);
  const { summary, issues } = report;
  const hasCritical = summary.critical_count > 0;

  return (
    <motion.div
      initial={{ opacity: 0, y: -8 }}
      animate={{ opacity: 1, y: 0 }}
      className={`glass-card border overflow-hidden ${
        hasCritical ? "border-red-500/30" : "border-amber-500/30"
      }`}
    >
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full flex items-center justify-between p-4"
      >
        <div className="flex items-center gap-3">
          <div className={`w-9 h-9 rounded-xl flex items-center justify-center ${
            hasCritical ? "bg-red-500/10 border border-red-500/20" : "bg-amber-500/10 border border-amber-500/20"
          }`}>
            <AlertTriangle size={16} className={hasCritical ? "text-red-400" : "text-amber-400"} />
          </div>
          <div className="text-left">
            <p className="text-sm font-medium text-zinc-200">
              ATS Anti-Pattern Check
            </p>
            <p className="text-xs text-zinc-500">
              {summary.critical_count > 0 && `${summary.critical_count} critical`}
              {summary.critical_count > 0 && summary.warning_count > 0 && " · "}
              {summary.warning_count > 0 && `${summary.warning_count} warnings`}
              {" "}found
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <span className="text-xs text-zinc-500">{expanded ? "Hide" : "Show"}</span>
          {expanded ? <ChevronUp size={14} className="text-zinc-500" /> : <ChevronDown size={14} className="text-zinc-500" />}
        </div>
      </button>

      <AnimatePresence>
        {expanded && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            className="overflow-hidden"
          >
            <div className="px-4 pb-4 space-y-2.5">
              {issues.map((issue, i) => (
                <div
                  key={i}
                  className={`rounded-lg p-3 border text-sm ${
                    issue.severity === "critical"
                      ? "bg-red-500/5 border-red-500/20"
                      : "bg-amber-500/5 border-amber-500/20"
                  }`}
                >
                  <div className="flex items-start gap-2.5">
                    <AlertCircle
                      size={14}
                      className={`mt-0.5 shrink-0 ${
                        issue.severity === "critical" ? "text-red-400" : "text-amber-400"
                      }`}
                    />
                    <div>
                      <p className="text-xs font-semibold text-zinc-200 mb-1">
                        <span className={`inline-block px-1.5 py-0.5 rounded text-[10px] mr-1.5 ${
                          issue.severity === "critical"
                            ? "bg-red-500/20 text-red-300"
                            : "bg-amber-500/20 text-amber-300"
                        }`}>
                          {issue.severity.toUpperCase()}
                        </span>
                        {issue.issue_type.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase())}
                        {" "}<span className="text-zinc-400 font-normal">·</span>{" "}
                        <span className="text-indigo-300">&quot;{issue.keyword}&quot;</span>
                      </p>
                      <p className="text-xs text-zinc-400 leading-relaxed">{issue.recommendation}</p>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
}

/* ── Individual Diff Card ─────────────────────────── */

function DiffCard({
  diff,
  index,
  status,
  diffMode,
  onAccept,
  onReject,
}: {
  diff: DiffEntry;
  index: number;
  status?: "accepted" | "rejected";
  diffMode: "word" | "block";
  onAccept: () => void;
  onReject: () => void;
}) {
  const [expanded, setExpanded] = useState(true);

  const borderClass =
    status === "accepted"
      ? "border-emerald-500/30"
      : status === "rejected"
      ? "border-red-500/30 opacity-60"
      : "border-white/[0.06]";

  const hasWordDiff =
    diff.word_diff_original?.length > 0 || diff.word_diff_optimized?.length > 0;

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.05 }}
      className={`glass-card border ${borderClass} overflow-hidden transition-all duration-300`}
    >
      {/* Header */}
      <div className="flex items-center justify-between p-4 pb-0">
        <div className="flex items-center gap-3">
          <span className="badge badge-accent capitalize text-xs">{diff.section_name}</span>
          <span className="badge text-xs bg-white/[0.03] text-zinc-400 capitalize">
            {diff.change_type}
          </span>
          {diff.score_impact > 0 && (
            <span className="badge badge-success text-xs flex items-center gap-0.5">
              <ArrowUp size={9} /> +{diff.score_impact.toFixed(1)}
            </span>
          )}
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={onAccept}
            className={`btn-icon w-8 h-8 transition-colors ${
              status === "accepted"
                ? "bg-emerald-500/20 border-emerald-500/40 text-emerald-400"
                : "hover:border-emerald-500/40 hover:text-emerald-400"
            }`}
            title="Accept change"
            aria-label="Accept change"
          >
            <Check size={14} />
          </button>
          <button
            onClick={onReject}
            className={`btn-icon w-8 h-8 transition-colors ${
              status === "rejected"
                ? "bg-red-500/20 border-red-500/40 text-red-400"
                : "hover:border-red-500/40 hover:text-red-400"
            }`}
            title="Reject change"
            aria-label="Reject change"
          >
            <X size={14} />
          </button>
          <button
            onClick={() => setExpanded(!expanded)}
            className="btn-icon w-8 h-8"
            aria-label={expanded ? "Collapse" : "Expand"}
          >
            {expanded ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
          </button>
        </div>
      </div>

      {/* Reason */}
      <div className="px-4 pt-2">
        <p className="text-xs text-zinc-500">{diff.reason_for_change}</p>
      </div>

      {/* Diff Content */}
      <AnimatePresence>
        {expanded && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.2 }}
            className="overflow-hidden"
          >
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3 p-4">
              {/* Original */}
              <div className="diff-original rounded-lg p-4">
                <p className="text-xs font-medium text-red-400 mb-2 flex items-center gap-1.5">
                  <X size={12} /> Original
                </p>
                {diffMode === "word" && hasWordDiff ? (
                  <WordDiffRenderer tokens={diff.word_diff_original} side="original" />
                ) : (
                  <p className="text-sm text-zinc-300 leading-relaxed whitespace-pre-wrap">
                    {diff.original_text}
                  </p>
                )}
              </div>
              {/* Optimized */}
              <div className="diff-optimized rounded-lg p-4">
                <p className="text-xs font-medium text-emerald-400 mb-2 flex items-center gap-1.5">
                  <Check size={12} /> Optimized
                </p>
                {diffMode === "word" && hasWordDiff ? (
                  <WordDiffRenderer tokens={diff.word_diff_optimized} side="optimized" />
                ) : (
                  <p className="text-sm text-zinc-300 leading-relaxed whitespace-pre-wrap">
                    {diff.optimized_text}
                  </p>
                )}
              </div>
            </div>

            {/* Keywords added */}
            {diff.keywords_added.length > 0 && (
              <div className="px-4 pb-4">
                <div className="flex flex-wrap gap-1.5">
                  <span className="text-xs text-zinc-500 mr-1">Keywords added:</span>
                  {diff.keywords_added.map((kw, i) => (
                    <span key={i} className="text-xs text-indigo-300 bg-indigo-500/10 px-2 py-0.5 rounded-full">
                      +{kw}
                    </span>
                  ))}
                </div>
              </div>
            )}

            {/* Factual basis */}
            {diff.factual_basis && (
              <div className="px-4 pb-4">
                <p className="text-xs text-zinc-600 italic">
                  <span className="text-zinc-500 not-italic font-medium">Factual basis: </span>
                  {diff.factual_basis}
                </p>
              </div>
            )}
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
}

/* ── Word Diff Renderer ───────────────────────────── */

function WordDiffRenderer({
  tokens,
  side,
}: {
  tokens: WordDiffToken[];
  side: "original" | "optimized";
}) {
  if (!tokens || tokens.length === 0) {
    return <p className="text-sm text-zinc-500 italic">No diff data</p>;
  }

  return (
    <p className="text-sm text-zinc-300 leading-relaxed">
      {tokens.map((token, i) => {
        if (token.type === "unchanged") {
          return <span key={i}>{token.text} </span>;
        }
        if (token.type === "removed") {
          return (
            <span
              key={i}
              className="bg-red-500/20 text-red-300 line-through rounded px-0.5 mx-0.5"
            >
              {token.text}
            </span>
          );
        }
        if (token.type === "added") {
          return (
            <span
              key={i}
              className="bg-emerald-500/20 text-emerald-300 rounded px-0.5 mx-0.5"
            >
              {token.text}
            </span>
          );
        }
        return <span key={i}>{token.text} </span>;
      })}
    </p>
  );
}
