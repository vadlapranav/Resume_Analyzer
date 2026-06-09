"""
JD Parser Module
=================
AI-powered job description parsing engine.

Extracts structured data from raw job description text:
  - Required/Preferred skills
  - Frameworks & Technologies
  - Responsibilities & Qualifications
  - Education requirements
  - Soft skills & Domain knowledge
  - Top ATS keywords (ranked by importance)
  - Candidate archetype
  - Hiring intent analysis
  - Hidden expectations

Uses the AI provider abstraction for LLM calls.
Falls back to regex-based extraction if AI is unavailable.
"""

import re
import json
import logging
from typing import Optional

from backend.core.ai_provider import get_ai_provider
from backend.modules.skill_extractor import extract_skills

logger = logging.getLogger(__name__)


JD_PARSE_PROMPT = """You are an expert ATS (Applicant Tracking System) engineer and technical recruiter.

Analyze the following job description and extract structured data.

JOB DESCRIPTION:
\"\"\"
{jd_text}
\"\"\"

Extract and return a JSON object with exactly this structure:
{{
  "title": "extracted job title or null",
  "company": "extracted company name or null",
  "required_skills": ["list of explicitly required technical skills"],
  "preferred_skills": ["list of nice-to-have/preferred skills"],
  "frameworks": ["specific frameworks mentioned (React, Django, Spring, etc.)"],
  "technologies": ["specific technologies mentioned (Docker, AWS, PostgreSQL, etc.)"],
  "responsibilities": ["list of key responsibilities"],
  "qualifications": ["list of qualification requirements"],
  "education_requirements": ["degree requirements mentioned"],
  "soft_skills": ["communication, leadership, teamwork, etc."],
  "domain_knowledge": ["specific domain/industry knowledge required"],
  "experience_years": "extracted experience requirement as string (e.g. '3+ years') or null",
  "top_ats_keywords": [
    {{"keyword": "most important keyword", "importance": "critical", "category": "technical/soft/domain"}},
    {{"keyword": "second keyword", "importance": "high", "category": "technical"}},
    {{"keyword": "third keyword", "importance": "high", "category": "technical"}},
    {{"keyword": "fourth keyword", "importance": "medium", "category": "technical"}},
    {{"keyword": "fifth keyword", "importance": "medium", "category": "domain"}}
  ],
  "candidate_archetype": {{
    "seniority_level": "junior/mid/senior/staff/principal",
    "role_type": "e.g. Full Stack Developer, ML Engineer, etc.",
    "ideal_background": "brief description of ideal candidate background"
  }},
  "hiring_intent": {{
    "urgency": "high/medium/low",
    "team_growth": true/false,
    "replacement": true/false,
    "signals": ["list of signals that indicate urgency or intent"]
  }},
  "hidden_expectations": ["implicit expectations not explicitly stated but implied by the JD"]
}}

Rules:
1. Extract ONLY what is mentioned or strongly implied in the JD
2. Do NOT invent skills or requirements not present in the text
3. Rank top_ats_keywords by importance for ATS matching (max 15 keywords)
4. hidden_expectations should capture implicit requirements (e.g., if they mention 'fast-paced environment', the hidden expectation is 'ability to handle ambiguity and context-switch')
5. Return ONLY the JSON object, no other text
"""


def parse_jd_with_ai(jd_text: str) -> dict:
    """
    Parse a job description using AI to extract structured data.

    Returns:
        dict matching the JDJSON schema
    """
    try:
        ai = get_ai_provider()
        prompt = JD_PARSE_PROMPT.format(jd_text=jd_text[:8000])  # Limit input size
        result = ai.generate_json(prompt, max_tokens=4096)

        # Validate and ensure all expected keys exist
        return _validate_jd_result(result, jd_text)

    except Exception as e:
        logger.warning(f"AI JD parsing failed, falling back to regex: {e}")
        return parse_jd_with_regex(jd_text)


def parse_jd_with_regex(jd_text: str) -> dict:
    """
    Fallback: Parse JD using regex and taxonomy matching.
    Less accurate than AI but works without API keys.
    """
    # Extract skills using existing taxonomy matcher
    skills_list, skills_categorized = extract_skills(jd_text)

    # Extract years of experience
    exp_match = re.search(r'(\d+)\+?\s*(?:years?|yrs?)\s+(?:of\s+)?experience', jd_text, re.IGNORECASE)
    experience_years = exp_match.group(0).strip() if exp_match else None

    # Extract education
    edu_patterns = [
        r"(?:Bachelor'?s?|BS|B\.S\.|B\.A\.|BA)\s+(?:degree\s+)?(?:in\s+\w+(?:\s+\w+)*)?",
        r"(?:Master'?s?|MS|M\.S\.|M\.A\.|MA|MBA)\s+(?:degree\s+)?(?:in\s+\w+(?:\s+\w+)*)?",
        r"(?:Ph\.?D\.?|Doctorate)\s*(?:in\s+\w+(?:\s+\w+)*)?",
    ]
    education_reqs = []
    for pattern in edu_patterns:
        matches = re.findall(pattern, jd_text, re.IGNORECASE)
        education_reqs.extend(matches)

    # Basic keyword ranking
    top_keywords = [
        {"keyword": skill, "importance": "high" if i < 5 else "medium", "category": "technical"}
        for i, skill in enumerate(skills_list[:15])
    ]

    return _validate_jd_result({
        "title": _extract_title(jd_text),
        "company": _extract_company(jd_text),
        "required_skills": skills_list[:20],
        "preferred_skills": [],
        "frameworks": [s for s in skills_list if s.lower() in _FRAMEWORK_SET],
        "technologies": [s for s in skills_list if s.lower() in _TECH_SET],
        "responsibilities": _extract_section(jd_text, "responsibilities"),
        "qualifications": _extract_section(jd_text, "qualifications|requirements"),
        "education_requirements": education_reqs,
        "soft_skills": _extract_soft_skills(jd_text),
        "domain_knowledge": [],
        "experience_years": experience_years,
        "top_ats_keywords": top_keywords,
        "candidate_archetype": {
            "seniority_level": _detect_seniority(jd_text),
            "role_type": _extract_title(jd_text) or "Unknown",
            "ideal_background": "",
        },
        "hiring_intent": {
            "urgency": "medium",
            "team_growth": False,
            "replacement": False,
            "signals": [],
        },
        "hidden_expectations": [],
    }, jd_text)


def _validate_jd_result(result: dict, jd_text: str) -> dict:
    """Ensure all required keys exist with correct types."""
    defaults = {
        "title": None,
        "company": None,
        "required_skills": [],
        "preferred_skills": [],
        "frameworks": [],
        "technologies": [],
        "responsibilities": [],
        "qualifications": [],
        "education_requirements": [],
        "soft_skills": [],
        "domain_knowledge": [],
        "experience_years": None,
        "top_ats_keywords": [],
        "candidate_archetype": {"seniority_level": "mid", "role_type": "", "ideal_background": ""},
        "hiring_intent": {"urgency": "medium", "team_growth": False, "replacement": False, "signals": []},
        "hidden_expectations": [],
    }

    # Add raw text
    validated = {"raw_text": jd_text}

    for key, default in defaults.items():
        value = result.get(key)
        if value is None:
            validated[key] = default
        elif isinstance(default, list) and not isinstance(value, list):
            validated[key] = [value] if value else default
        elif isinstance(default, dict) and not isinstance(value, dict):
            validated[key] = default
        else:
            validated[key] = value

    return validated


# ── Regex Helpers ─────────────────────────────────────────

def _extract_title(text: str) -> Optional[str]:
    """Extract job title from first few lines."""
    lines = text.strip().split('\n')
    for line in lines[:5]:
        line = line.strip()
        if len(line) > 5 and len(line) < 100 and not line.startswith('http'):
            # Likely a title if it's a short, non-URL line
            cleaned = re.sub(r'^(job\s*title|position|role)\s*[:|-]\s*', '', line, flags=re.IGNORECASE)
            if cleaned:
                return cleaned.strip()
    return None


def _extract_company(text: str) -> Optional[str]:
    """Extract company name."""
    match = re.search(r'(?:company|at|@)\s*[:|-]?\s*([A-Z][A-Za-z0-9\s&.]+)', text)
    return match.group(1).strip() if match else None


def _extract_section(text: str, header_pattern: str) -> list:
    """Extract bullet points from a section."""
    pattern = rf'(?:{header_pattern})\s*[:|-]?\s*\n((?:[\s]*[-•*]\s*.+\n?)+)'
    match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
    if match:
        bullets = re.findall(r'[-•*]\s*(.+)', match.group(1))
        return [b.strip() for b in bullets if b.strip()]
    return []


def _detect_seniority(text: str) -> str:
    """Detect seniority level from JD text."""
    text_lower = text.lower()
    if any(w in text_lower for w in ['principal', 'staff', 'distinguished']):
        return 'staff'
    if any(w in text_lower for w in ['senior', 'sr.', 'sr ', 'lead']):
        return 'senior'
    if any(w in text_lower for w in ['junior', 'jr.', 'jr ', 'entry', 'intern']):
        return 'junior'
    return 'mid'


def _extract_soft_skills(text: str) -> list:
    """Extract soft skills from text."""
    soft_skills_keywords = [
        'communication', 'teamwork', 'leadership', 'problem solving',
        'problem-solving', 'critical thinking', 'time management',
        'collaboration', 'adaptability', 'creativity', 'attention to detail',
        'mentoring', 'presentation', 'stakeholder management',
        'cross-functional', 'self-motivated', 'proactive', 'analytical',
    ]
    found = []
    text_lower = text.lower()
    for skill in soft_skills_keywords:
        if skill in text_lower:
            found.append(skill.title())
    return found


# Known frameworks and technologies for regex fallback
_FRAMEWORK_SET = {
    'react', 'angular', 'vue', 'svelte', 'next.js', 'nuxt', 'django',
    'flask', 'fastapi', 'spring', 'express', 'nestjs', 'rails',
    'laravel', '.net', 'pytorch', 'tensorflow', 'keras', 'scikit-learn',
    'pandas', 'numpy', 'streamlit', 'gradio', 'langchain',
}

_TECH_SET = {
    'docker', 'kubernetes', 'aws', 'gcp', 'azure', 'terraform',
    'postgresql', 'mysql', 'mongodb', 'redis', 'elasticsearch',
    'kafka', 'rabbitmq', 'nginx', 'jenkins', 'github actions',
    'gitlab ci', 'prometheus', 'grafana', 'datadog', 'sentry',
    'linux', 'git', 'ci/cd', 'graphql', 'rest', 'grpc',
}
