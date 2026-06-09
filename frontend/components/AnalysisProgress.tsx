"use client";

import { motion } from "framer-motion";
import { ANALYSIS_STEPS } from "@/lib/types";
import type { AnalysisStep } from "@/lib/types";

interface AnalysisProgressProps {
  currentStep: AnalysisStep;
  error?: string | null;
}

export default function AnalysisProgressView({ currentStep, error }: AnalysisProgressProps) {
  const currentIndex = ANALYSIS_STEPS.findIndex((s) => s.step === currentStep);
  const current = ANALYSIS_STEPS[currentIndex] || ANALYSIS_STEPS[0];
  const progress = currentStep === "complete"
    ? 100
    : currentStep === "error"
    ? (currentIndex / (ANALYSIS_STEPS.length - 1)) * 100
    : (currentIndex / (ANALYSIS_STEPS.length - 1)) * 100;

  return (
    <div className="flex flex-col items-center justify-center min-h-[60vh] px-4">
      <motion.div
        className="glass-card p-10 max-w-md w-full text-center"
        initial={{ opacity: 0, scale: 0.95 }}
        animate={{ opacity: 1, scale: 1 }}
      >
        {/* Animated Spinner / Check */}
        <div className="mx-auto mb-6 relative w-20 h-20">
          {currentStep === "error" ? (
            <div className="w-20 h-20 rounded-full bg-red-500/10 border-2 border-red-500/30 flex items-center justify-center">
              <span className="text-red-400 text-2xl">✕</span>
            </div>
          ) : currentStep === "complete" ? (
            <motion.div
              initial={{ scale: 0 }}
              animate={{ scale: 1 }}
              transition={{ type: "spring", stiffness: 200 }}
              className="w-20 h-20 rounded-full bg-emerald-500/10 border-2 border-emerald-500/30 flex items-center justify-center"
            >
              <span className="text-emerald-400 text-2xl">✓</span>
            </motion.div>
          ) : (
            <>
              <div className="absolute inset-0 rounded-full border-2 border-indigo-500/20" />
              <motion.div
                className="absolute inset-0 rounded-full border-2 border-transparent border-t-indigo-500"
                animate={{ rotate: 360 }}
                transition={{ duration: 1, repeat: Infinity, ease: "linear" }}
              />
              <div className="absolute inset-0 flex items-center justify-center">
                <span className="text-lg font-bold text-indigo-400">
                  {currentIndex + 1}
                </span>
              </div>
            </>
          )}
        </div>

        {/* Label */}
        <motion.p
          key={currentStep}
          initial={{ opacity: 0, y: 5 }}
          animate={{ opacity: 1, y: 0 }}
          className="text-lg font-medium text-zinc-200 mb-2"
        >
          {error ? "Analysis Failed" : current.label}
        </motion.p>

        {error && (
          <p className="text-sm text-red-400 mb-4">{error}</p>
        )}

        {/* Progress Bar */}
        <div className="progress-bar h-2 mt-6 mb-3">
          <motion.div
            className="progress-bar-fill"
            style={{
              backgroundColor: error ? "#ef4444" : currentStep === "complete" ? "#22c55e" : "#6366f1",
            }}
            initial={{ width: 0 }}
            animate={{ width: `${progress}%` }}
            transition={{ duration: 0.5 }}
          />
        </div>

        <p className="text-xs text-zinc-500">
          Step {currentIndex + 1} of {ANALYSIS_STEPS.length}
        </p>

        {/* Step Dots */}
        <div className="flex items-center justify-center gap-1.5 mt-4">
          {ANALYSIS_STEPS.map((step, i) => (
            <motion.div
              key={step.step}
              className="w-2 h-2 rounded-full"
              style={{
                backgroundColor:
                  i < currentIndex
                    ? "#22c55e"
                    : i === currentIndex
                    ? error
                      ? "#ef4444"
                      : "#6366f1"
                    : "rgba(255,255,255,0.08)",
              }}
              animate={i === currentIndex && !error && currentStep !== "complete" ? {
                scale: [1, 1.3, 1],
              } : {}}
              transition={{ duration: 1, repeat: Infinity }}
            />
          ))}
        </div>
      </motion.div>
    </div>
  );
}
