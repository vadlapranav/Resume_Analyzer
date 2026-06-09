"""
Analysis Router
=================
The core endpoint: full 12-step analysis pipeline.

POST /api/v1/analyze
  - Accepts: resume file (PDF/DOCX) + JD text
  - Returns: complete FullAnalysisResponse with all 12 steps

The pipeline runs sequentially:
  Step 1: Parse resume → ResumeJSON
  Step 2: Parse JD → JDJSON
  Step 3: ATS scoring → ATSReport
  Step 4-5: Keyword gap analysis → KeywordGapReport
  Step 6: Recruiter review → RecruiterReviewReport
  Step 7: HM review → HMReviewReport
  Step 8: Resume rewriting → RewriteResult
  Step 9: Diff generation → DiffView
  Steps 10-12 handled by other endpoints (apply-changes, export)
"""

import uuid
import time
import logging
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, Form, HTTPException

from backend.config import UPLOAD_DIR, ALLOWED_EXTENSIONS, MAX_UPLOAD_SIZE_MB
from backend.models.schemas import FullAnalysisResponse
from backend.modules.resume_parser import parse_resume
from backend.modules.skill_extractor import extract_all
from backend.modules.jd_parser import parse_jd_with_ai, parse_jd_with_regex
from backend.modules.ats_engine import compute_ats_report
from backend.modules.keyword_gap import analyze_keyword_gaps
from backend.modules.recruiter_review import simulate_recruiter_review
from backend.modules.hm_review import simulate_hm_review
from backend.modules.resume_rewriter import deep_rewrite_resume
from backend.modules.diff_engine import generate_diffs, apply_changes
from backend.modules.ats_engine import simulate_ats_score
from backend.modules.duplicate_checker import check_duplicates
from backend.database.db import (
    save_resume, save_job_description, save_full_analysis,
    get_analysis, update_diff_status,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1", tags=["Analysis"])

# Target ATS score for iterative optimization
TARGET_ATS_SCORE = 85
MAX_OPTIMIZATION_ITERATIONS = 3


@router.post("/analyze", response_model=FullAnalysisResponse)
async def full_analysis(
    file: UploadFile = File(...),
    jd_text: str = Form(...),
    use_ai: bool = Form(default=True),
):
    """
    Full analysis pipeline with iterative deep optimization.

    Accepts a resume file and job description text.
    Runs ATS scoring, then iteratively optimizes the resume
    until the projected ATS score exceeds 85 (up to 3 iterations).
    """
    start_time = time.time()

    # ── Validate input ────────────────────────────────────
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

    if not jd_text.strip():
        raise HTTPException(400, "Job description cannot be empty")

    # ── Save file ─────────────────────────────────────────
    resume_id = str(uuid.uuid4())[:8]
    file_path = UPLOAD_DIR / f"{resume_id}{ext}"
    with open(file_path, "wb") as f:
        f.write(content)

    try:
        # ══════════════════════════════════════════════════
        # STEP 1: Parse Resume
        # ══════════════════════════════════════════════════
        logger.info(f"Step 1: Parsing resume {file.filename}")
        parse_result = parse_resume(str(file_path))

        if not parse_result["success"]:
            raise HTTPException(422, f"Resume parse failed: {parse_result['error']}")

        raw_text = parse_result["text"]
        extracted = extract_all(raw_text)

        # Save resume to DB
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
            summary=extracted.get("summary"),
            file_path=str(file_path),
            file_type=ext,
        )

        resume_data = {
            "id": resume_id,
            "filename": file.filename,
            "contact": extracted["contact"],
            "skills": extracted["skills"],
            "skill_categories": extracted["skill_categories"],
            "education": extracted["education"],
            "experience": extracted["experience"],
            "projects": extracted.get("projects", []),
            "certifications": extracted.get("certifications", []),
            "achievements": extracted.get("achievements", []),
            "summary": extracted.get("summary"),
        }

        # ══════════════════════════════════════════════════
        # STEP 2: Parse Job Description
        # ══════════════════════════════════════════════════
        logger.info("Step 2: Parsing job description")
        if use_ai:
            try:
                jd_data = parse_jd_with_ai(jd_text)
            except Exception as e:
                logger.warning(f"AI JD parsing failed, using regex: {e}")
                jd_data = parse_jd_with_regex(jd_text)
        else:
            jd_data = parse_jd_with_regex(jd_text)

        # Save JD to DB
        jd_data["id"] = str(uuid.uuid4())[:8]
        jd_record = save_job_description(jd_data)
        jd_data["id"] = jd_record.id

        # ══════════════════════════════════════════════════
        # STEP 3: ATS Analysis (Initial)
        # ══════════════════════════════════════════════════
        logger.info("Step 3: Computing initial ATS scores")
        ats_report = compute_ats_report(
            resume_data=resume_data,
            jd_data=jd_data,
            resume_text=raw_text,
            jd_text=jd_text,
        )
        initial_score = ats_report["overall"]
        logger.info(f"  Initial ATS score: {initial_score}/100")

        # ══════════════════════════════════════════════════
        # STEP 4-5: Keyword Gap Analysis + Duplicate Check
        # ══════════════════════════════════════════════════
        logger.info("Step 4-5: Analyzing keyword gaps + duplicate check")
        keyword_gaps = analyze_keyword_gaps(
            resume_text=raw_text,
            resume_skills=extracted["skills"],
            jd_data=jd_data,
        )

        # Duplicate / ATS anti-pattern check
        duplicate_report = None
        try:
            duplicate_report = check_duplicates(
                resume_text=raw_text,
                resume_skills=extracted["skills"],
                resume_data=resume_data,
            )
        except Exception as e:
            logger.warning(f"Duplicate check failed: {e}")

        # ══════════════════════════════════════════════════
        # STEP 6: Recruiter Review
        # ══════════════════════════════════════════════════
        logger.info("Step 6: Simulating recruiter review")
        recruiter_result = None
        if use_ai:
            try:
                recruiter_result = simulate_recruiter_review(raw_text, resume_data, jd_data)
            except Exception as e:
                logger.warning(f"Recruiter review failed: {e}")

        # ══════════════════════════════════════════════════
        # STEP 7: Hiring Manager Review
        # ══════════════════════════════════════════════════
        logger.info("Step 7: Simulating hiring manager review")
        hm_result = None
        if use_ai:
            try:
                hm_result = simulate_hm_review(raw_text, resume_data, jd_data)
            except Exception as e:
                logger.warning(f"HM review failed: {e}")

        # ══════════════════════════════════════════════════
        # STEP 8: ITERATIVE DEEP OPTIMIZATION
        # ══════════════════════════════════════════════════
        logger.info("Step 8: Starting iterative deep optimization")
        rewrite_result = None
        projected_score = initial_score
        projected_report = ats_report
        optimization_iterations = 0

        if use_ai:
            current_score = initial_score
            current_gaps = keyword_gaps
            current_subscores = ats_report.get("subscores", {})
            best_rewrite = None
            best_score = initial_score

            for iteration in range(1, MAX_OPTIMIZATION_ITERATIONS + 1):
                logger.info(f"  ── Optimization Iteration {iteration}/{MAX_OPTIMIZATION_ITERATIONS} ──")
                logger.info(f"  Current score: {current_score}/100, Target: {TARGET_ATS_SCORE}/100")

                # Build remaining gaps list for iteration feedback
                remaining_gaps = []
                for dim, data in current_subscores.items():
                    score = data.get("score", 0) if isinstance(data, dict) else data
                    if score < 75:
                        details = data.get("details", {}) if isinstance(data, dict) else {}
                        missing = details.get("missing_keywords", [])
                        remaining_gaps.append(
                            f"{dim}: {score}/100" +
                            (f" (missing: {', '.join(missing[:5])})" if missing else "")
                        )

                try:
                    # Deep section-by-section rewriting
                    iter_result = deep_rewrite_resume(
                        resume_text=raw_text,
                        resume_data=resume_data,
                        jd_data=jd_data,
                        keyword_gaps=current_gaps,
                        ats_subscores=current_subscores,
                        iteration=iteration,
                        previous_score=current_score,
                        previous_gaps=remaining_gaps,
                    )

                    if not iter_result or not iter_result.get("sections"):
                        logger.warning(f"  Iteration {iteration} produced no sections, stopping")
                        break

                    # Simulate ATS score on optimized text
                    optimized_text = iter_result.get("optimized_text", raw_text)
                    simulated_report = simulate_ats_score(
                        optimized_text=optimized_text,
                        original_resume_data=resume_data,
                        jd_data=jd_data,
                        jd_text=jd_text,
                    )
                    simulated_score = simulated_report["overall"]

                    logger.info(f"  Projected score after iteration {iteration}: {simulated_score}/100")

                    # Keep the best result (always keep the first one so we have something to show)
                    if best_rewrite is None or simulated_score > best_score:
                        best_score = simulated_score
                        best_rewrite = iter_result
                        projected_report = simulated_report

                    optimization_iterations = iteration

                    # Check if we've hit the target
                    if simulated_score >= TARGET_ATS_SCORE:
                        logger.info(f"  ✅ Target score reached: {simulated_score}/100 >= {TARGET_ATS_SCORE}/100")
                        break

                    # Prepare for next iteration
                    current_score = simulated_score
                    current_subscores = simulated_report.get("subscores", {})

                    # Re-run keyword gap analysis on optimized text
                    from backend.modules.skill_extractor import extract_skills
                    opt_skills, _ = extract_skills(optimized_text)
                    current_gaps = analyze_keyword_gaps(
                        resume_text=optimized_text,
                        resume_skills=list(set(extracted["skills"] + opt_skills)),
                        jd_data=jd_data,
                    )

                    logger.info(f"  Remaining missing keywords: {current_gaps.get('summary', {}).get('missing_count', '?')}")

                except Exception as e:
                    logger.warning(f"  Iteration {iteration} failed: {e}", exc_info=True)
                    break

            rewrite_result = best_rewrite
            projected_score = best_score

            if projected_score < TARGET_ATS_SCORE:
                logger.info(
                    f"  ⚠️ Could not reach target {TARGET_ATS_SCORE}. "
                    f"Best projected score: {projected_score}/100 after {optimization_iterations} iterations"
                )
            else:
                logger.info(
                    f"  ✅ Optimization complete. "
                    f"Projected score: {projected_score}/100 after {optimization_iterations} iterations"
                )

        # ══════════════════════════════════════════════════
        # STEP 9: Generate Diff View
        # ══════════════════════════════════════════════════
        logger.info("Step 9: Generating diff view")
        diff_view = None
        if rewrite_result:
            diff_view = generate_diffs(rewrite_result)

        # ══════════════════════════════════════════════════
        # Save full analysis to DB
        # ══════════════════════════════════════════════════
        analysis_id = save_full_analysis({
            "resume_id": resume_id,
            "job_description_id": jd_data["id"],
            "ats_scores": ats_report,
            "keyword_matches": [
                {"keyword": m["keyword"], "frequency_resume": m.get("frequency_resume", 0),
                 "frequency_jd": m.get("frequency_jd", 0)}
                for m in keyword_gaps.get("matched_keywords", [])
            ],
            "keyword_gaps": [
                {"keyword": m["keyword"], "gap_type": "missing",
                 "impact_score": m.get("impact_score", 0),
                 "recommendation": m.get("recommendation", "")}
                for m in keyword_gaps.get("missing_keywords", [])
            ] + [
                {"keyword": m["keyword"], "gap_type": "weak",
                 "impact_score": 0.5, "recommendation": m.get("recommendation", "")}
                for m in keyword_gaps.get("weak_keywords", [])
            ] + [
                {"keyword": m["keyword"], "gap_type": "overused",
                 "impact_score": 0.3, "recommendation": m.get("recommendation", "")}
                for m in keyword_gaps.get("overused_keywords", [])
            ],
            "diffs": [
                {
                    "section_name": d["section_name"],
                    "original_text": d["original_text"],
                    "optimized_text": d["optimized_text"],
                    "reason_for_change": d["reason_for_change"],
                    "change_type": d.get("change_type", "rewrite"),
                    "keywords_added": d.get("keywords_added", []),
                    "score_impact": d.get("score_impact", 0),
                }
                for d in (diff_view or {}).get("diffs", [])
            ],
            "recruiter_review": recruiter_result,
            "hm_review": hm_result,
        })

        elapsed = round(time.time() - start_time, 2)
        logger.info(f"Full analysis complete in {elapsed}s ({optimization_iterations} optimization iterations)")

        # ══════════════════════════════════════════════════
        # Build Response
        # ══════════════════════════════════════════════════
        return FullAnalysisResponse(
            success=True,
            message=(
                f"Analysis complete. Initial ATS Score: {initial_score}/100 → "
                f"Projected Score: {projected_score}/100 "
                f"({optimization_iterations} optimization iterations)"
            ),
            analysis_id=analysis_id,
            resume_data=_build_resume_response(resume_data, raw_text, ext),
            jd_data=_build_jd_response(jd_data),
            ats_scores=ats_report,
            keyword_gaps=keyword_gaps,
            duplicate_report=duplicate_report,
            recruiter_review=recruiter_result,
            hm_review=hm_result,
            diff_view=diff_view,
            processing_time_seconds=elapsed,
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Analysis pipeline error: {e}", exc_info=True)
        raise HTTPException(500, f"Analysis error: {str(e)}")


@router.get("/analysis/{analysis_id}")
async def get_analysis_results(analysis_id: str):
    """Retrieve a previously computed analysis."""
    result = get_analysis(analysis_id)
    if not result:
        raise HTTPException(404, f"Analysis not found: {analysis_id}")
    return {"success": True, "analysis": result}


@router.post("/apply-changes")
async def apply_change_decisions(
    analysis_id: str = Form(...),
    decisions_json: str = Form(...),
):
    """
    Accept or reject individual resume changes.

    decisions_json: JSON string of [{diff_id, status}] pairs
    where status is 'accepted' or 'rejected'
    """
    import json

    try:
        decisions = json.loads(decisions_json)
    except json.JSONDecodeError:
        raise HTTPException(400, "Invalid decisions JSON")

    analysis = get_analysis(analysis_id)
    if not analysis:
        raise HTTPException(404, f"Analysis not found: {analysis_id}")

    # Apply decisions
    decisions_map = {d["diff_id"]: d["status"] for d in decisions}
    result = apply_changes(analysis.get("diffs", []), decisions_map)

    # Update database
    for decision in decisions:
        update_diff_status(decision["diff_id"], decision["status"])

    return {
        "success": True,
        "message": f"Applied {result['accepted_count']} changes, rejected {result['rejected_count']}",
        "accepted_count": result["accepted_count"],
        "rejected_count": result["rejected_count"],
        "estimated_score_boost": result["estimated_score_boost"],
        "total_keywords_added": result["total_keywords_added"],
    }


# ── Helper Functions ──────────────────────────────────────

def _build_resume_response(resume_data: dict, raw_text: str, file_type: str = None) -> dict:
    """Build the resume portion of the response."""
    return {
        "id": resume_data.get("id"),
        "filename": resume_data.get("filename"),
        "raw_text": raw_text[:500] + "..." if len(raw_text) > 500 else raw_text,
        "contact": resume_data.get("contact", {}),
        "skills": resume_data.get("skills", []),
        "skill_categories": resume_data.get("skill_categories", {}),
        "education": resume_data.get("education", []),
        "experience": resume_data.get("experience", []),
        "projects": resume_data.get("projects", []),
        "certifications": resume_data.get("certifications", []),
        "achievements": resume_data.get("achievements", []),
        "summary": resume_data.get("summary"),
        "file_type": file_type,
    }


def _build_jd_response(jd_data: dict) -> dict:
    """Build the JD portion of the response (exclude raw_text for brevity)."""
    return {
        "id": jd_data.get("id"),
        "title": jd_data.get("title"),
        "company": jd_data.get("company"),
        "required_skills": jd_data.get("required_skills", []),
        "preferred_skills": jd_data.get("preferred_skills", []),
        "frameworks": jd_data.get("frameworks", []),
        "technologies": jd_data.get("technologies", []),
        "responsibilities": jd_data.get("responsibilities", []),
        "qualifications": jd_data.get("qualifications", []),
        "education_requirements": jd_data.get("education_requirements", []),
        "soft_skills": jd_data.get("soft_skills", []),
        "domain_knowledge": jd_data.get("domain_knowledge", []),
        "experience_years": jd_data.get("experience_years"),
        "top_ats_keywords": jd_data.get("top_ats_keywords", []),
        "candidate_archetype": jd_data.get("candidate_archetype"),
        "hiring_intent": jd_data.get("hiring_intent"),
        "hidden_expectations": jd_data.get("hidden_expectations", []),
    }
