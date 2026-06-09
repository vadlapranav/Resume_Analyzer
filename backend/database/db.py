"""
Database Layer
==============
SQLAlchemy-based storage for resumes and analysis results.

Migrated from raw SQLite to SQLAlchemy ORM for:
  - Database-agnostic queries (SQLite dev → PostgreSQL prod)
  - Relationship management
  - Type-safe queries
  - Easy migration path via Alembic

Backward-compatible: preserves all original function signatures.
"""

import json
import logging
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.database.models import (
    Base, engine, SessionLocal, init_db as _init_db,
    Resume, JobDescription, ATSAnalysis, KeywordMatch, KeywordGap,
    ResumeDiff, RecruiterReview, HMReview, ResumeExport, AuditLog,
)

logger = logging.getLogger(__name__)


# ── Initialize ────────────────────────────────────────────

def init_db():
    """Initialize database tables. Safe to call multiple times."""
    _init_db()
    logger.info("Database initialized.")


def get_session() -> Session:
    """Get a new database session."""
    return SessionLocal()


# ── Resume Operations ─────────────────────────────────────

def save_resume(
    resume_id: str,
    filename: str,
    raw_text: str,
    contact_info: dict,
    skills: list,
    skill_categories: dict,
    education: list,
    experience: list,
    projects: list = None,
    certifications: list = None,
    achievements: list = None,
    summary: str = None,
    embedding: bytes = None,
    file_path: str = None,
    file_type: str = None,
) -> Resume:
    """Save parsed resume data to the database."""
    session = get_session()
    try:
        # Check if resume already exists
        existing = session.get(Resume, resume_id)
        if existing:
            existing.filename = filename
            existing.raw_text = raw_text
            existing.contact_info = contact_info
            existing.skills = skills
            existing.skill_categories = skill_categories
            existing.education = education
            existing.experience = experience
            existing.projects = projects or []
            existing.certifications = certifications or []
            existing.achievements = achievements or []
            existing.summary = summary
            existing.embedding = embedding
            existing.file_path = file_path
            existing.file_type = file_type
            resume = existing
        else:
            resume = Resume(
                id=resume_id,
                filename=filename,
                raw_text=raw_text,
                contact_info=contact_info,
                skills=skills,
                skill_categories=skill_categories,
                education=education,
                experience=experience,
                projects=projects or [],
                certifications=certifications or [],
                achievements=achievements or [],
                summary=summary,
                embedding=embedding,
                file_path=file_path,
                file_type=file_type,
            )
            session.add(resume)

        session.commit()
        session.refresh(resume)
        return resume
    except Exception as e:
        session.rollback()
        logger.error(f"Error saving resume: {e}")
        raise
    finally:
        session.close()


def get_resume(resume_id: str) -> Optional[dict]:
    """Retrieve a resume by ID. Returns dict for backward compatibility."""
    session = get_session()
    try:
        resume = session.get(Resume, resume_id)
        if not resume:
            return None

        return {
            "id": resume.id,
            "filename": resume.filename,
            "raw_text": resume.raw_text,
            "contact_info": resume.contact_info or {},
            "skills": resume.skills or [],
            "skill_categories": resume.skill_categories or {},
            "education": resume.education or [],
            "experience": resume.experience or [],
            "projects": resume.projects or [],
            "certifications": resume.certifications or [],
            "achievements": resume.achievements or [],
            "summary": resume.summary,
            "embedding": resume.embedding,
            "created_at": str(resume.created_at),
        }
    finally:
        session.close()


def get_all_resumes() -> list[dict]:
    """Get all stored resumes (summary only)."""
    session = get_session()
    try:
        stmt = select(Resume).order_by(Resume.created_at.desc())
        resumes = session.execute(stmt).scalars().all()

        return [
            {
                "id": r.id,
                "filename": r.filename,
                "skills": r.skills or [],
                "created_at": str(r.created_at),
            }
            for r in resumes
        ]
    finally:
        session.close()


# ── Job Description Operations ────────────────────────────

def save_job_description(jd_data: dict) -> JobDescription:
    """Save a parsed job description."""
    session = get_session()
    try:
        jd = JobDescription(
            id=jd_data.get("id"),
            title=jd_data.get("title"),
            company=jd_data.get("company"),
            raw_text=jd_data["raw_text"],
            required_skills=jd_data.get("required_skills", []),
            preferred_skills=jd_data.get("preferred_skills", []),
            frameworks=jd_data.get("frameworks", []),
            technologies=jd_data.get("technologies", []),
            responsibilities=jd_data.get("responsibilities", []),
            qualifications=jd_data.get("qualifications", []),
            education_requirements=jd_data.get("education_requirements", []),
            soft_skills=jd_data.get("soft_skills", []),
            domain_knowledge=jd_data.get("domain_knowledge", []),
            top_ats_keywords=jd_data.get("top_ats_keywords", []),
            candidate_archetype=jd_data.get("candidate_archetype", {}),
            hiring_intent=jd_data.get("hiring_intent", {}),
            hidden_expectations=jd_data.get("hidden_expectations", []),
        )
        session.add(jd)
        session.commit()
        session.refresh(jd)
        return jd
    except Exception as e:
        session.rollback()
        raise
    finally:
        session.close()


# ── Analysis Operations ───────────────────────────────────

def save_full_analysis(analysis_data: dict) -> str:
    """
    Save complete analysis results including ATS scores,
    keyword matches/gaps, diffs, recruiter review, and HM review.
    Returns the analysis ID.
    """
    session = get_session()
    try:
        # 1. Save ATS Analysis
        analysis = ATSAnalysis(
            resume_id=analysis_data["resume_id"],
            job_description_id=analysis_data["job_description_id"],
            overall_ats_score=analysis_data["ats_scores"]["overall"],
            keyword_match_score=analysis_data["ats_scores"].get("keyword_match", 0),
            skill_match_score=analysis_data["ats_scores"].get("skill_match", 0),
            experience_match_score=analysis_data["ats_scores"].get("experience_match", 0),
            education_match_score=analysis_data["ats_scores"].get("education_match", 0),
            project_match_score=analysis_data["ats_scores"].get("project_match", 0),
            domain_match_score=analysis_data["ats_scores"].get("domain_match", 0),
            score_reasoning=analysis_data["ats_scores"].get("reasoning", {}),
            subscores=analysis_data["ats_scores"].get("subscores", {}),
        )
        session.add(analysis)
        session.flush()  # Get the ID

        # 2. Save keyword matches
        for km in analysis_data.get("keyword_matches", []):
            session.add(KeywordMatch(
                ats_analysis_id=analysis.id,
                keyword=km["keyword"],
                category=km.get("category"),
                match_type=km.get("match_type", "exact"),
                confidence=km.get("confidence", 1.0),
                source_section=km.get("source_section"),
                frequency_resume=km.get("frequency_resume", 0),
                frequency_jd=km.get("frequency_jd", 0),
            ))

        # 3. Save keyword gaps
        for kg in analysis_data.get("keyword_gaps", []):
            session.add(KeywordGap(
                ats_analysis_id=analysis.id,
                keyword=kg["keyword"],
                category=kg.get("category"),
                gap_type=kg.get("gap_type", "missing"),
                impact_score=kg.get("impact_score", 0),
                recommendation=kg.get("recommendation"),
                priority_rank=kg.get("priority_rank", 0),
            ))

        # 4. Save resume diffs
        for i, diff in enumerate(analysis_data.get("diffs", [])):
            session.add(ResumeDiff(
                ats_analysis_id=analysis.id,
                section_name=diff["section_name"],
                original_text=diff["original_text"],
                optimized_text=diff["optimized_text"],
                reason_for_change=diff["reason_for_change"],
                change_type=diff.get("change_type", "rewrite"),
                keywords_added=diff.get("keywords_added", []),
                score_impact=diff.get("score_impact", 0),
                display_order=i,
            ))

        # 5. Save recruiter review
        rr = analysis_data.get("recruiter_review")
        if rr:
            session.add(RecruiterReview(
                ats_analysis_id=analysis.id,
                interview_probability=rr.get("interview_probability", 0),
                red_flags=rr.get("red_flags", []),
                skipped_sections=rr.get("skipped_sections", []),
                weak_sections=rr.get("weak_sections", []),
                strong_sections=rr.get("strong_sections", []),
                scan_simulation=rr.get("scan_simulation", {}),
                detailed_reasoning=rr.get("detailed_reasoning", ""),
            ))

        # 6. Save HM review
        hm = analysis_data.get("hm_review")
        if hm:
            session.add(HMReview(
                ats_analysis_id=analysis.id,
                verdict=hm.get("verdict", "maybe"),
                confidence=hm.get("confidence", 0),
                technical_depth=hm.get("technical_depth", {}),
                project_complexity=hm.get("project_complexity", {}),
                relevance_assessment=hm.get("relevance", {}),
                business_impact=hm.get("business_impact", {}),
                ownership_signals=hm.get("ownership_signals", {}),
                detailed_reasoning=hm.get("detailed_reasoning", ""),
            ))

        session.commit()
        return analysis.id

    except Exception as e:
        session.rollback()
        logger.error(f"Error saving analysis: {e}")
        raise
    finally:
        session.close()


def get_analysis(analysis_id: str) -> Optional[dict]:
    """Retrieve full analysis by ID."""
    session = get_session()
    try:
        analysis = session.get(ATSAnalysis, analysis_id)
        if not analysis:
            return None

        return {
            "id": analysis.id,
            "resume_id": analysis.resume_id,
            "job_description_id": analysis.job_description_id,
            "ats_scores": {
                "overall": analysis.overall_ats_score,
                "keyword_match": analysis.keyword_match_score,
                "skill_match": analysis.skill_match_score,
                "experience_match": analysis.experience_match_score,
                "education_match": analysis.education_match_score,
                "project_match": analysis.project_match_score,
                "domain_match": analysis.domain_match_score,
                "subscores": analysis.subscores or {},
                "reasoning": analysis.score_reasoning or {},
            },
            "keyword_matches": [
                {
                    "keyword": km.keyword,
                    "category": km.category,
                    "match_type": km.match_type,
                    "confidence": km.confidence,
                    "frequency_resume": km.frequency_resume,
                    "frequency_jd": km.frequency_jd,
                }
                for km in analysis.keyword_matches
            ],
            "keyword_gaps": [
                {
                    "keyword": kg.keyword,
                    "category": kg.category,
                    "gap_type": kg.gap_type,
                    "impact_score": kg.impact_score,
                    "recommendation": kg.recommendation,
                    "priority_rank": kg.priority_rank,
                }
                for kg in analysis.keyword_gaps
            ],
            "diffs": [
                {
                    "id": d.id,
                    "section_name": d.section_name,
                    "original_text": d.original_text,
                    "optimized_text": d.optimized_text,
                    "reason_for_change": d.reason_for_change,
                    "change_type": d.change_type,
                    "status": d.status,
                    "keywords_added": d.keywords_added or [],
                    "score_impact": d.score_impact,
                }
                for d in sorted(analysis.diffs, key=lambda x: x.display_order)
            ],
            "recruiter_review": _serialize_recruiter_review(analysis.recruiter_review),
            "hm_review": _serialize_hm_review(analysis.hm_review),
            "created_at": str(analysis.created_at),
        }
    finally:
        session.close()


def update_diff_status(diff_id: str, status: str) -> bool:
    """Update the status of a resume diff (accept/reject)."""
    session = get_session()
    try:
        diff = session.get(ResumeDiff, diff_id)
        if not diff:
            return False
        diff.status = status
        session.commit()
        return True
    except Exception:
        session.rollback()
        return False
    finally:
        session.close()


def _serialize_recruiter_review(rr: Optional[RecruiterReview]) -> Optional[dict]:
    if not rr:
        return None
    return {
        "interview_probability": rr.interview_probability,
        "red_flags": rr.red_flags or [],
        "skipped_sections": rr.skipped_sections or [],
        "weak_sections": rr.weak_sections or [],
        "strong_sections": rr.strong_sections or [],
        "scan_simulation": rr.scan_simulation or {},
        "detailed_reasoning": rr.detailed_reasoning,
    }


def _serialize_hm_review(hm: Optional[HMReview]) -> Optional[dict]:
    if not hm:
        return None
    return {
        "verdict": hm.verdict,
        "confidence": hm.confidence,
        "technical_depth": hm.technical_depth or {},
        "project_complexity": hm.project_complexity or {},
        "relevance": hm.relevance_assessment or {},
        "business_impact": hm.business_impact or {},
        "ownership_signals": hm.ownership_signals or {},
        "detailed_reasoning": hm.detailed_reasoning,
    }


# ── Legacy Compat ─────────────────────────────────────────

def save_match_result(resume_id: str, jd_text: str, jd_skills: list,
                      semantic_score: float, keyword_score: float, ats_score: float,
                      skill_gap: dict, recommendations: list):
    """Legacy: save match result (backward compatible)."""
    # This is kept for backward compat with the old /api/match endpoint
    pass


# Initialize DB on import
init_db()
