"""
FastAPI Main Application — ATS Resume Optimizer & AI Job Hunter
================================================================
Production-grade SaaS platform for maximizing interview probability.

API Endpoints:
  POST /api/v1/analyze         — Full 12-step analysis pipeline
  GET  /api/v1/analysis/{id}   — Get analysis results
  POST /api/v1/apply-changes   — Accept/reject resume changes
  POST /api/v1/export          — Export optimized resume (PDF/DOCX)

  # Legacy (backward-compatible)
  POST /api/upload-resume      — Upload and parse resume
  POST /api/analyze-job        — Analyze job description
  POST /api/match              — Match resume against JD
  GET  /api/resumes            — List uploaded resumes
  GET  /api/resume/{id}        — Get resume details
  GET  /api/health             — Health check

Why FastAPI?
  - Async support for handling concurrent AI API calls
  - Automatic OpenAPI/Swagger docs at /docs
  - Pydantic v2 integration for strict validation
  - Best Python framework for ML/AI-backed APIs
"""

import os
import uuid
import logging
from pathlib import Path

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from backend.config import UPLOAD_DIR, ALLOWED_EXTENSIONS, MAX_UPLOAD_SIZE_MB
from backend.models.schemas import (
    UploadResponse, AnalyzeJobResponse, MatchResponse,
    ResumeData, ContactInfo, Education, Experience,
)
from backend.modules.resume_parser import parse_resume
from backend.modules.skill_extractor import extract_all, extract_skills
from backend.modules.job_matcher import full_match_analysis
from backend.database.db import save_resume, get_resume, get_all_resumes

# Import new routers
from backend.routers.analysis import router as analysis_router
from backend.routers.export import router as export_router

# ── Logging ───────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

# ── App Setup ─────────────────────────────────────────────
app = FastAPI(
    title="ATS Resume Optimizer & AI Job Hunter",
    description=(
        "Production-grade SaaS platform that maximizes interview probability "
        "while maintaining factual accuracy. Upload a resume + job description "
        "to get ATS scoring, keyword gaps, recruiter review, hiring manager "
        "assessment, and AI-optimized resume with transparent change tracking."
    ),
    version="2.0.0",
)

# CORS — allow frontend to call the API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, restrict to your frontend domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Mount Routers ─────────────────────────────────────────
app.include_router(analysis_router)
app.include_router(export_router)

# ── Serve Frontend ────────────────────────────────────────
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


# ══════════════════════════════════════════════════════════
# Root & Health
# ══════════════════════════════════════════════════════════

@app.get("/")
async def root():
    """Serve the frontend dashboard."""
    index_path = FRONTEND_DIR / "index.html"
    if index_path.exists():
        return FileResponse(str(index_path))
    return {
        "message": "ATS Resume Optimizer & AI Job Hunter",
        "version": "2.0.0",
        "docs": "/docs",
        "endpoints": {
            "full_analysis": "POST /api/v1/analyze",
            "get_analysis": "GET /api/v1/analysis/{id}",
            "apply_changes": "POST /api/v1/apply-changes",
            "export": "POST /api/v1/export",
        },
    }


@app.get("/api/health")
async def health_check():
    return {
        "status": "healthy",
        "version": "2.0.0",
        "engines": [
            "resume_parser", "jd_parser", "ats_engine",
            "keyword_gap", "recruiter_review", "hm_review",
            "resume_rewriter", "diff_engine", "export_engine",
        ],
    }


# ══════════════════════════════════════════════════════════
# Legacy Endpoints (backward compatible)
# ══════════════════════════════════════════════════════════

@app.post("/api/upload-resume", response_model=UploadResponse)
async def upload_resume(file: UploadFile = File(...)):
    """
    Legacy: Upload a resume file (PDF or DOCX), parse it, and extract structured data.
    Returns parsed contact info, skills, education, and experience.
    """
    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {ext}. Allowed: {', '.join(ALLOWED_EXTENSIONS)}"
        )

    content = await file.read()
    size_mb = len(content) / (1024 * 1024)
    if size_mb > MAX_UPLOAD_SIZE_MB:
        raise HTTPException(400, f"File too large: {size_mb:.1f}MB. Max: {MAX_UPLOAD_SIZE_MB}MB")

    resume_id = str(uuid.uuid4())[:8]
    file_path = UPLOAD_DIR / f"{resume_id}{ext}"

    with open(file_path, "wb") as f:
        f.write(content)

    try:
        parse_result = parse_resume(str(file_path))
        if not parse_result["success"]:
            raise HTTPException(422, parse_result["error"])

        raw_text = parse_result["text"]
        extracted = extract_all(raw_text)

        resume_data = ResumeData(
            id=resume_id,
            filename=file.filename,
            raw_text=raw_text[:500] + "..." if len(raw_text) > 500 else raw_text,
            contact=ContactInfo(**extracted["contact"]),
            skills=extracted["skills"],
            education=[Education(**edu) for edu in extracted["education"]],
            experience=[Experience(**exp) for exp in extracted["experience"]],
            skill_categories=extracted["skill_categories"],
        )

        save_resume(
            resume_id=resume_id,
            filename=file.filename,
            raw_text=raw_text,
            contact_info=extracted["contact"],
            skills=extracted["skills"],
            skill_categories=extracted["skill_categories"],
            education=extracted["education"],
            experience=extracted["experience"],
            projects=extracted.get("projects", []),
            certifications=extracted.get("certifications", []),
            achievements=extracted.get("achievements", []),
        )

        return UploadResponse(
            success=True,
            message=f"Resume parsed successfully. Found {len(extracted['skills'])} skills.",
            resume_data=resume_data,
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"Processing error: {str(e)}")


@app.post("/api/analyze-job", response_model=AnalyzeJobResponse)
async def analyze_job(
    description: str = Form(...),
    title: str = Form(default=""),
    company: str = Form(default=""),
):
    """Legacy: Analyze a job description and extract required skills."""
    if not description.strip():
        raise HTTPException(400, "Job description cannot be empty")

    jd_skills, _ = extract_skills(description)

    from backend.models.schemas import JobDescription
    job_data = JobDescription(
        title=title or None,
        company=company or None,
        description=description,
        extracted_skills=jd_skills,
    )

    return AnalyzeJobResponse(
        success=True,
        message=f"Job description analyzed. Found {len(jd_skills)} required skills.",
        job_data=job_data,
    )


@app.post("/api/match", response_model=MatchResponse)
async def match_resume_to_job(
    resume_id: str = Form(...),
    job_description: str = Form(...),
):
    """Legacy: Match a previously uploaded resume against a job description."""
    resume = get_resume(resume_id)
    if not resume:
        raise HTTPException(404, f"Resume not found: {resume_id}")

    jd_skills, _ = extract_skills(job_description)

    result = full_match_analysis(
        resume_text=resume["raw_text"],
        jd_text=job_description,
        resume_skills=resume["skills"],
        jd_skills=jd_skills,
    )

    from backend.models.schemas import MatchResult, SkillGapResult

    return MatchResponse(
        success=True,
        message="Match analysis complete",
        match_result=MatchResult(
            resume_id=resume_id,
            semantic_score=result["semantic_score"],
            keyword_score=result["keyword_score"],
            ats_score=result["ats_score"],
            skill_gap=SkillGapResult(**result["skill_gap"]),
            recommendations=result["recommendations"],
        ),
    )


@app.get("/api/resumes")
async def list_resumes():
    """Legacy: Get all uploaded resumes."""
    resumes = get_all_resumes()
    return {"resumes": resumes}


@app.get("/api/resume/{resume_id}")
async def get_resume_details(resume_id: str):
    """Legacy: Get detailed parsed data for a specific resume."""
    resume = get_resume(resume_id)
    if not resume:
        raise HTTPException(404, f"Resume not found: {resume_id}")
    resume.pop("embedding", None)
    return resume
