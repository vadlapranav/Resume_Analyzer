"""
Hiring Manager Review Engine
==============================
Simulates a hiring manager's deep resume evaluation using AI.

Unlike the recruiter (7-second scan), the hiring manager performs
a thorough technical assessment analyzing:
  - Technical depth (how deep is their expertise?)
  - Project complexity (toy projects vs production systems?)
  - Relevance (does their background match our needs?)
  - Business impact (do they understand business outcomes?)
  - Ownership signals (leader vs follower language?)

Output: Hire / Maybe / Reject with detailed reasoning.
"""

import logging

from backend.core.ai_provider import get_ai_provider

logger = logging.getLogger(__name__)


HM_PROMPT = """You are a Senior Engineering Manager at a top tech company.
You are reviewing a candidate's resume for a technical position on your team.
You've already decided to look at this resume (it passed the recruiter screen).
Now you need to decide: HIRE, MAYBE, or REJECT.

POSITION: {job_title}
COMPANY: {company}

JOB REQUIREMENTS:
{jd_summary}

CANDIDATE'S RESUME:
\"\"\"
{resume_text}
\"\"\"

CANDIDATE'S SKILLS: {skills}
CANDIDATE'S PROJECTS: {projects}

Perform a thorough hiring manager evaluation. Assess the candidate across 5 dimensions.

Return a JSON object with exactly this structure:
{{
  "verdict": "hire" or "maybe" or "reject",
  "confidence": 0.72,
  "technical_depth": {{
    "score": 7.0,
    "max": 10,
    "assessment": "1-2 sentence assessment of technical depth",
    "evidence": ["specific evidence from resume supporting this score"]
  }},
  "project_complexity": {{
    "score": 6.5,
    "max": 10,
    "assessment": "1-2 sentence assessment of project complexity",
    "evidence": ["specific evidence from resume"]
  }},
  "relevance": {{
    "score": 8.0,
    "max": 10,
    "assessment": "how relevant is their background to this specific role"
  }},
  "business_impact": {{
    "score": 5.5,
    "max": 10,
    "assessment": "do they demonstrate understanding of business outcomes",
    "suggestion": "specific suggestion to improve business impact storytelling"
  }},
  "ownership_signals": {{
    "score": 6.0,
    "max": 10,
    "assessment": "do they show leadership, initiative, and ownership",
    "evidence": ["verbs and phrases that indicate ownership level"]
  }},
  "detailed_reasoning": "A 3-4 sentence narrative written as the hiring manager explaining your verdict. Reference specific resume content."
}}

Rules:
1. Be thorough but fair — focus on evidence from the resume
2. verdict must be exactly "hire", "maybe", or "reject"
3. confidence should be 0.0 to 1.0
4. Each dimension score should be 0-10
5. Always provide specific evidence from the resume
6. Consider the match between candidate background and job requirements
7. Return ONLY the JSON object
"""


def simulate_hm_review(
    resume_text: str,
    resume_data: dict,
    jd_data: dict,
) -> dict:
    """
    Simulate a hiring manager's deep resume evaluation.

    Args:
        resume_text: Raw resume text
        resume_data: Parsed resume data
        jd_data: Parsed JD data

    Returns:
        HiringManagerReviewReport dict
    """
    try:
        ai = get_ai_provider()

        # Build context
        jd_summary = _build_jd_context(jd_data)
        projects_summary = _summarize_projects(resume_data.get("projects", []))

        prompt = HM_PROMPT.format(
            job_title=jd_data.get("title", "Technical Role"),
            company=jd_data.get("company", "Company"),
            jd_summary=jd_summary,
            resume_text=resume_text[:4000],
            skills=", ".join(resume_data.get("skills", [])[:25]),
            projects=projects_summary,
        )

        result = ai.generate_json(prompt, max_tokens=3000)
        return _validate_hm_result(result)

    except Exception as e:
        logger.warning(f"AI HM review failed, using heuristic fallback: {e}")
        return _heuristic_hm_review(resume_data, jd_data)


def _build_jd_context(jd_data: dict) -> str:
    """Build JD context for HM prompt."""
    parts = []
    if jd_data.get("required_skills"):
        parts.append(f"Required skills: {', '.join(jd_data['required_skills'][:15])}")
    if jd_data.get("experience_years"):
        parts.append(f"Experience: {jd_data['experience_years']}")
    if jd_data.get("responsibilities"):
        parts.append("Key responsibilities:")
        for r in jd_data["responsibilities"][:5]:
            parts.append(f"  - {r}")
    if jd_data.get("candidate_archetype"):
        archetype = jd_data["candidate_archetype"]
        if isinstance(archetype, dict):
            parts.append(f"Looking for: {archetype.get('seniority_level', '')} {archetype.get('role_type', '')}")
    return "\n".join(parts)


def _summarize_projects(projects: list) -> str:
    """Create a concise project summary."""
    if not projects:
        return "No projects listed"
    summaries = []
    for p in projects[:5]:
        name = p.get("name", "Unnamed")
        techs = ", ".join(p.get("technologies", [])[:5])
        desc = (p.get("description") or "")[:100]
        summaries.append(f"- {name} ({techs}): {desc}")
    return "\n".join(summaries)


def _validate_hm_result(result: dict) -> dict:
    """Validate and normalize HM review result."""
    # Ensure verdict is valid
    verdict = str(result.get("verdict", "maybe")).lower()
    if verdict not in ("hire", "maybe", "reject"):
        verdict = "maybe"

    defaults = {
        "verdict": verdict,
        "confidence": max(0.0, min(1.0, float(result.get("confidence", 0.5)))),
        "technical_depth": result.get("technical_depth", {"score": 5.0, "max": 10, "assessment": "", "evidence": []}),
        "project_complexity": result.get("project_complexity", {"score": 5.0, "max": 10, "assessment": "", "evidence": []}),
        "relevance": result.get("relevance", {"score": 5.0, "max": 10, "assessment": ""}),
        "business_impact": result.get("business_impact", {"score": 5.0, "max": 10, "assessment": "", "suggestion": ""}),
        "ownership_signals": result.get("ownership_signals", {"score": 5.0, "max": 10, "assessment": "", "evidence": []}),
        "detailed_reasoning": result.get("detailed_reasoning", ""),
    }

    return defaults


def _heuristic_hm_review(resume_data: dict, jd_data: dict) -> dict:
    """Fallback: heuristic-based HM review without AI."""
    skills = resume_data.get("skills", [])
    experience = resume_data.get("experience", [])
    projects = resume_data.get("projects", [])
    jd_required = set(s.lower() for s in jd_data.get("required_skills", []))

    # Skill overlap
    skill_overlap = len(set(s.lower() for s in skills) & jd_required)
    skill_ratio = skill_overlap / max(len(jd_required), 1)

    # Determine verdict
    if skill_ratio >= 0.7 and len(experience) >= 2:
        verdict = "hire"
        confidence = 0.6
    elif skill_ratio >= 0.4:
        verdict = "maybe"
        confidence = 0.5
    else:
        verdict = "reject"
        confidence = 0.4

    return {
        "verdict": verdict,
        "confidence": confidence,
        "technical_depth": {
            "score": min(len(skills) * 0.5, 8.0),
            "max": 10,
            "assessment": f"Candidate lists {len(skills)} skills with {skill_overlap} matching JD requirements",
            "evidence": [],
        },
        "project_complexity": {
            "score": min(len(projects) * 2.0, 8.0) if projects else 3.0,
            "max": 10,
            "assessment": f"{len(projects)} projects listed" if projects else "No projects found",
            "evidence": [],
        },
        "relevance": {
            "score": round(skill_ratio * 10, 1),
            "max": 10,
            "assessment": f"{round(skill_ratio * 100)}% skill overlap with requirements",
        },
        "business_impact": {
            "score": 5.0,
            "max": 10,
            "assessment": "Unable to assess without AI — review manually",
            "suggestion": "Add quantified business outcomes to experience entries",
        },
        "ownership_signals": {
            "score": 5.0,
            "max": 10,
            "assessment": "Unable to assess ownership language without AI",
            "evidence": [],
        },
        "detailed_reasoning": "Heuristic assessment — AI provider unavailable for detailed HM simulation.",
    }
