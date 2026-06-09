"""
Recruiter Review Engine
========================
Simulates a recruiter's 7-second resume scan using AI.

A recruiter typically spends 6-8 seconds on initial resume scan.
This engine simulates that rapid assessment, analyzing:
  - Visual structure & formatting
  - Keyword placement (are key skills above the fold?)
  - Project quality (quantified impact?)
  - Experience quality (progression, action verbs)
  - Skill presentation (organized, categorized)

Outputs:
  - Red flags that would cause immediate rejection
  - Skipped sections (recruiter wouldn't read)
  - Weak/strong sections
  - Interview probability (0.0 to 1.0)
  - Detailed reasoning

Uses AI provider for nuanced assessment.
"""

import logging

from backend.core.ai_provider import get_ai_provider

logger = logging.getLogger(__name__)


RECRUITER_PROMPT = """You are an experienced technical recruiter at a top tech company.
You are reviewing a resume for the following position. You spend exactly 7 SECONDS scanning the resume — simulate that rapid first-pass assessment.

JOB TITLE: {job_title}
COMPANY: {company}

JOB DESCRIPTION (key requirements):
{jd_summary}

CANDIDATE'S RESUME:
\"\"\"
{resume_text}
\"\"\"

CANDIDATE'S PARSED SKILLS: {skills}

Perform a 7-second recruiter scan simulation. Analyze what you would notice, skip, and flag.

Return a JSON object with exactly this structure:
{{
  "interview_probability": 0.65,
  "scan_simulation": {{
    "visual_structure": {{
      "score": 7.5,
      "max": 10,
      "issues": ["list of structural issues noticed in 7 seconds"]
    }},
    "keyword_placement": {{
      "score": 6.0,
      "max": 10,
      "issues": ["list of keyword placement problems"]
    }},
    "project_quality": {{
      "score": 8.0,
      "max": 10,
      "strengths": ["what stood out positively about projects"],
      "issues": ["project-related concerns"]
    }},
    "experience_quality": {{
      "score": 7.0,
      "max": 10,
      "strengths": ["positive experience signals"],
      "issues": ["experience-related concerns"]
    }},
    "skill_presentation": {{
      "score": 6.5,
      "max": 10,
      "issues": ["how skills section could be improved"]
    }}
  }},
  "red_flags": [
    {{
      "flag": "specific red flag description",
      "severity": "high/medium/low",
      "suggestion": "how to fix this"
    }}
  ],
  "skipped_sections": ["sections a recruiter would skip in 7 seconds"],
  "weak_sections": ["sections that need improvement with brief reason"],
  "strong_sections": ["sections that impressed with brief reason"],
  "detailed_reasoning": "A 2-3 sentence narrative of what a recruiter would think during the 7-second scan. Write in first person as the recruiter."
}}

Rules:
1. Be realistic — recruiters are busy and harsh
2. interview_probability should be between 0.0 and 1.0
3. Each score should be 0-10 (integer or one decimal)
4. Red flags should be specific and actionable
5. Consider ATS compatibility in your assessment
6. Return ONLY the JSON object
"""


def simulate_recruiter_review(
    resume_text: str,
    resume_data: dict,
    jd_data: dict,
) -> dict:
    """
    Simulate a recruiter's 7-second resume scan.

    Args:
        resume_text: Raw resume text
        resume_data: Parsed resume data (skills, experience, etc.)
        jd_data: Parsed JD data

    Returns:
        RecruiterReviewReport dict
    """
    try:
        ai = get_ai_provider()

        # Build JD summary for prompt
        jd_summary = _build_jd_summary(jd_data)

        prompt = RECRUITER_PROMPT.format(
            job_title=jd_data.get("title", "Not specified"),
            company=jd_data.get("company", "Not specified"),
            jd_summary=jd_summary,
            resume_text=resume_text[:4000],  # Limit input
            skills=", ".join(resume_data.get("skills", [])[:30]),
        )

        result = ai.generate_json(prompt, max_tokens=3000)
        return _validate_recruiter_result(result)

    except Exception as e:
        logger.warning(f"AI recruiter review failed, using heuristic fallback: {e}")
        return _heuristic_recruiter_review(resume_text, resume_data, jd_data)


def _build_jd_summary(jd_data: dict) -> str:
    """Build a concise JD summary for the prompt."""
    parts = []
    if jd_data.get("required_skills"):
        parts.append(f"Required: {', '.join(jd_data['required_skills'][:10])}")
    if jd_data.get("experience_years"):
        parts.append(f"Experience: {jd_data['experience_years']}")
    if jd_data.get("education_requirements"):
        parts.append(f"Education: {', '.join(str(e) for e in jd_data['education_requirements'][:3])}")
    if jd_data.get("responsibilities"):
        parts.append(f"Key responsibilities: {'; '.join(str(r) for r in jd_data['responsibilities'][:5])}")
    return "\n".join(parts) if parts else "General technical role"


def _validate_recruiter_result(result: dict) -> dict:
    """Ensure all required fields exist with correct types."""
    defaults = {
        "interview_probability": 0.5,
        "scan_simulation": {
            "visual_structure": {"score": 5.0, "max": 10, "issues": []},
            "keyword_placement": {"score": 5.0, "max": 10, "issues": []},
            "project_quality": {"score": 5.0, "max": 10, "strengths": [], "issues": []},
            "experience_quality": {"score": 5.0, "max": 10, "strengths": [], "issues": []},
            "skill_presentation": {"score": 5.0, "max": 10, "issues": []},
        },
        "red_flags": [],
        "skipped_sections": [],
        "weak_sections": [],
        "strong_sections": [],
        "detailed_reasoning": "",
    }

    validated = {}
    for key, default in defaults.items():
        value = result.get(key)
        if value is None:
            validated[key] = default
        elif isinstance(default, dict) and isinstance(value, dict):
            # Deep merge for scan_simulation
            if key == "scan_simulation":
                merged = {}
                for sub_key, sub_default in default.items():
                    merged[sub_key] = value.get(sub_key, sub_default)
                validated[key] = merged
            else:
                validated[key] = value
        else:
            validated[key] = value

    # Clamp interview probability
    prob = validated.get("interview_probability", 0.5)
    validated["interview_probability"] = max(0.0, min(1.0, float(prob)))

    return validated


def _heuristic_recruiter_review(
    resume_text: str,
    resume_data: dict,
    jd_data: dict,
) -> dict:
    """Fallback: heuristic-based recruiter review without AI."""
    import re

    red_flags = []
    strong = []
    weak = []
    skills = resume_data.get("skills", [])
    experience = resume_data.get("experience", [])
    projects = resume_data.get("projects", [])

    # Check for quantified metrics
    has_metrics = bool(re.search(r'\d+%|\$[\d,]+|\d+x|\d+\+', resume_text))
    if not has_metrics:
        red_flags.append({
            "flag": "No quantified metrics found in resume",
            "severity": "high",
            "suggestion": "Add measurable achievements (e.g., 'Improved performance by 40%')",
        })

    # Check skill count
    if len(skills) < 5:
        weak.append("Skills section — too few skills listed")
    elif len(skills) > 8:
        strong.append("Skills section — comprehensive skill coverage")

    # Check experience
    if not experience:
        red_flags.append({
            "flag": "No work experience section found",
            "severity": "medium",
            "suggestion": "Add relevant work experience, internships, or freelance work",
        })

    # Check projects
    if projects:
        strong.append(f"Projects section — {len(projects)} projects listed")
    else:
        weak.append("No projects section found")

    # Estimate interview probability
    prob = 0.3
    prob += 0.1 * min(len(skills) / 10, 0.3)
    prob += 0.1 if has_metrics else 0
    prob += 0.1 if len(experience) >= 2 else 0
    prob += 0.1 if projects else 0

    return {
        "interview_probability": round(min(prob, 0.95), 2),
        "scan_simulation": {
            "visual_structure": {"score": 6.0, "max": 10, "issues": ["Unable to assess layout without AI"]},
            "keyword_placement": {"score": 5.0, "max": 10, "issues": []},
            "project_quality": {"score": 6.0 if projects else 3.0, "max": 10, "strengths": [], "issues": []},
            "experience_quality": {"score": 6.0 if experience else 3.0, "max": 10, "strengths": [], "issues": []},
            "skill_presentation": {"score": 6.0, "max": 10, "issues": []},
        },
        "red_flags": red_flags,
        "skipped_sections": [],
        "weak_sections": weak,
        "strong_sections": strong,
        "detailed_reasoning": "Heuristic assessment — AI provider unavailable for detailed recruiter simulation.",
    }
