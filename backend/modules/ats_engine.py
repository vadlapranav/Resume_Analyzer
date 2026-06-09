"""
ATS Analysis Engine (Enhanced)
================================
Multi-dimensional ATS scoring with mathematical explainability.

Expanded from 3-score (semantic, keyword, ATS) to 6-dimension scoring:
  1. Keyword Match — exact keyword overlap with JD
  2. Skill Match — technical skill alignment (exact + fuzzy)
  3. Experience Match — years and relevance
  4. Education Match — degree level and field
  5. Project Match — project relevance and tech overlap
  6. Domain Match — industry/domain keyword alignment

Formula: ATS = Σ(subscore_i × weight_i)
Weights: 0.25 + 0.20 + 0.20 + 0.10 + 0.15 + 0.10 = 1.00

Every score includes:
  - Numerical value (0-100)
  - Weight used
  - Weighted contribution
  - Mathematical formula
  - Detailed breakdown
"""

import re
import logging
from typing import Optional

from backend.modules.embedding_engine import get_embedding, cosine_similarity
from backend.config import ATS_WEIGHTS

logger = logging.getLogger(__name__)


def compute_ats_report(
    resume_data: dict,
    jd_data: dict,
    resume_text: str,
    jd_text: str,
) -> dict:
    """
    Run the complete 6-dimension ATS analysis.

    Args:
        resume_data: Parsed resume JSON (contact, skills, experience, education, projects)
        jd_data: Parsed JD JSON (required_skills, technologies, etc.)
        resume_text: Raw resume text
        jd_text: Raw JD text

    Returns:
        dict matching the ATSReport schema with full explainability
    """
    weights = ATS_WEIGHTS

    # 1. Keyword Match Score
    keyword_result = _score_keyword_match(resume_text, jd_data)

    # 2. Skill Match Score
    skill_result = _score_skill_match(
        resume_data.get("skills", []),
        jd_data.get("required_skills", []) + jd_data.get("preferred_skills", []),
    )

    # 3. Experience Match Score
    experience_result = _score_experience_match(
        resume_data.get("experience", []),
        jd_data,
    )

    # 4. Education Match Score
    education_result = _score_education_match(
        resume_data.get("education", []),
        jd_data.get("education_requirements", []),
    )

    # 5. Project Match Score
    project_result = _score_project_match(
        resume_data.get("projects", []),
        jd_data,
    )

    # 6. Domain Match Score
    domain_result = _score_domain_match(resume_text, jd_data)

    # Calculate overall score
    subscores = {
        "keyword_match": {**keyword_result, "weight": weights["keyword_match"]},
        "skill_match": {**skill_result, "weight": weights["skill_match"]},
        "experience_match": {**experience_result, "weight": weights["experience_match"]},
        "education_match": {**education_result, "weight": weights["education_match"]},
        "project_match": {**project_result, "weight": weights["project_match"]},
        "domain_match": {**domain_result, "weight": weights["domain_match"]},
    }

    # Compute weighted total
    overall = 0.0
    for key, sub in subscores.items():
        contribution = sub["score"] * sub["weight"]
        sub["weighted_contribution"] = round(contribution, 2)
        overall += contribution

    overall = round(overall, 2)

    # Generate reasoning
    reasoning = _generate_reasoning(subscores, overall)

    return {
        "overall": overall,
        "keyword_match": keyword_result["score"],
        "skill_match": skill_result["score"],
        "experience_match": experience_result["score"],
        "education_match": education_result["score"],
        "project_match": project_result["score"],
        "domain_match": domain_result["score"],
        "subscores": subscores,
        "reasoning": reasoning,
        "score_formula": "SUM(subscore_i × weight_i) for i in [keyword, skill, experience, education, project, domain]",
    }


def simulate_ats_score(
    optimized_text: str,
    original_resume_data: dict,
    jd_data: dict,
    jd_text: str,
) -> dict:
    """
    Simulate ATS scoring on optimized resume text.

    This re-runs the full 6-dimension ATS analysis using the rewritten
    resume text, allowing us to project the score *before* the user
    re-uploads. Used by the iterative optimization loop to decide
    whether another rewrite pass is needed.

    Args:
        optimized_text: The resume text after applying rewrites
        original_resume_data: Original parsed resume data (for education/experience structure)
        jd_data: Parsed JD data
        jd_text: Raw JD text

    Returns:
        Same dict structure as compute_ats_report()
    """
    from backend.modules.skill_extractor import extract_skills

    # Re-extract skills from the optimized text
    optimized_skills, _ = extract_skills(optimized_text)

    # Build a simulated resume_data using optimized text but keeping
    # structural data (education, experience entries) from original
    simulated_data = {
        **original_resume_data,
        "skills": list(set(original_resume_data.get("skills", []) + optimized_skills)),
    }

    return compute_ats_report(
        resume_data=simulated_data,
        jd_data=jd_data,
        resume_text=optimized_text,
        jd_text=jd_text,
    )


# ── Subscore Calculators ──────────────────────────────────

def _score_keyword_match(resume_text: str, jd_data: dict) -> dict:
    """
    Score: What percentage of JD's top ATS keywords appear in the resume?
    Formula: matched_keywords / total_jd_keywords × 100
    """
    top_keywords = jd_data.get("top_ats_keywords", [])
    all_skills = (
        jd_data.get("required_skills", [])
        + jd_data.get("frameworks", [])
        + jd_data.get("technologies", [])
    )

    # Build keyword list from top_ats_keywords (if available) or fall back to skills
    if top_keywords and isinstance(top_keywords[0], dict):
        jd_keywords = [kw["keyword"] for kw in top_keywords]
    else:
        jd_keywords = list(set(all_skills))[:25]

    if not jd_keywords:
        return {"score": 50.0, "formula": "No JD keywords to match", "details": {}}

    resume_lower = resume_text.lower()
    matched = []
    missing = []

    for kw in jd_keywords:
        if kw.lower() in resume_lower:
            matched.append(kw)
        else:
            missing.append(kw)

    score = (len(matched) / len(jd_keywords)) * 100 if jd_keywords else 0
    score = round(min(score, 100), 2)

    return {
        "score": score,
        "formula": "matched_keywords / total_jd_keywords × 100",
        "details": {
            "matched_count": len(matched),
            "total_jd_keywords": len(jd_keywords),
            "matched_keywords": matched,
            "missing_keywords": missing,
        },
    }


def _score_skill_match(resume_skills: list, jd_skills: list) -> dict:
    """
    Score: Technical skill alignment with fuzzy matching bonus.
    Formula: (exact_matches + 0.7 × partial_matches) / total_required × 100
    """
    if not jd_skills:
        return {"score": 50.0, "formula": "No JD skills to match", "details": {}}

    resume_set = {s.lower() for s in resume_skills}
    jd_set_list = list(dict.fromkeys([s.lower() for s in jd_skills]))  # dedupe preserving order

    exact_matches = [s for s in jd_set_list if s in resume_set]

    # Simple partial matching (substring)
    remaining = [s for s in jd_set_list if s not in resume_set]
    partial_matches = []
    for jd_skill in remaining:
        for res_skill in resume_set:
            if jd_skill in res_skill or res_skill in jd_skill:
                partial_matches.append({"jd_skill": jd_skill, "resume_skill": res_skill})
                break

    total_required = len(jd_set_list)
    effective_matches = len(exact_matches) + 0.7 * len(partial_matches)
    score = (effective_matches / total_required) * 100
    score = round(min(score, 100), 2)

    return {
        "score": score,
        "formula": "(exact_matches + 0.7 × partial_matches) / total_required × 100",
        "details": {
            "exact_matches": len(exact_matches),
            "partial_matches": len(partial_matches),
            "total_required": total_required,
            "matched_skills": exact_matches,
        },
    }


def _score_experience_match(experience: list, jd_data: dict) -> dict:
    """
    Score: Experience years coverage and relevance.
    Formula: min(candidate_years / required_years, 1.0) × relevance_factor × 100
    """
    # Extract required years from JD
    exp_years_str = jd_data.get("experience_years", "")
    required_years = 0
    if exp_years_str:
        match = re.search(r'(\d+)', str(exp_years_str))
        if match:
            required_years = int(match.group(1))

    # Estimate candidate years from experience entries
    candidate_years = 0
    for exp in experience:
        duration = exp.get("duration", "")
        if duration:
            years_match = re.findall(r'(\d{4})', str(duration))
            if len(years_match) >= 2:
                try:
                    candidate_years += int(years_match[1]) - int(years_match[0])
                except ValueError:
                    candidate_years += 1
            else:
                candidate_years += 1  # Assume 1 year if can't parse

    if required_years == 0:
        # No explicit requirement — score based on having any experience
        score = min(len(experience) * 25, 100) if experience else 30.0
    else:
        years_ratio = min(candidate_years / required_years, 1.5)  # Cap at 150%
        relevance_factor = 0.8  # Default relevance
        score = min(years_ratio * relevance_factor * 100, 100)

    score = round(score, 2)

    return {
        "score": score,
        "formula": "min(candidate_years / required_years, 1.0) × relevance_factor × 100",
        "details": {
            "candidate_years": candidate_years,
            "required_years": required_years,
            "experience_count": len(experience),
            "relevance_factor": 0.8,
        },
    }


def _score_education_match(education: list, edu_requirements: list) -> dict:
    """
    Score: Education level and field relevance.
    Formula: degree_match × field_relevance × 100
    """
    if not education:
        return {
            "score": 40.0,
            "formula": "degree_match × field_relevance × 100",
            "details": {"degree_level_met": False, "field_relevant": False, "note": "No education data found"},
        }

    # Check degree levels
    degree_levels = {
        'phd': 4, 'doctorate': 4,
        'master': 3, 'ms': 3, 'mtech': 3, 'mba': 3, 'ma': 3,
        'bachelor': 2, 'bs': 2, 'btech': 2, 'ba': 2, 'bca': 2, 'be': 2,
    }

    candidate_level = 0
    for edu in education:
        degree = (edu.get("degree") or "").lower().replace(".", "").replace("'", "")
        for key, level in degree_levels.items():
            if key in degree:
                candidate_level = max(candidate_level, level)
                break

    # Check if requirements mention specific degree level
    required_level = 0
    if edu_requirements:
        req_text = " ".join(str(r) for r in edu_requirements).lower()
        for key, level in degree_levels.items():
            if key in req_text:
                required_level = max(required_level, level)

    degree_match = 1.0
    if required_level > 0:
        if candidate_level >= required_level:
            degree_match = 1.0
        elif candidate_level > 0:
            degree_match = 0.7
        else:
            degree_match = 0.4

    # Field relevance (simplified — could be enhanced with AI)
    field_relevance = 0.85 if candidate_level > 0 else 0.5

    score = round(degree_match * field_relevance * 100, 2)

    return {
        "score": score,
        "formula": "degree_match × field_relevance × 100",
        "details": {
            "degree_level_met": candidate_level >= required_level,
            "candidate_degree_level": candidate_level,
            "required_degree_level": required_level,
            "field_relevant": field_relevance > 0.7,
        },
    }


def _score_project_match(projects: list, jd_data: dict) -> dict:
    """
    Score: Project relevance and technology overlap.
    Formula: avg(project_relevance_scores) × tech_overlap_ratio × 100
    """
    if not projects:
        return {
            "score": 35.0,
            "formula": "avg(project_relevance_scores) × tech_overlap_ratio × 100",
            "details": {"relevant_projects": 0, "total_projects": 0, "note": "No projects found"},
        }

    jd_techs = set(
        s.lower() for s in (
            jd_data.get("technologies", [])
            + jd_data.get("frameworks", [])
            + jd_data.get("required_skills", [])
        )
    )

    if not jd_techs:
        return {
            "score": 60.0,
            "formula": "Projects found but no JD tech to compare",
            "details": {"total_projects": len(projects)},
        }

    relevant_count = 0
    tech_overlaps = []

    for project in projects:
        project_techs = set(
            t.lower() for t in (project.get("technologies") or [])
        )
        # Also check description text
        desc = (project.get("description") or "").lower()
        name = (project.get("name") or "").lower()
        full_text = f"{name} {desc}"

        text_matches = sum(1 for tech in jd_techs if tech in full_text)
        tech_overlap = len(project_techs & jd_techs) + text_matches

        if tech_overlap > 0:
            relevant_count += 1
            overlap_ratio = tech_overlap / max(len(jd_techs), 1)
            tech_overlaps.append(min(overlap_ratio, 1.0))

    if tech_overlaps:
        avg_relevance = sum(tech_overlaps) / len(tech_overlaps)
        coverage = relevant_count / len(projects) if projects else 0
        score = avg_relevance * (0.5 + 0.5 * coverage) * 100
    else:
        score = 30.0

    score = round(min(score, 100), 2)

    return {
        "score": score,
        "formula": "avg(project_relevance_scores) × tech_overlap_ratio × 100",
        "details": {
            "relevant_projects": relevant_count,
            "total_projects": len(projects),
            "avg_tech_overlap": round(sum(tech_overlaps) / max(len(tech_overlaps), 1), 2),
        },
    }


def _score_domain_match(resume_text: str, jd_data: dict) -> dict:
    """
    Score: Domain/industry keyword overlap.
    Formula: domain_keyword_overlap × industry_relevance × 100
    """
    domain_keywords = jd_data.get("domain_knowledge", [])
    responsibilities = jd_data.get("responsibilities", [])

    # Build domain keyword set from domain_knowledge + responsibility keywords
    domain_terms = set(kw.lower() for kw in domain_keywords)
    for resp in responsibilities:
        # Extract key terms from responsibilities
        words = re.findall(r'\b[a-z]{4,}\b', resp.lower())
        domain_terms.update(words[:3])  # Take top 3 words per responsibility

    if not domain_terms:
        return {
            "score": 50.0,
            "formula": "No domain keywords to match",
            "details": {},
        }

    resume_lower = resume_text.lower()
    found = sum(1 for term in domain_terms if term in resume_lower)

    overlap = found / len(domain_terms) if domain_terms else 0
    score = round(min(overlap * 100, 100), 2)

    return {
        "score": score,
        "formula": "domain_keyword_overlap × industry_relevance × 100",
        "details": {
            "domain_keywords_found": found,
            "domain_keywords_required": len(domain_terms),
        },
    }


# ── Reasoning Generator ──────────────────────────────────

def _generate_reasoning(subscores: dict, overall: float) -> list:
    """Generate human-readable reasoning for the ATS score."""
    reasoning = []

    # Overall assessment
    if overall >= 80:
        reasoning.append(f"Strong overall match ({overall}/100). Resume aligns well with this position.")
    elif overall >= 60:
        reasoning.append(f"Moderate match ({overall}/100). Resume shows potential but has notable gaps.")
    elif overall >= 40:
        reasoning.append(f"Weak match ({overall}/100). Significant gaps exist between resume and requirements.")
    else:
        reasoning.append(f"Poor match ({overall}/100). Resume needs substantial tailoring for this role.")

    # Per-dimension insights
    for name, data in subscores.items():
        score = data["score"]
        details = data.get("details", {})

        if name == "keyword_match":
            missing = details.get("missing_keywords", [])
            if missing:
                reasoning.append(
                    f"Missing {len(missing)} key ATS keywords: {', '.join(missing[:5])}"
                    + (f" and {len(missing) - 5} more" if len(missing) > 5 else "")
                )
        elif name == "skill_match" and score < 60:
            reasoning.append(
                f"Skill gap detected: only {details.get('exact_matches', 0)} exact matches "
                f"out of {details.get('total_required', 0)} required skills."
            )
        elif name == "experience_match":
            cand = details.get("candidate_years", 0)
            req = details.get("required_years", 0)
            if req > 0 and cand < req:
                reasoning.append(f"Experience gap: {cand} years vs {req} years required.")
        elif name == "project_match" and score < 50:
            reasoning.append("Project portfolio shows limited relevance to the target role.")
        elif name == "domain_match" and score < 50:
            reasoning.append("Resume lacks domain-specific keywords that ATS systems look for.")

    return reasoning
