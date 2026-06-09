"use client";

import { useState, useCallback } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  BarChart3, Search, Eye, UserCheck, GitCompare, Download,
  Zap, ArrowRight, CheckCircle2, Clock
} from "lucide-react";

import Navbar from "@/components/Navbar";
import FileUpload from "@/components/FileUpload";
import JDInput from "@/components/JDInput";
import AnalysisProgressView from "@/components/AnalysisProgress";
import ScoreGauge, { SubScoreBar } from "@/components/ScoreGauge";
import KeywordGapView from "@/components/KeywordGapView";
import RecruiterReviewCard from "@/components/RecruiterReviewCard";
import HMReviewCard from "@/components/HMReviewCard";
import DiffViewComponent from "@/components/DiffViewComponent";
import ResumePreview from "@/components/ResumePreview";

import { runFullAnalysis, applyChanges, exportResume } from "@/lib/api";
import type { FullAnalysisResponse, AnalysisStep } from "@/lib/types";

type AppView = "input" | "analyzing" | "results";
type ResultTab = "ats" | "keywords" | "recruiter" | "hm" | "diff" | "export";

export default function MainApp() {
  // ── State ──────────────────────────────────────────
  const [view, setView] = useState<AppView>("input");
  const [file, setFile] = useState<File | null>(null);
  const [jdText, setJdText] = useState("");
  const [useAI, setUseAI] = useState(true);
  const [currentStep, setCurrentStep] = useState<AnalysisStep>("uploading");
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<FullAnalysisResponse | null>(null);
  const [activeTab, setActiveTab] = useState<ResultTab>("ats");
  const [decisions, setDecisions] = useState<Record<string, "accepted" | "rejected">>({});
  const [showPreview, setShowPreview] = useState(true);
  const [isExporting, setIsExporting] = useState(false);
  const [isApplying, setIsApplying] = useState(false);

  // ── Handlers ───────────────────────────────────────

  const handleAnalyze = useCallback(async () => {
    if (!file || !jdText.trim()) return;

    setView("analyzing");
    setError(null);
    setCurrentStep("uploading");

    // Simulate progress steps (the backend does all steps in one call)
    const steps: AnalysisStep[] = [
      "uploading", "parsing_resume", "parsing_jd", "ats_analysis",
      "keyword_gaps", "recruiter_review", "hm_review", "rewriting",
      "generating_diffs",
    ];

    let stepIndex = 0;
    const interval = setInterval(() => {
      stepIndex++;
      if (stepIndex < steps.length) {
        setCurrentStep(steps[stepIndex]);
      } else {
        clearInterval(interval);
      }
    }, 1500);

    try {
      const data = await runFullAnalysis(file, jdText, useAI);
      clearInterval(interval);
      
      // Rapidly step through any remaining steps to show they were completed
      const finishRemainingSteps = async () => {
        while (stepIndex < steps.length - 1) {
          stepIndex++;
          setCurrentStep(steps[stepIndex]);
          await new Promise((r) => setTimeout(r, 200));
        }
        setCurrentStep("complete");
        setTimeout(() => setView("results"), 1000);
      };
      
      setResult(data);
      finishRemainingSteps();

    } catch (err) {
      clearInterval(interval);
      setCurrentStep("error");
      setError(err instanceof Error ? err.message : "Analysis failed");
    }
  }, [file, jdText, useAI]);

  const handleDiffDecision = useCallback((diffId: string, status: "accepted" | "rejected") => {
    setDecisions((prev) => {
      // Toggle off if same status
      if (prev[diffId] === status) {
        const next = { ...prev };
        delete next[diffId];
        return next;
      }
      return { ...prev, [diffId]: status };
    });
  }, []);

  const handleApplyChanges = useCallback(async () => {
    if (!result?.analysis_id || Object.keys(decisions).length === 0) return;
    setIsApplying(true);
    try {
      const decisionList = Object.entries(decisions).map(([diff_id, status]) => ({
        diff_id,
        status,
      }));
      await applyChanges(result.analysis_id, decisionList);
    } catch (err) {
      console.error("Apply changes failed:", err);
    } finally {
      setIsApplying(false);
    }
  }, [result, decisions]);

  const handleExport = useCallback(async (format: "docx" | "pdf", useOriginalFormat?: boolean) => {
    if (!result?.analysis_id) return;
    setIsExporting(true);
    try {
      const acceptedIds = Object.entries(decisions)
        .filter(([, s]) => s === "accepted")
        .map(([id]) => id);

      const blob = await exportResume(result.analysis_id, format, acceptedIds, useOriginalFormat);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `optimized_resume.docx`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    } catch (err) {
      console.error("Export failed:", err);
    } finally {
      setIsExporting(false);
    }
  }, [result, decisions]);

  const handleReset = useCallback(() => {
    setView("input");
    setFile(null);
    setJdText("");
    setResult(null);
    setDecisions({});
    setError(null);
    setCurrentStep("uploading");
  }, []);

  // ── Render ─────────────────────────────────────────

  return (
    <div className="min-h-screen flex flex-col">
      <Navbar />

      <AnimatePresence mode="wait">
        {view === "input" && (
          <motion.div
            key="input"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="flex-1"
          >
            <InputView
              file={file}
              jdText={jdText}
              useAI={useAI}
              onFileSelect={setFile}
              onJDChange={setJdText}
              onUseAIChange={setUseAI}
              onAnalyze={handleAnalyze}
            />
          </motion.div>
        )}

        {view === "analyzing" && (
          <motion.div
            key="analyzing"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="flex-1"
          >
            <AnalysisProgressView currentStep={currentStep} error={error} />
            {error && (
              <div className="text-center pb-8">
                <button onClick={handleReset} className="btn-secondary">
                  Try Again
                </button>
              </div>
            )}
          </motion.div>
        )}

        {view === "results" && result && (
          <motion.div
            key="results"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="flex-1"
          >
            <ResultsView
              result={result}
              activeTab={activeTab}
              onTabChange={setActiveTab}
              decisions={decisions}
              onDiffDecision={handleDiffDecision}
              onApplyChanges={handleApplyChanges}
              onExport={handleExport}
              isExporting={isExporting}
              isApplying={isApplying}
              onReset={handleReset}
              showPreview={showPreview}
              onTogglePreview={() => setShowPreview((p) => !p)}
            />
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

/* ═══════════════════════════════════════════════════════
   INPUT VIEW
   ═══════════════════════════════════════════════════════ */

function InputView({
  file,
  jdText,
  useAI,
  onFileSelect,
  onJDChange,
  onUseAIChange,
  onAnalyze,
}: {
  file: File | null;
  jdText: string;
  useAI: boolean;
  onFileSelect: (f: File) => void;
  onJDChange: (v: string) => void;
  onUseAIChange: (v: boolean) => void;
  onAnalyze: () => void;
}) {
  const canAnalyze = file && jdText.trim().length > 20;

  return (
    <>
      {/* Hero Section */}
      <section className="relative overflow-hidden">
        {/* Background Glow */}
        <div
          className="absolute inset-0 pointer-events-none"
          style={{ background: "var(--gradient-glow)" }}
        />
        <div className="absolute top-20 left-1/4 w-72 h-72 bg-indigo-500/5 rounded-full blur-3xl" />
        <div className="absolute top-40 right-1/4 w-96 h-96 bg-violet-500/5 rounded-full blur-3xl" />

        <div className="container-app relative z-10 py-16 sm:py-24 text-center">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6 }}
          >
            <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-indigo-500/10 border border-indigo-500/20 text-indigo-300 text-xs font-medium mb-6">
              <Zap size={12} />
              AI-Powered Resume Optimization
            </div>
            <h1 className="text-4xl sm:text-5xl lg:text-6xl font-bold tracking-tight text-zinc-50 leading-[1.1] max-w-3xl mx-auto">
              Land More Interviews with{" "}
              <span className="bg-clip-text text-transparent bg-gradient-to-r from-indigo-400 via-violet-400 to-purple-400">
                AI-Optimized
              </span>{" "}
              Resumes
            </h1>
            <p className="text-lg text-zinc-400 mt-5 max-w-2xl mx-auto leading-relaxed">
              Upload your resume and paste a job description. Our 12-step AI engine
              analyzes ATS compatibility, simulates recruiter and hiring manager reviews,
              and suggests targeted optimizations.
            </p>
          </motion.div>

          {/* Feature Pills */}
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.3, duration: 0.5 }}
            className="flex flex-wrap items-center justify-center gap-3 mt-8"
          >
            {[
              { icon: <BarChart3 size={13} />, text: "ATS Scoring" },
              { icon: <Search size={13} />, text: "Keyword Gap Analysis" },
              { icon: <Eye size={13} />, text: "Recruiter Simulation" },
              { icon: <UserCheck size={13} />, text: "HM Assessment" },
              { icon: <GitCompare size={13} />, text: "Smart Rewrites" },
              { icon: <Download size={13} />, text: "Export" },
            ].map((item, i) => (
              <span key={i} className="chip text-xs">
                {item.icon}
                {item.text}
              </span>
            ))}
          </motion.div>
        </div>
      </section>

      {/* Upload + JD Input Section */}
      <section className="container-app pb-20 -mt-4">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.4, duration: 0.5 }}
          className="glass-card p-8 max-w-3xl mx-auto"
        >
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <FileUpload onFileSelect={onFileSelect} selectedFile={file} />
            <JDInput value={jdText} onChange={onJDChange} />
          </div>

          {/* AI Toggle + Analyze Button */}
          <div className="flex flex-col sm:flex-row items-center justify-between mt-8 pt-6 border-t border-white/[0.04]">
            <label className="flex items-center gap-3 cursor-pointer mb-4 sm:mb-0">
              <div className="relative">
                <input
                  type="checkbox"
                  checked={useAI}
                  onChange={(e) => onUseAIChange(e.target.checked)}
                  className="sr-only peer"
                  id="ai-toggle"
                />
                <div className="w-10 h-5 bg-zinc-700 rounded-full peer-checked:bg-indigo-500 transition-colors" />
                <div className="absolute top-0.5 left-0.5 w-4 h-4 bg-white rounded-full shadow transition-transform peer-checked:translate-x-5" />
              </div>
              <span className="text-sm text-zinc-400">
                AI-powered analysis
                <span className="text-xs text-zinc-600 ml-1">(recommended)</span>
              </span>
            </label>

            <motion.button
              whileHover={canAnalyze ? { scale: 1.02 } : {}}
              whileTap={canAnalyze ? { scale: 0.98 } : {}}
              onClick={onAnalyze}
              disabled={!canAnalyze}
              className={`btn-primary flex items-center gap-2 ${
                !canAnalyze ? "opacity-40 cursor-not-allowed" : ""
              }`}
              id="analyze-btn"
            >
              Analyze Resume
              <ArrowRight size={16} />
            </motion.button>
          </div>
        </motion.div>

        {/* How it works */}
        <div className="max-w-3xl mx-auto mt-12">
          <h3 className="text-center text-sm text-zinc-500 font-medium uppercase tracking-wider mb-6">
            How it works
          </h3>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            {[
              {
                step: "1",
                title: "Upload & Paste",
                desc: "Add your resume (PDF/DOCX) and paste the target job description",
              },
              {
                step: "2",
                title: "AI Analysis",
                desc: "12-step pipeline scores ATS fit, finds gaps, and simulates reviews",
              },
              {
                step: "3",
                title: "Optimize & Export",
                desc: "Review AI suggestions, accept changes, and download your optimized resume",
              },
            ].map((item, i) => (
              <motion.div
                key={i}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.5 + i * 0.1 }}
                className="glass-card glass-card-hover p-5 text-center"
              >
                <div className="w-10 h-10 rounded-xl bg-indigo-500/10 border border-indigo-500/20 text-indigo-400 text-sm font-bold flex items-center justify-center mx-auto mb-3">
                  {item.step}
                </div>
                <h4 className="text-sm font-semibold text-zinc-200">{item.title}</h4>
                <p className="text-xs text-zinc-500 mt-1.5 leading-relaxed">{item.desc}</p>
              </motion.div>
            ))}
          </div>
        </div>
      </section>
    </>
  );
}

/* ═══════════════════════════════════════════════════════
   RESULTS VIEW
   ═══════════════════════════════════════════════════════ */

function ResultsView({
  result,
  activeTab,
  onTabChange,
  decisions,
  onDiffDecision,
  onApplyChanges,
  onExport,
  isExporting,
  isApplying,
  onReset,
  showPreview,
  onTogglePreview,
}: {
  result: FullAnalysisResponse;
  activeTab: ResultTab;
  onTabChange: (tab: ResultTab) => void;
  decisions: Record<string, "accepted" | "rejected">;
  onDiffDecision: (id: string, status: "accepted" | "rejected") => void;
  onApplyChanges: () => void;
  onExport: (format: "docx" | "pdf", useOriginalFormat?: boolean) => void;
  isExporting: boolean;
  isApplying: boolean;
  onReset: () => void;
  showPreview: boolean;
  onTogglePreview: () => void;
}) {
  const tabs: { id: ResultTab; label: string; icon: React.ReactNode; available: boolean }[] = [
    { id: "ats", label: "ATS Score", icon: <BarChart3 size={14} />, available: !!result.ats_scores },
    { id: "keywords", label: "Keywords", icon: <Search size={14} />, available: !!result.keyword_gaps },
    { id: "recruiter", label: "Recruiter", icon: <Eye size={14} />, available: !!result.recruiter_review },
    { id: "hm", label: "Hiring Mgr", icon: <UserCheck size={14} />, available: !!result.hm_review },
    { id: "diff", label: "Optimize", icon: <GitCompare size={14} />, available: !!result.diff_view },
    { id: "export", label: "Export", icon: <Download size={14} />, available: true },
  ];

  return (
    <div className="container-app py-8 pb-20">
      {/* Top Bar */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 mb-6">
        <div>
          <h2 className="text-xl font-bold text-zinc-100 flex items-center gap-2">
            <CheckCircle2 size={20} className="text-emerald-400" />
            Analysis Complete
          </h2>
          <p className="text-sm text-zinc-500 mt-1 flex items-center gap-2">
            <Clock size={12} />
            Processed in {result.processing_time_seconds.toFixed(1)}s
            {result.resume_data?.filename && (
              <span>• {result.resume_data.filename}</span>
            )}
          </p>
        </div>
        <button onClick={onReset} className="btn-secondary text-sm" id="new-analysis-btn">
          New Analysis
        </button>
      </div>

      {/* Tab Navigation */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between mb-6 gap-4">
        <div className="tab-nav overflow-x-auto w-full sm:w-auto">
          {tabs.filter(t => t.available).map((tab) => (
            <button
              key={tab.id}
              onClick={() => onTabChange(tab.id)}
              className={`tab-btn flex items-center gap-1.5 whitespace-nowrap ${
                activeTab === tab.id ? "active" : ""
              }`}
              id={`tab-${tab.id}`}
            >
              {tab.icon}
              {tab.label}
            </button>
          ))}
        </div>

        {/* Toggle Preview Button (Only on Optimize Tab) */}
        {activeTab === "diff" && (
          <button
            onClick={onTogglePreview}
            className={`flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs font-medium border transition-colors ${
              showPreview
                ? "bg-indigo-500/20 border-indigo-500/40 text-indigo-300"
                : "bg-white/[0.03] border-white/[0.08] text-zinc-400 hover:text-zinc-200"
            }`}
          >
            <Eye size={14} />
            {showPreview ? "Hide Live Preview" : "Show Live Preview"}
          </button>
        )}
      </div>

      {/* Tab Content */}
      <AnimatePresence mode="wait">
        <motion.div
          key={activeTab}
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -8 }}
          transition={{ duration: 0.2 }}
        >
          {activeTab === "ats" && result.ats_scores && (
            <ATSTab ats={result.ats_scores} />
          )}
          {activeTab === "keywords" && result.keyword_gaps && (
            <KeywordGapView data={result.keyword_gaps} />
          )}
          {activeTab === "recruiter" && result.recruiter_review && (
            <RecruiterReviewCard data={result.recruiter_review} />
          )}
          {activeTab === "hm" && result.hm_review && (
            <HMReviewCard data={result.hm_review} />
          )}
          {activeTab === "diff" && result.diff_view && (
            <div className={showPreview && result.resume_data ? "split-panel" : ""}>
              {/* Left: Diff Cards */}
              <div>
                <DiffViewComponent
                  data={result.diff_view}
                  onDecision={onDiffDecision}
                  decisions={decisions}
                  duplicateReport={result.duplicate_report}
                />
              </div>
              {/* Right: Live Preview */}
              {showPreview && result.resume_data && (
                <div className="sticky top-4 max-h-[calc(100vh-120px)] flex flex-col">
                  <ResumePreview
                    resumeData={result.resume_data}
                    diffView={result.diff_view}
                    decisions={decisions}
                  />
                </div>
              )}
            </div>
          )}
          {activeTab === "export" && (
            <ExportTab
              analysisId={result.analysis_id}
              decisions={decisions}
              onApplyChanges={onApplyChanges}
              onExport={onExport}
              isExporting={isExporting}
              isApplying={isApplying}
              hasDiffs={!!result.diff_view && result.diff_view.diffs.length > 0}
              fileType={result.resume_data?.file_type ?? null}
            />
          )}
        </motion.div>
      </AnimatePresence>
    </div>
  );
}

/* ── ATS Tab ──────────────────────────────────────── */

function ATSTab({ ats }: { ats: NonNullable<FullAnalysisResponse["ats_scores"]> }) {
  const subscoreEntries = Object.entries(ats.subscores);

  return (
    <div className="space-y-6">
      {/* Overall Score */}
      <div className="glass-card p-8 flex flex-col items-center">
        <ScoreGauge score={ats.overall} label="Overall ATS Score" size={200} strokeWidth={12} />
      </div>

      {/* Sub-Scores */}
      <div className="glass-card p-6">
        <h3 className="text-sm font-semibold text-zinc-200 mb-5">Score Breakdown</h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-x-8 gap-y-4">
          <SubScoreBar label="Keyword Match" score={ats.keyword_match} weight={0.25} />
          <SubScoreBar label="Skill Match" score={ats.skill_match} weight={0.20} />
          <SubScoreBar label="Experience Match" score={ats.experience_match} weight={0.20} />
          <SubScoreBar label="Education Match" score={ats.education_match} weight={0.10} />
          <SubScoreBar label="Project Match" score={ats.project_match} weight={0.15} />
          <SubScoreBar label="Domain Match" score={ats.domain_match} weight={0.10} />
        </div>
      </div>

      {/* Reasoning */}
      {ats.reasoning.length > 0 && (
        <div className="glass-card p-5">
          <h3 className="text-sm font-semibold text-zinc-200 mb-3">Analysis Reasoning</h3>
          <ul className="space-y-2">
            {ats.reasoning.map((reason, i) => (
              <li key={i} className="text-sm text-zinc-400 flex items-start gap-2">
                <span className="text-indigo-400 mt-0.5">•</span>
                {reason}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Detailed Subscores */}
      {subscoreEntries.length > 0 && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {subscoreEntries.map(([key, sub]) => (
            <div key={key} className="glass-card p-4">
              <h4 className="text-xs text-zinc-400 capitalize mb-1">{key.replace(/_/g, " ")}</h4>
              <p className="text-2xl font-bold text-zinc-200">{sub.score.toFixed(1)}</p>
              <p className="text-xs text-zinc-600 mt-1 font-mono">{sub.formula}</p>
              {sub.details && Object.keys(sub.details).length > 0 && (
                <div className="mt-2 space-y-0.5">
                  {Object.entries(sub.details).slice(0, 3).map(([dk, dv]) => (
                    <p key={dk} className="text-xs text-zinc-500">
                      {dk.replace(/_/g, " ")}: <span className="text-zinc-300">{String(dv)}</span>
                    </p>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

/* ── Export Tab ────────────────────────────────────── */

function ExportTab({
  analysisId,
  decisions,
  onApplyChanges,
  onExport,
  isExporting,
  isApplying,
  hasDiffs,
  fileType,
}: {
  analysisId?: string | null;
  decisions: Record<string, "accepted" | "rejected">;
  onApplyChanges: () => void;
  onExport: (format: "docx" | "pdf", useOriginalFormat?: boolean) => void;
  isExporting: boolean;
  isApplying: boolean;
  hasDiffs: boolean;
  fileType?: string | null;
}) {
  const acceptedCount = Object.values(decisions).filter((d) => d === "accepted").length;
  const isDocxUpload = fileType === ".docx";

  return (
    <div className="max-w-xl mx-auto space-y-6">
      <div className="glass-card p-8 text-center">
        <div className="w-16 h-16 rounded-2xl bg-indigo-500/10 border border-indigo-500/20 flex items-center justify-center mx-auto mb-5">
          <Download size={28} className="text-indigo-400" />
        </div>
        <h3 className="text-lg font-semibold text-zinc-200">Export Optimized Resume</h3>
        <p className="text-sm text-zinc-500 mt-2">
          {hasDiffs
            ? `${acceptedCount} change${acceptedCount !== 1 ? "s" : ""} will be applied to your resume.`
            : "Download your resume with analysis insights."}
        </p>

        {hasDiffs && acceptedCount > 0 && (
          <button
            onClick={onApplyChanges}
            disabled={isApplying}
            className="btn-secondary mt-4 inline-flex items-center gap-2"
            id="apply-changes-btn"
          >
            {isApplying ? <div className="spinner w-4 h-4" /> : <CheckCircle2 size={14} />}
            Apply {acceptedCount} Change{acceptedCount !== 1 ? "s" : ""}
          </button>
        )}

        <div className="flex flex-col items-center gap-4 mt-6">
          {/* Primary: Original-format export (when .docx uploaded) */}
          {isDocxUpload && (
            <div className="w-full max-w-xs">
              <motion.button
                whileHover={{ scale: 1.02 }}
                whileTap={{ scale: 0.98 }}
                onClick={() => onExport("docx", true)}
                disabled={isExporting}
                className="btn-primary w-full flex items-center justify-center gap-2"
                id="export-original-btn"
              >
                {isExporting ? <div className="spinner w-4 h-4" /> : <Download size={16} />}
                Download with Original Formatting
              </motion.button>
              <p className="text-xs text-zinc-600 text-center mt-2">
                Your fonts, layout &amp; template are preserved
              </p>
            </div>
          )}

          {/* Standard exports */}
          <div className="flex items-center justify-center gap-4">
            <motion.button
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
              onClick={() => onExport("docx", false)}
              disabled={isExporting}
              className={`flex items-center gap-2 ${isDocxUpload ? "btn-secondary" : "btn-primary"}`}
              id="export-docx-btn"
            >
              {isExporting ? <div className="spinner w-4 h-4" /> : <Download size={16} />}
              {isDocxUpload ? "Standard DOCX" : "Download DOCX"}
            </motion.button>
          </div>
        </div>
      </div>
    </div>
  );
}
