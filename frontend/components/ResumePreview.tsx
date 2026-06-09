"use client";

import { useEffect, useRef } from "react";
import { motion } from "framer-motion";
import { FileText, CheckCircle, Clock, XCircle } from "lucide-react";
import type { ResumeData, DiffView, DiffEntry } from "@/lib/types";

interface ResumePreviewProps {
  resumeData: ResumeData;
  diffView?: DiffView | null;
  decisions: Record<string, "accepted" | "rejected">;
  /** Map from section_name → diff entry (for highlighting) */
  onSectionClick?: (diffId: string) => void;
}

export default function ResumePreview({
  resumeData,
  diffView,
  decisions,
  onSectionClick,
}: ResumePreviewProps) {
  // Build a map: section_name → best matching diff entry
  const diffMap = buildDiffMap(diffView?.diffs ?? [], decisions);

  const contact = resumeData.contact ?? {};
  const contactParts = [
    contact.email,
    contact.phone,
    contact.location,
    contact.linkedin,
    contact.github,
  ].filter(Boolean);

  return (
    <div className="h-full flex flex-col">
      {/* Toolbar */}
      <div className="flex items-center justify-between mb-3 px-1">
        <div className="flex items-center gap-2">
          <FileText size={14} className="text-indigo-400" />
          <span className="text-xs font-semibold text-zinc-400 uppercase tracking-wider">
            Live Preview
          </span>
        </div>
        <div className="flex items-center gap-3 text-[11px] text-zinc-600">
          <span className="flex items-center gap-1 text-emerald-500">
            <CheckCircle size={10} /> accepted
          </span>
          <span className="flex items-center gap-1 text-amber-500">
            <Clock size={10} /> pending
          </span>
          <span className="flex items-center gap-1 text-red-500/60">
            <XCircle size={10} /> rejected
          </span>
        </div>
      </div>

      {/* Paper */}
      <div className="flex-1 overflow-y-auto overflow-x-hidden rounded-xl border border-white/[0.06] shadow-2xl shadow-black/40">
        <div className="resume-paper">
          {/* ── Header / Contact ── */}
          <div className="resume-header">
            <h1 className="resume-name">{contact.name || "Your Name"}</h1>
            {contactParts.length > 0 && (
              <p className="resume-contact">{contactParts.join(" · ")}</p>
            )}
          </div>

          {/* ── Summary ── */}
          {resumeData.summary && (
            <PreviewSection
              title="Professional Summary"
              sectionKey="summary"
              diffMap={diffMap}
              decisions={decisions}
              onSectionClick={onSectionClick}
            >
              <p className="resume-body-text">{
                getDisplayText("summary", resumeData.summary, diffMap, decisions)
              }</p>
            </PreviewSection>
          )}

          {/* ── Skills ── */}
          {resumeData.skills.length > 0 && (
            <PreviewSection
              title="Technical Skills"
              sectionKey="skills"
              diffMap={diffMap}
              decisions={decisions}
              onSectionClick={onSectionClick}
            >
              {Object.keys(resumeData.skill_categories).length > 0 ? (
                <div className="space-y-1">
                  {Object.entries(resumeData.skill_categories).map(([cat, skills]) => (
                    <p key={cat} className="resume-body-text">
                      <span className="font-semibold">{cat}:</span>{" "}
                      {skills.join(", ")}
                    </p>
                  ))}
                </div>
              ) : (
                <p className="resume-body-text">{resumeData.skills.join(" · ")}</p>
              )}
            </PreviewSection>
          )}

          {/* ── Experience ── */}
          {resumeData.experience.length > 0 && (
            <PreviewSection
              title="Professional Experience"
              sectionKey="experience"
              diffMap={diffMap}
              decisions={decisions}
              onSectionClick={onSectionClick}
            >
              <div className="space-y-4">
                {resumeData.experience.map((exp, i) => {
                  const sectionKey = `experience_${i}`;
                  const matched = diffMap[sectionKey] ?? diffMap["experience"];
                  const highlight = getHighlightClass(matched, decisions);
                  return (
                    <div
                      key={i}
                      className={`resume-exp-entry ${highlight ? `resume-highlight ${highlight}` : ""}`}
                      onClick={() => matched && onSectionClick?.(matched.id)}
                    >
                      <div className="flex justify-between items-baseline">
                        <p className="font-semibold text-[13px] text-gray-900">
                          {exp.title}
                          {exp.company && <span className="font-normal text-gray-600"> · {exp.company}</span>}
                        </p>
                        {exp.duration && (
                          <p className="text-[11px] text-gray-500 shrink-0 ml-2">{exp.duration}</p>
                        )}
                      </div>
                      {exp.bullet_points?.length > 0 ? (
                        <ul className="resume-bullets">
                          {exp.bullet_points.map((bp, j) => (
                            <li key={j}>{bp}</li>
                          ))}
                        </ul>
                      ) : exp.description ? (
                        <p className="resume-body-text mt-1">{exp.description}</p>
                      ) : null}
                    </div>
                  );
                })}
              </div>
            </PreviewSection>
          )}

          {/* ── Projects ── */}
          {resumeData.projects.length > 0 && (
            <PreviewSection
              title="Projects"
              sectionKey="projects"
              diffMap={diffMap}
              decisions={decisions}
              onSectionClick={onSectionClick}
            >
              <div className="space-y-3">
                {resumeData.projects.map((proj, i) => (
                  <div key={i}>
                    <p className="font-semibold text-[13px] text-gray-900">
                      {proj.name}
                      {proj.technologies?.length > 0 && (
                        <span className="font-normal text-gray-500 text-[11px]">
                          {" "}— {proj.technologies.slice(0, 5).join(", ")}
                        </span>
                      )}
                    </p>
                    {proj.description && (
                      <p className="resume-body-text">{proj.description}</p>
                    )}
                  </div>
                ))}
              </div>
            </PreviewSection>
          )}

          {/* ── Education ── */}
          {resumeData.education.length > 0 && (
            <PreviewSection
              title="Education"
              sectionKey="education"
              diffMap={diffMap}
              decisions={decisions}
              onSectionClick={onSectionClick}
            >
              <div className="space-y-2">
                {resumeData.education.map((edu, i) => (
                  <div key={i}>
                    <p className="font-semibold text-[13px] text-gray-900">
                      {edu.degree}
                      {edu.institution && <span className="font-normal text-gray-600"> · {edu.institution}</span>}
                      {edu.year && <span className="text-gray-500 text-[11px]"> ({edu.year})</span>}
                    </p>
                  </div>
                ))}
              </div>
            </PreviewSection>
          )}

          {/* ── Certifications ── */}
          {resumeData.certifications.length > 0 && (
            <PreviewSection
              title="Certifications"
              sectionKey="certifications"
              diffMap={diffMap}
              decisions={decisions}
              onSectionClick={onSectionClick}
            >
              <ul className="resume-bullets">
                {resumeData.certifications.map((cert, i) => (
                  <li key={i}>
                    {typeof cert === "string"
                      ? cert
                      : `${cert.name}${cert.issuer ? ` — ${cert.issuer}` : ""}${cert.year ? ` (${cert.year})` : ""}`}
                  </li>
                ))}
              </ul>
            </PreviewSection>
          )}
        </div>
      </div>
    </div>
  );
}

/* ── Preview Section ────────────────────────────── */

function PreviewSection({
  title,
  sectionKey,
  diffMap,
  decisions,
  children,
  onSectionClick,
}: {
  title: string;
  sectionKey: string;
  diffMap: Record<string, DiffEntry>;
  decisions: Record<string, "accepted" | "rejected">;
  children: React.ReactNode;
  onSectionClick?: (diffId: string) => void;
}) {
  const matched = diffMap[sectionKey];
  const highlight = matched ? getHighlightClass(matched, decisions) : null;

  return (
    <div
      className={`resume-section ${matched ? `cursor-pointer resume-section-clickable ${highlight ?? ""}` : ""}`}
      onClick={() => matched && onSectionClick?.(matched.id)}
    >
      <h2 className="resume-section-title">{title}</h2>
      {children}
    </div>
  );
}

/* ── Helpers ─────────────────────────────────────── */

function buildDiffMap(
  diffs: DiffEntry[],
  decisions: Record<string, "accepted" | "rejected">
): Record<string, DiffEntry> {
  const map: Record<string, DiffEntry> = {};
  for (const diff of diffs) {
    const key = diff.section_name.toLowerCase().replace(/\s+/g, "_");
    // Prefer higher score_impact diffs for a section
    if (!map[key] || diff.score_impact > map[key].score_impact) {
      map[key] = diff;
    }
  }
  return map;
}

function getHighlightClass(
  diff: DiffEntry | undefined,
  decisions: Record<string, "accepted" | "rejected">
): string | null {
  if (!diff) return null;
  const status = decisions[diff.id] ?? diff.status;
  if (status === "accepted") return "preview-accepted";
  if (status === "rejected") return "preview-rejected";
  return "preview-pending";
}

function getDisplayText(
  sectionKey: string,
  original: string,
  diffMap: Record<string, DiffEntry>,
  decisions: Record<string, "accepted" | "rejected">
): React.ReactNode {
  const diff = diffMap[sectionKey];
  if (!diff) return original;
  // Show optimized text if accepted by user in the UI, otherwise original
  const status = decisions[diff.id] ?? diff.status;
  if (status === "accepted") {
    const keywords = diff.keywords_added || [];
    if (keywords.length === 0) return diff.optimized_text;
    
    // Highlight keywords
    const escapedKeywords = keywords.map(kw => kw.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'));
    // Use word boundaries if possible, but fallback to direct match
    const regex = new RegExp(`(${escapedKeywords.join("|")})`, "gi");
    
    const parts = diff.optimized_text.split(regex);
    return (
      <>
        {parts.map((part, i) => {
          const isMatch = keywords.some(kw => kw.toLowerCase() === part.toLowerCase());
          if (isMatch) {
            return <mark key={i} className="bg-green-500/30 text-green-400 font-bold px-1 rounded inline-block mx-0.5">{part}</mark>;
          }
          return <span key={i}>{part}</span>;
        })}
      </>
    );
  }
  return original;
}
