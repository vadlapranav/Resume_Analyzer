"use client";

import { Clipboard, Sparkles, FileText } from "lucide-react";
import { motion } from "framer-motion";

interface JDInputProps {
  value: string;
  onChange: (value: string) => void;
  disabled?: boolean;
}

export default function JDInput({ value, onChange, disabled }: JDInputProps) {
  const handlePaste = async () => {
    try {
      const text = await navigator.clipboard.readText();
      if (text) onChange(text);
    } catch {
      // Clipboard API not available
    }
  };

  const wordCount = value.trim() ? value.trim().split(/\s+/).length : 0;

  return (
    <div>
      <label className="block text-sm font-medium text-zinc-300 mb-3">
        <span className="flex items-center gap-2">
          <FileText size={16} className="text-violet-400" />
          Job Description
        </span>
      </label>

      <div className="relative">
        <textarea
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder="Paste the full job description here...\n\nInclude responsibilities, requirements, qualifications, and preferred skills for the best analysis."
          className="input-field min-h-[200px] pr-12"
          disabled={disabled}
          id="jd-input"
        />

        {!disabled && (
          <motion.button
            whileHover={{ scale: 1.05 }}
            whileTap={{ scale: 0.95 }}
            onClick={handlePaste}
            className="absolute top-3 right-3 btn-icon"
            title="Paste from clipboard"
            aria-label="Paste from clipboard"
            id="paste-jd-btn"
          >
            <Clipboard size={16} />
          </motion.button>
        )}
      </div>

      <div className="flex items-center justify-between mt-2">
        <p className="text-xs text-zinc-500">
          {wordCount > 0 ? `${wordCount} words` : "Tip: More detail = better analysis"}
        </p>
        {wordCount >= 50 && (
          <motion.span
            initial={{ opacity: 0, x: 10 }}
            animate={{ opacity: 1, x: 0 }}
            className="flex items-center gap-1 text-xs text-emerald-400"
          >
            <Sparkles size={12} />
            Good length
          </motion.span>
        )}
      </div>
    </div>
  );
}
