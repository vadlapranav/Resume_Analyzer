"""
Database ORM Models
====================
SQLAlchemy 2.0 models for all platform entities.

Uses declarative mapping with type annotations.
Supports both SQLite (development) and PostgreSQL (production)
via the DATABASE_URL config.
"""

import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import (
    Column, String, Text, Float, Integer, Boolean,
    DateTime, ForeignKey, Index, JSON, LargeBinary,
    create_engine, event,
)
from sqlalchemy.orm import (
    DeclarativeBase, Mapped, mapped_column, relationship,
    Session, sessionmaker,
)

from backend.config import DATABASE_URL


# ── Base ──────────────────────────────────────────────────

class Base(DeclarativeBase):
    pass


def _generate_uuid() -> str:
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


# ── Users ─────────────────────────────────────────────────

class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_generate_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    password_hash: Mapped[Optional[str]] = mapped_column(String(255))
    full_name: Mapped[Optional[str]] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(50), default="user")  # user, coach, admin
    profile_metadata: Mapped[Optional[dict]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow, onupdate=_utcnow)

    # Relationships
    resumes = relationship("Resume", back_populates="user", cascade="all, delete-orphan")
    job_descriptions = relationship("JobDescription", back_populates="user", cascade="all, delete-orphan")
    preferences = relationship("UserPreference", back_populates="user", uselist=False, cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="user", cascade="all, delete-orphan")


# ── Resumes ───────────────────────────────────────────────

class Resume(Base):
    __tablename__ = "resumes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_generate_uuid)
    user_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_path: Mapped[Optional[str]] = mapped_column(String(500))
    file_type: Mapped[Optional[str]] = mapped_column(String(10))
    raw_text: Mapped[Optional[str]] = mapped_column(Text)
    parsed_data: Mapped[Optional[dict]] = mapped_column(JSON, default=dict)
    contact_info: Mapped[Optional[dict]] = mapped_column(JSON, default=dict)
    skills: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    skill_categories: Mapped[Optional[dict]] = mapped_column(JSON, default=dict)
    education: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    experience: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    projects: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    certifications: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    achievements: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    summary: Mapped[Optional[str]] = mapped_column(Text)
    embedding: Mapped[Optional[bytes]] = mapped_column(LargeBinary)
    version_count: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow, onupdate=_utcnow)

    # Relationships
    user = relationship("User", back_populates="resumes")
    versions = relationship("ResumeVersion", back_populates="resume", cascade="all, delete-orphan")
    analyses = relationship("ATSAnalysis", back_populates="resume", cascade="all, delete-orphan")
    exports = relationship("ResumeExport", back_populates="resume", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_resumes_user_id", "user_id"),
        Index("idx_resumes_created_at", "created_at"),
    )


# ── Resume Versions ───────────────────────────────────────

class ResumeVersion(Base):
    __tablename__ = "resume_versions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_generate_uuid)
    resume_id: Mapped[str] = mapped_column(String(36), ForeignKey("resumes.id"), nullable=False)
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    changes_applied: Mapped[Optional[dict]] = mapped_column(JSON, default=dict)
    parsed_data: Mapped[Optional[dict]] = mapped_column(JSON, default=dict)
    source: Mapped[Optional[str]] = mapped_column(String(50))  # manual, ai_optimized
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)

    # Relationships
    resume = relationship("Resume", back_populates="versions")


# ── Job Descriptions ──────────────────────────────────────

class JobDescription(Base):
    __tablename__ = "job_descriptions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_generate_uuid)
    user_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    title: Mapped[Optional[str]] = mapped_column(String(255))
    company: Mapped[Optional[str]] = mapped_column(String(255))
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    required_skills: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    preferred_skills: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    frameworks: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    technologies: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    responsibilities: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    qualifications: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    education_requirements: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    soft_skills: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    domain_knowledge: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    top_ats_keywords: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    candidate_archetype: Mapped[Optional[dict]] = mapped_column(JSON, default=dict)
    hiring_intent: Mapped[Optional[dict]] = mapped_column(JSON, default=dict)
    hidden_expectations: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)

    # Relationships
    user = relationship("User", back_populates="job_descriptions")
    analyses = relationship("ATSAnalysis", back_populates="job_description", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_jd_user_id", "user_id"),
    )


# ── ATS Analyses ──────────────────────────────────────────

class ATSAnalysis(Base):
    __tablename__ = "ats_analyses"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_generate_uuid)
    resume_id: Mapped[str] = mapped_column(String(36), ForeignKey("resumes.id"), nullable=False)
    job_description_id: Mapped[str] = mapped_column(String(36), ForeignKey("job_descriptions.id"), nullable=False)
    user_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)

    # 6-dimensional ATS scores
    overall_ats_score: Mapped[float] = mapped_column(Float, default=0.0)
    keyword_match_score: Mapped[float] = mapped_column(Float, default=0.0)
    skill_match_score: Mapped[float] = mapped_column(Float, default=0.0)
    experience_match_score: Mapped[float] = mapped_column(Float, default=0.0)
    education_match_score: Mapped[float] = mapped_column(Float, default=0.0)
    project_match_score: Mapped[float] = mapped_column(Float, default=0.0)
    domain_match_score: Mapped[float] = mapped_column(Float, default=0.0)

    score_reasoning: Mapped[Optional[dict]] = mapped_column(JSON, default=dict)
    subscores: Mapped[Optional[dict]] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(String(20), default="completed")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)

    # Relationships
    resume = relationship("Resume", back_populates="analyses")
    job_description = relationship("JobDescription", back_populates="analyses")
    keyword_matches = relationship("KeywordMatch", back_populates="analysis", cascade="all, delete-orphan")
    keyword_gaps = relationship("KeywordGap", back_populates="analysis", cascade="all, delete-orphan")
    diffs = relationship("ResumeDiff", back_populates="analysis", cascade="all, delete-orphan")
    recruiter_review = relationship("RecruiterReview", back_populates="analysis", uselist=False, cascade="all, delete-orphan")
    hm_review = relationship("HMReview", back_populates="analysis", uselist=False, cascade="all, delete-orphan")
    exports = relationship("ResumeExport", back_populates="analysis", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_ats_resume_id", "resume_id"),
        Index("idx_ats_jd_id", "job_description_id"),
        Index("idx_ats_user_id", "user_id"),
    )


# ── Keyword Matches ───────────────────────────────────────

class KeywordMatch(Base):
    __tablename__ = "keyword_matches"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_generate_uuid)
    ats_analysis_id: Mapped[str] = mapped_column(String(36), ForeignKey("ats_analyses.id"), nullable=False)
    keyword: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[Optional[str]] = mapped_column(String(100))
    match_type: Mapped[str] = mapped_column(String(20), default="exact")  # exact, partial, semantic
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    source_section: Mapped[Optional[str]] = mapped_column(String(50))
    frequency_resume: Mapped[int] = mapped_column(Integer, default=0)
    frequency_jd: Mapped[int] = mapped_column(Integer, default=0)

    analysis = relationship("ATSAnalysis", back_populates="keyword_matches")

    __table_args__ = (
        Index("idx_km_analysis_id", "ats_analysis_id"),
    )


# ── Keyword Gaps ──────────────────────────────────────────

class KeywordGap(Base):
    __tablename__ = "keyword_gaps"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_generate_uuid)
    ats_analysis_id: Mapped[str] = mapped_column(String(36), ForeignKey("ats_analyses.id"), nullable=False)
    keyword: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[Optional[str]] = mapped_column(String(100))
    gap_type: Mapped[str] = mapped_column(String(20))  # missing, weak, overused
    impact_score: Mapped[float] = mapped_column(Float, default=0.0)
    recommendation: Mapped[Optional[str]] = mapped_column(Text)
    priority_rank: Mapped[int] = mapped_column(Integer, default=0)

    analysis = relationship("ATSAnalysis", back_populates="keyword_gaps")

    __table_args__ = (
        Index("idx_kg_analysis_id", "ats_analysis_id"),
        Index("idx_kg_impact", "impact_score"),
    )


# ── Resume Diffs ──────────────────────────────────────────

class ResumeDiff(Base):
    __tablename__ = "resume_diffs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_generate_uuid)
    ats_analysis_id: Mapped[str] = mapped_column(String(36), ForeignKey("ats_analyses.id"), nullable=False)
    section_name: Mapped[str] = mapped_column(String(100), nullable=False)
    original_text: Mapped[str] = mapped_column(Text, nullable=False)
    optimized_text: Mapped[str] = mapped_column(Text, nullable=False)
    reason_for_change: Mapped[str] = mapped_column(Text, nullable=False)
    change_type: Mapped[str] = mapped_column(String(20), default="rewrite")  # rewrite, addition, removal
    status: Mapped[str] = mapped_column(String(20), default="pending")  # pending, accepted, rejected
    keywords_added: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    score_impact: Mapped[float] = mapped_column(Float, default=0.0)
    display_order: Mapped[int] = mapped_column(Integer, default=0)

    analysis = relationship("ATSAnalysis", back_populates="diffs")

    __table_args__ = (
        Index("idx_diffs_analysis_id", "ats_analysis_id"),
        Index("idx_diffs_status", "status"),
    )


# ── Recruiter Reviews ─────────────────────────────────────

class RecruiterReview(Base):
    __tablename__ = "recruiter_reviews"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_generate_uuid)
    ats_analysis_id: Mapped[str] = mapped_column(String(36), ForeignKey("ats_analyses.id"), nullable=False, unique=True)
    interview_probability: Mapped[float] = mapped_column(Float, default=0.0)
    red_flags: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    skipped_sections: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    weak_sections: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    strong_sections: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    scan_simulation: Mapped[Optional[dict]] = mapped_column(JSON, default=dict)
    detailed_reasoning: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)

    analysis = relationship("ATSAnalysis", back_populates="recruiter_review")


# ── Hiring Manager Reviews ────────────────────────────────

class HMReview(Base):
    __tablename__ = "hm_reviews"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_generate_uuid)
    ats_analysis_id: Mapped[str] = mapped_column(String(36), ForeignKey("ats_analyses.id"), nullable=False, unique=True)
    verdict: Mapped[str] = mapped_column(String(10), default="maybe")  # hire, maybe, reject
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    technical_depth: Mapped[Optional[dict]] = mapped_column(JSON, default=dict)
    project_complexity: Mapped[Optional[dict]] = mapped_column(JSON, default=dict)
    relevance_assessment: Mapped[Optional[dict]] = mapped_column(JSON, default=dict)
    business_impact: Mapped[Optional[dict]] = mapped_column(JSON, default=dict)
    ownership_signals: Mapped[Optional[dict]] = mapped_column(JSON, default=dict)
    detailed_reasoning: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)

    analysis = relationship("ATSAnalysis", back_populates="hm_review")


# ── Resume Exports ────────────────────────────────────────

class ResumeExport(Base):
    __tablename__ = "resume_exports"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_generate_uuid)
    resume_id: Mapped[str] = mapped_column(String(36), ForeignKey("resumes.id"), nullable=False)
    ats_analysis_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("ats_analyses.id"))
    export_format: Mapped[str] = mapped_column(String(10), nullable=False)  # pdf, docx
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    applied_changes: Mapped[Optional[dict]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)

    resume = relationship("Resume", back_populates="exports")
    analysis = relationship("ATSAnalysis", back_populates="exports")


# ── Audit Logs ────────────────────────────────────────────

class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_generate_uuid)
    user_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    entity_type: Mapped[Optional[str]] = mapped_column(String(50))
    entity_id: Mapped[Optional[str]] = mapped_column(String(36))
    metadata_json: Mapped[Optional[dict]] = mapped_column(JSON, default=dict)
    ip_address: Mapped[Optional[str]] = mapped_column(String(45))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)

    user = relationship("User", back_populates="audit_logs")

    __table_args__ = (
        Index("idx_audit_user_id", "user_id"),
        Index("idx_audit_created_at", "created_at"),
    )


# ── User Preferences ─────────────────────────────────────

class UserPreference(Base):
    __tablename__ = "user_preferences"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_generate_uuid)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False, unique=True)
    preferred_ai_provider: Mapped[Optional[str]] = mapped_column(String(20))
    preferred_export_format: Mapped[Optional[str]] = mapped_column(String(10), default="pdf")
    notification_settings: Mapped[Optional[dict]] = mapped_column(JSON, default=dict)
    ui_preferences: Mapped[Optional[dict]] = mapped_column(JSON, default=dict)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow, onupdate=_utcnow)

    user = relationship("User", back_populates="preferences")


# ── Engine Setup ──────────────────────────────────────────

engine = create_engine(
    DATABASE_URL,
    echo=False,
    connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {},
)

# Enable WAL mode for SQLite (better concurrent read performance)
if "sqlite" in DATABASE_URL:
    @event.listens_for(engine, "connect")
    def set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


def init_db():
    """Create all tables. Safe to call multiple times."""
    Base.metadata.create_all(bind=engine)


def get_db() -> Session:
    """FastAPI dependency: yields a database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
