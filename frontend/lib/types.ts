/**
 * TypeScript types matching backend Pydantic schemas exactly.
 * These mirror backend/models/schemas.py for full type safety.
 */

// ── Contact ──────────────────────────────────────────
export interface ContactInfo {
  name?: string | null;
  email?: string | null;
  phone?: string | null;
  location?: string | null;
  linkedin?: string | null;
  github?: string | null;
}

// ── Education ────────────────────────────────────────
export interface Education {
  degree?: string | null;
  institution?: string | null;
  year?: string | null;
  field_of_study?: string | null;
  gpa?: string | null;
}

// ── Experience ───────────────────────────────────────
export interface Experience {
  title?: string | null;
  company?: string | null;
  duration?: string | null;
  description?: string | null;
  bullet_points: string[];
  technologies_used: string[];
}

// ── Projects ─────────────────────────────────────────
export interface Project {
  name?: string | null;
  description?: string | null;
  technologies: string[];
  url?: string | null;
  metrics: string[];
}

// ── Certifications ───────────────────────────────────
export interface Certification {
  name?: string | null;
  issuer?: string | null;
  year?: string | null;
}

// ── Resume Data ─────────────────────────────────────────────────
export interface ResumeData {
  id?: string | null;
  filename?: string | null;
  raw_text?: string | null;
  contact: ContactInfo;
  skills: string[];
  education: Education[];
  experience: Experience[];
  projects: Project[];
  certifications: Certification[];
  achievements: string[];
  summary?: string | null;
  skill_categories: Record<string, string[]>;
  file_type?: string | null; // ".pdf" or ".docx" — used for original-format export
}

// ── Job Description ──────────────────────────────────
export interface ATSKeyword {
  keyword: string;
  importance: string;
  category: string;
}

export interface CandidateArchetype {
  seniority_level?: string | null;
  role_type?: string | null;
  ideal_background?: string | null;
}

export interface HiringIntent {
  urgency: string;
  team_growth: boolean;
  replacement: boolean;
  signals: string[];
}

export interface JobDescriptionData {
  id?: string | null;
  title?: string | null;
  company?: string | null;
  required_skills: string[];
  preferred_skills: string[];
  frameworks: string[];
  technologies: string[];
  responsibilities: string[];
  qualifications: string[];
  education_requirements: string[];
  soft_skills: string[];
  domain_knowledge: string[];
  experience_years?: string | null;
  top_ats_keywords: ATSKeyword[];
  candidate_archetype?: CandidateArchetype | null;
  hiring_intent?: HiringIntent | null;
  hidden_expectations: string[];
}

// ── ATS Scores ───────────────────────────────────────
export interface SubScoreDetail {
  score: number;
  weight: number;
  weighted_contribution: number;
  formula: string;
  details: Record<string, unknown>;
}

export interface ATSScores {
  overall: number;
  keyword_match: number;
  skill_match: number;
  experience_match: number;
  education_match: number;
  project_match: number;
  domain_match: number;
  subscores: Record<string, SubScoreDetail>;
  reasoning: string[];
  score_formula: string;
}

// ── Keyword Gap ──────────────────────────────────────
export interface MatchedKeyword {
  keyword: string;
  frequency_resume: number;
  frequency_jd: number;
  placement_quality: string;
}

export interface MissingKeyword {
  keyword: string;
  importance: string;
  impact_score: number;
  recommendation: string;
}

export interface WeakKeyword {
  keyword: string;
  frequency_resume: number;
  frequency_jd: number;
  recommendation: string;
}

export interface OverusedKeyword {
  keyword: string;
  frequency_resume: number;
  frequency_jd: number;
  recommendation: string;
}

export interface ImpactAction {
  rank: number;
  action: string;
  type: string;
  estimated_score_boost: number;
}

export interface KeywordGapSummary {
  total_jd_keywords: number;
  matched_count: number;
  missing_count: number;
  weak_count: number;
  overused_count: number;
  coverage_percentage: number;
}

export interface KeywordGapReport {
  matched_keywords: MatchedKeyword[];
  missing_keywords: MissingKeyword[];
  weak_keywords: WeakKeyword[];
  overused_keywords: OverusedKeyword[];
  missing_technologies: string[];
  missing_domains: string[];
  impact_ranked_actions: ImpactAction[];
  summary: KeywordGapSummary;
}

// ── Recruiter Review ─────────────────────────────────
export interface ScanDimension {
  score: number;
  max: number;
  issues: string[];
  strengths: string[];
}

export interface RedFlag {
  flag: string;
  severity: string;
  suggestion: string;
}

export interface RecruiterReviewData {
  interview_probability: number;
  scan_simulation: Record<string, ScanDimension>;
  red_flags: RedFlag[];
  skipped_sections: string[];
  weak_sections: string[];
  strong_sections: string[];
  detailed_reasoning: string;
}

// ── Hiring Manager Review ────────────────────────────
export interface HMDimension {
  score: number;
  max: number;
  assessment: string;
  evidence: string[];
  suggestion?: string | null;
}

export interface HMReviewData {
  verdict: "hire" | "maybe" | "reject";
  confidence: number;
  technical_depth: HMDimension;
  project_complexity: HMDimension;
  relevance: HMDimension;
  business_impact: HMDimension;
  ownership_signals: HMDimension;
  detailed_reasoning: string;
}

// ── Word-Level Diff Tokens ──────────────────────────────────────────
export interface WordDiffToken {
  text: string;
  type: "unchanged" | "added" | "removed";
}

// ── Duplicate Checker ──────────────────────────────────────────
export interface DuplicateIssue {
  issue_type: "keyword_stuffing" | "phrase_repetition" | "variant_duplication" | "section_redundancy";
  severity: "critical" | "warning" | "info";
  keyword: string;
  occurrences: number;
  threshold: number;
  recommendation: string;
}

export interface DuplicateReport {
  issues: DuplicateIssue[];
  summary: {
    total_issues: number;
    critical_count: number;
    warning_count: number;
    has_keyword_stuffing: boolean;
    has_phrase_repetition: boolean;
    has_variant_duplication: boolean;
    has_section_redundancy: boolean;
  };
}

// ── Diff View ─────────────────────────────────────────────────
export interface DiffEntry {
  id: string;
  section_name: string;
  display_order: number;
  original_text: string;
  optimized_text: string;
  reason_for_change: string;
  change_type: string;
  keywords_added: string[];
  score_impact: number;
  status: "pending" | "accepted" | "rejected";
  factual_basis: string;
  word_diff_original: WordDiffToken[];
  word_diff_optimized: WordDiffToken[];
}

export interface DiffSummary {
  total_changes: number;
  by_type: Record<string, number>;
  by_section: Record<string, number>;
  estimated_total_score_boost: number;
  all_keywords_added: string[];
}

export interface DiffView {
  diffs: DiffEntry[];
  summary: DiffSummary;
}

// ── Full Analysis Response ────────────────────────────────────────────
export interface FullAnalysisResponse {
  success: boolean;
  message: string;
  analysis_id?: string | null;
  resume_data?: ResumeData | null;
  jd_data?: JobDescriptionData | null;
  ats_scores?: ATSScores | null;
  keyword_gaps?: KeywordGapReport | null;
  duplicate_report?: DuplicateReport | null;
  recruiter_review?: RecruiterReviewData | null;
  hm_review?: HMReviewData | null;
  diff_view?: DiffView | null;
  processing_time_seconds: number;
}

// ── Analysis Step (for progress tracking) ────────────
export type AnalysisStep =
  | "uploading"
  | "parsing_resume"
  | "parsing_jd"
  | "ats_analysis"
  | "keyword_gaps"
  | "recruiter_review"
  | "hm_review"
  | "rewriting"
  | "generating_diffs"
  | "complete"
  | "error";

export interface AnalysisProgress {
  step: AnalysisStep;
  stepNumber: number;
  totalSteps: number;
  label: string;
}

export const ANALYSIS_STEPS: AnalysisProgress[] = [
  { step: "uploading", stepNumber: 0, totalSteps: 9, label: "Uploading files..." },
  { step: "parsing_resume", stepNumber: 1, totalSteps: 9, label: "Parsing resume..." },
  { step: "parsing_jd", stepNumber: 2, totalSteps: 9, label: "Analyzing job description..." },
  { step: "ats_analysis", stepNumber: 3, totalSteps: 9, label: "Computing ATS scores..." },
  { step: "keyword_gaps", stepNumber: 4, totalSteps: 9, label: "Finding keyword gaps..." },
  { step: "recruiter_review", stepNumber: 5, totalSteps: 9, label: "Simulating recruiter review..." },
  { step: "hm_review", stepNumber: 6, totalSteps: 9, label: "Simulating hiring manager..." },
  { step: "rewriting", stepNumber: 7, totalSteps: 9, label: "Optimizing resume..." },
  { step: "generating_diffs", stepNumber: 8, totalSteps: 9, label: "Generating changes..." },
  { step: "complete", stepNumber: 9, totalSteps: 9, label: "Analysis complete!" },
];
