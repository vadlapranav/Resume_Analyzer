/**
 * API Client for ATS Resume Optimizer backend.
 * Handles all HTTP communication with the FastAPI backend.
 */

import type { FullAnalysisResponse } from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

/**
 * Run the full 12-step analysis pipeline.
 * Sends resume file + JD text to POST /api/v1/analyze
 */
export async function runFullAnalysis(
  file: File,
  jdText: string,
  useAI: boolean = true
): Promise<FullAnalysisResponse> {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("jd_text", jdText);
  formData.append("use_ai", useAI.toString());

  const response = await fetch(`${API_BASE}/api/v1/analyze`, {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: "Analysis failed" }));
    throw new Error(error.detail || `HTTP ${response.status}`);
  }

  return response.json();
}

/**
 * Apply accept/reject decisions on resume diffs.
 */
export async function applyChanges(
  analysisId: string,
  decisions: { diff_id: string; status: "accepted" | "rejected" }[]
): Promise<{
  success: boolean;
  message: string;
  accepted_count: number;
  rejected_count: number;
  estimated_score_boost: number;
  total_keywords_added: string[];
}> {
  const formData = new FormData();
  formData.append("analysis_id", analysisId);
  formData.append("decisions_json", JSON.stringify(decisions));

  const response = await fetch(`${API_BASE}/api/v1/apply-changes`, {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: "Failed" }));
    throw new Error(error.detail || `HTTP ${response.status}`);
  }

  return response.json();
}

/**
 * Export the optimized resume as PDF or DOCX.
 * Returns a Blob for download.
 */
export async function exportResume(
  analysisId: string,
  format: "docx" | "pdf" = "docx",
  acceptedDiffIds: string[] = [],
  useOriginalFormat?: boolean
): Promise<Blob> {
  const formData = new FormData();
  formData.append("analysis_id", analysisId);
  formData.append("format", format);
  formData.append("accepted_diff_ids", JSON.stringify(acceptedDiffIds));

  // "yes" = always use in-place DOCX edit, "auto" = use if .docx upload, "no" = always standard
  if (useOriginalFormat === true) {
    formData.append("use_original_format", "yes");
  } else if (useOriginalFormat === false) {
    formData.append("use_original_format", "no");
  }
  // if undefined: backend defaults to "auto"

  const response = await fetch(`${API_BASE}/api/v1/export`, {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: "Export failed" }));
    throw new Error(error.detail || `HTTP ${response.status}`);
  }

  return response.blob();
}

/**
 * Health check.
 */
export async function healthCheck(): Promise<{
  status: string;
  version: string;
  engines: string[];
}> {
  const response = await fetch(`${API_BASE}/api/health`);
  return response.json();
}
