"use client";

import { motion } from "framer-motion";
import { Sparkles, ExternalLink } from "lucide-react";

export default function Navbar() {
  return (
    <motion.nav
      initial={{ opacity: 0, y: -10 }}
      animate={{ opacity: 1, y: 0 }}
      className="sticky top-0 z-50 border-b border-white/[0.04]"
      style={{
        background: "rgba(9, 9, 11, 0.8)",
        backdropFilter: "blur(16px)",
        WebkitBackdropFilter: "blur(16px)",
      }}
    >
      <div className="container-app flex items-center justify-between h-16">
        {/* Logo */}
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-indigo-500 to-violet-600 flex items-center justify-center shadow-lg shadow-indigo-500/20">
            <Sparkles size={18} className="text-white" />
          </div>
          <div>
            <h1 className="text-base font-bold text-zinc-100 tracking-tight leading-none">
              ResumeAI
            </h1>
            <p className="text-[10px] text-zinc-500 font-medium tracking-wider uppercase">
              ATS Optimizer
            </p>
          </div>
        </div>

        {/* Right side */}
        <div className="flex items-center gap-3">
          <span className="badge badge-accent text-xs hidden sm:inline-flex">
            v2.0
          </span>
          <a
            href="https://github.com"
            target="_blank"
            rel="noopener noreferrer"
            className="btn-icon"
            aria-label="GitHub"
            id="github-link"
          >
            <ExternalLink size={16} />
          </a>
        </div>
      </div>
    </motion.nav>
  );
}
