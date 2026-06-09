"""
Pydantic models for request/response validation.

Covers all API endpoints with strict JSON schemas.
Every response model matches the engine output formats.
"""

from pydantic import BaseModel, Field
from typing import Optional


# ── Contact ───────────────────────────────────────────────

class ContactInfo(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    linkedin: Optional[str] = None
    github: Optional[str] = None


# ── Education ─────────────────────────────────────────────

class Education(BaseModel):
    degree: Optional[str] = None
    institution: Optional[str] = None
    year: Optional[str] = None
    field_of_study: Optional[str] = None
    gpa: Optional[str] = None


# ── Experience ────────────────────────────────────────────

class Experience(BaseModel):
    title: Optional[str] = None
    company: Optional[str] = None
    duration: Optional[str] = None
    description: Optional[str] = None
    bullet_points: list[str] = Field(default_factory=list)
    technologies_used: list[str] = Field(default_factory=list)


# ── Projects ──────────────────────────────────────────────

class Project(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    technologies: list[str] = Field(default_factory=list)
    url: Optional[str] = None
    metrics: list[str] = Field(default_factory=list)


# ── Certifications ────────────────────────────────────────

class Certification(BaseModel):
    name: Optional[str] = None
    issuer: Optional[str] = None
    year: Optional[str] = None


# ── Resume Data ───────────────────────────────────────────

class ResumeData(BaseModel):
    """Structured data extracted from a resume."""
    id: Optional[str] = None
    filename: Optional[str] = None
    raw_text: Optional[str] = None
    contact: ContactInfo = Field(default_factory=ContactInfo)
    skills: list[str] = Field(default_factory=list)
    education: list[Education] = Field(default_factory=list)
    experience: list[Experience] = Field(default_factory=list)
    projects: list[Project] = Field(default_factory=list)
    certifications: list[Certification] = Field(default_factory=list)
    achievements: list[str] = Field(default_factory=list)
    summary: Optional[str] = None
    skill_categories: dict[str, list[str]] = Field(default_factory=dict)
    file_type: Optional[str] = None  # .pdf or .docx — used for original-format export


# ── Job Description ───────────────────────────────────────

class ATSKeyword(BaseModel):
    keyword: str
    importance: str = "medium"  # critical, high, medium, low
    category: str = "technical"

class CandidateArchetype(BaseModel):
    seniority_level: Optional[str] = None
    role_type: Optional[str] = None
    ideal_background: Optional[str] = None

class HiringIntent(BaseModel):
    urgency: str = "medium"
    team_growth: bool = False
    replacement: bool = False
    signals: list[str] = Field(default_factory=list)

class JobDescriptionData(BaseModel):
    """Structured data extracted from a job description."""
    id: Optional[str] = None
    title: Optional[str] = None
    company: Optional[str] = None
    raw_text: Optional[str] = None
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    frameworks: list[str] = Field(default_factory=list)
    technologies: list[str] = Field(default_factory=list)
    responsibilities: list[str] = Field(default_factory=list)
    qualifications: list[str] = Field(default_factory=list)
    education_requirements: list[str] = Field(default_factory=list)
    soft_skills: list[str] = Field(default_factory=list)
    domain_knowledge: list[str] = Field(default_factory=list)
    experience_years: Optional[str] = None
    top_ats_keywords: list[ATSKeyword] = Field(default_factory=list)
    candidate_archetype: Optional[CandidateArchetype] = None
    hiring_intent: Optional[HiringIntent] = None
    hidden_expectations: list[str] = Field(default_factory=list)


# ── ATS Scores ────────────────────────────────────────────

class SubScoreDetail(BaseModel):
    score: float = 0.0
    weight: float = 0.0
    weighted_contribution: float = 0.0
    formula: str = ""
    details: dict = Field(default_factory=dict)

class ATSScores(BaseModel):
    overall: float = 0.0
    keyword_match: float = 0.0
    skill_match: float = 0.0
    experience_match: float = 0.0
    education_match: float = 0.0
    project_match: float = 0.0
    domain_match: float = 0.0
    subscores: dict[str, SubScoreDetail] = Field(default_factory=dict)
    reasoning: list[str] = Field(default_factory=list)
    score_formula: str = ""


# ── Keyword Gap ───────────────────────────────────────────

class MatchedKeyword(BaseModel):
    keyword: str
    frequency_resume: int = 0
    frequency_jd: int = 0
    placement_quality: str = "medium"

class MissingKeyword(BaseModel):
    keyword: str
    importance: str = "medium"
    impact_score: float = 0.0
    recommendation: str = ""

class WeakKeyword(BaseModel):
    keyword: str
    frequency_resume: int = 0
    frequency_jd: int = 0
    recommendation: str = ""

class OverusedKeyword(BaseModel):
    keyword: str
    frequency_resume: int = 0
    frequency_jd: int = 0
    recommendation: str = ""

class ImpactAction(BaseModel):
    rank: int
    action: str
    type: str = "missing"
    estimated_score_boost: float = 0.0

class KeywordGapSummary(BaseModel):
    total_jd_keywords: int = 0
    matched_count: int = 0
    missing_count: int = 0
    weak_count: int = 0
    overused_count: int = 0
    coverage_percentage: float = 0.0

class KeywordGapReport(BaseModel):
    matched_keywords: list[MatchedKeyword] = Field(default_factory=list)
    missing_keywords: list[MissingKeyword] = Field(default_factory=list)
    weak_keywords: list[WeakKeyword] = Field(default_factory=list)
    overused_keywords: list[OverusedKeyword] = Field(default_factory=list)
    missing_technologies: list[str] = Field(default_factory=list)
    missing_domains: list[str] = Field(default_factory=list)
    impact_ranked_actions: list[ImpactAction] = Field(default_factory=list)
    summary: KeywordGapSummary = Field(default_factory=KeywordGapSummary)


# ── Recruiter Review ──────────────────────────────────────

class ScanDimension(BaseModel):
    score: float = 5.0
    max: float = 10.0
    issues: list[str] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list)

class RedFlag(BaseModel):
    flag: str
    severity: str = "medium"
    suggestion: str = ""

class RecruiterReviewData(BaseModel):
    interview_probability: float = 0.0
    scan_simulation: dict[str, ScanDimension] = Field(default_factory=dict)
    red_flags: list[RedFlag] = Field(default_factory=list)
    skipped_sections: list[str] = Field(default_factory=list)
    weak_sections: list[str] = Field(default_factory=list)
    strong_sections: list[str] = Field(default_factory=list)
    detailed_reasoning: str = ""


# ── HM Review ────────────────────────────────────────────

class HMDimension(BaseModel):
    score: float = 5.0
    max: float = 10.0
    assessment: str = ""
    evidence: list[str] = Field(default_factory=list)
    suggestion: Optional[str] = None

class HMReviewData(BaseModel):
    verdict: str = "maybe"  # hire, maybe, reject
    confidence: float = 0.0
    technical_depth: HMDimension = Field(default_factory=HMDimension)
    project_complexity: HMDimension = Field(default_factory=HMDimension)
    relevance: HMDimension = Field(default_factory=HMDimension)
    business_impact: HMDimension = Field(default_factory=HMDimension)
    ownership_signals: HMDimension = Field(default_factory=HMDimension)
    detailed_reasoning: str = ""


# ── Word-Level Diff Tokens ────────────────────────────────

class WordDiffToken(BaseModel):
    """A single token in a word-level diff."""
    text: str
    type: str  # "unchanged", "added", "removed"


# ── Duplicate Checker ─────────────────────────────────────

class DuplicateIssue(BaseModel):
    issue_type: str  # keyword_stuffing, phrase_repetition, variant_duplication, section_redundancy
    severity: str  # critical, warning, info
    keyword: str
    occurrences: int = 0
    threshold: int = 0
    recommendation: str = ""

class DuplicateReport(BaseModel):
    issues: list[DuplicateIssue] = Field(default_factory=list)
    summary: dict = Field(default_factory=dict)


# ── Resume Diffs ──────────────────────────────────────────

class DiffEntry(BaseModel):
    id: str
    section_name: str
    display_order: int = 0
    original_text: str
    optimized_text: str
    reason_for_change: str
    change_type: str = "rewrite"
    keywords_added: list[str] = Field(default_factory=list)
    score_impact: float = 0.0
    status: str = "pending"
    factual_basis: str = ""
    word_diff_original: list[WordDiffToken] = Field(default_factory=list)
    word_diff_optimized: list[WordDiffToken] = Field(default_factory=list)

class DiffSummary(BaseModel):
    total_changes: int = 0
    by_type: dict[str, int] = Field(default_factory=dict)
    by_section: dict[str, int] = Field(default_factory=dict)
    estimated_total_score_boost: float = 0.0
    all_keywords_added: list[str] = Field(default_factory=list)

class DiffView(BaseModel):
    diffs: list[DiffEntry] = Field(default_factory=list)
    summary: DiffSummary = Field(default_factory=DiffSummary)


# ── Full Analysis Response ────────────────────────────────

class FullAnalysisResponse(BaseModel):
    """Complete 12-step analysis response."""
    success: bool = True
    message: str = ""
    analysis_id: Optional[str] = None

    # Step 1-2: Parsed data
    resume_data: Optional[ResumeData] = None
    jd_data: Optional[JobDescriptionData] = None

    # Step 3: ATS scores
    ats_scores: Optional[ATSScores] = None

    # Step 4-5: Keyword gaps + duplicate check
    keyword_gaps: Optional[KeywordGapReport] = None
    duplicate_report: Optional[DuplicateReport] = None

    # Step 6: Recruiter review
    recruiter_review: Optional[RecruiterReviewData] = None

    # Step 7: HM review
    hm_review: Optional[HMReviewData] = None

    # Step 8-9: Diffs
    diff_view: Optional[DiffView] = None

    # Metadata
    processing_time_seconds: float = 0.0


# ── Legacy Compat Schemas ─────────────────────────────────

class UploadResponse(BaseModel):
    """Response after uploading and parsing a resume."""
    success: bool
    message: str
    resume_data: Optional[ResumeData] = None


class JobDescription(BaseModel):
    """Legacy JD schema for backward compat."""
    title: Optional[str] = None
    company: Optional[str] = None
    description: str
    required_skills: list[str] = Field(default_factory=list)
    extracted_skills: list[str] = Field(default_factory=list)


class SkillGapResult(BaseModel):
    """Legacy skill gap schema."""
    matched_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    partial_matches: list[dict] = Field(default_factory=list)
    match_percentage: float = 0.0
    gap_severity: str = "unknown"


class MatchResult(BaseModel):
    """Legacy match result schema."""
    resume_id: Optional[str] = None
    semantic_score: float = 0.0
    keyword_score: float = 0.0
    ats_score: float = 0.0
    skill_gap: SkillGapResult = Field(default_factory=SkillGapResult)
    recommendations: list[str] = Field(default_factory=list)


class AnalyzeJobResponse(BaseModel):
    success: bool
    message: str
    job_data: Optional[JobDescription] = None


class MatchResponse(BaseModel):
    success: bool
    message: str
    match_result: Optional[MatchResult] = None


# ── Export ────────────────────────────────────────────────

class ExportRequest(BaseModel):
    analysis_id: str
    format: str = "docx"  # docx or pdf
    accepted_diff_ids: list[str] = Field(default_factory=list)

class ExportResponse(BaseModel):
    success: bool
    message: str
    file_path: Optional[str] = None
    filename: Optional[str] = None
    format: Optional[str] = None
    changes_applied: int = 0


# ── Change Management ────────────────────────────────────

class ChangeDecision(BaseModel):
    diff_id: str
    status: str  # accepted, rejected

class ApplyChangesRequest(BaseModel):
    analysis_id: str
    decisions: list[ChangeDecision] = Field(default_factory=list)

class ApplyChangesResponse(BaseModel):
    success: bool
    message: str
    accepted_count: int = 0
    rejected_count: int = 0
    estimated_score_boost: float = 0.0
    total_keywords_added: list[str] = Field(default_factory=list)
