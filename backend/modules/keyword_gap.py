"""
Keyword Gap Engine (Enhanced)
==============================
Compares resume keywords against JD keywords to identify:
  - Matched keywords (present and well-placed)
  - Missing keywords (absent from resume)
  - Weak keywords (present but underrepresented)
  - Overused keywords (excessive repetition)
  - Missing technologies and domains
  - Impact-ranked recommendations

Each finding includes actionable recommendations ranked by
estimated ATS score impact.
"""

import re
import logging
from typing import Optional
from collections import Counter

from backend.modules.embedding_engine import get_embeddings_batch, cosine_similarity

logger = logging.getLogger(__name__)

# Similarity threshold for fuzzy skill matching
FUZZY_THRESHOLD = 0.75


def analyze_keyword_gaps(
    resume_text: str,
    resume_skills: list,
    jd_data: dict,
) -> dict:
    """
    Comprehensive keyword gap analysis.

    Returns:
        KeywordGapReport with matched, missing, weak, overused keywords,
        missing technologies/domains, and impact-ranked actions.
    """
    # Build JD keyword sets
    jd_required = jd_data.get("required_skills", [])
    jd_preferred = jd_data.get("preferred_skills", [])
    jd_frameworks = jd_data.get("frameworks", [])
    jd_technologies = jd_data.get("technologies", [])
    jd_domain = jd_data.get("domain_knowledge", [])

    all_jd_keywords = list(dict.fromkeys(
        jd_required + jd_preferred + jd_frameworks + jd_technologies
    ))

    # Count keyword frequencies in resume
    resume_lower = resume_text.lower()
    resume_freq = _count_keyword_frequency(resume_lower, all_jd_keywords)

    # Count keyword frequencies in JD
    jd_text = jd_data.get("raw_text", "")
    jd_freq = _count_keyword_frequency(jd_text.lower(), all_jd_keywords)

    # Categorize keywords
    matched = []
    missing = []
    weak = []
    overused = []

    resume_skills_lower = {s.lower() for s in resume_skills}

    for kw in all_jd_keywords:
        kw_lower = kw.lower()
        r_count = resume_freq.get(kw_lower, 0)
        j_count = jd_freq.get(kw_lower, 0)

        if r_count == 0 and kw_lower not in resume_skills_lower:
            # Check for partial matches in skills
            partial = any(kw_lower in s or s in kw_lower for s in resume_skills_lower)
            if not partial:
                missing.append({
                    "keyword": kw,
                    "importance": "critical" if kw in jd_required else "medium",
                    "impact_score": _estimate_impact(kw, jd_data),
                    "recommendation": f"Add '{kw}' to relevant experience or skills section",
                })
            else:
                weak.append({
                    "keyword": kw,
                    "frequency_resume": r_count,
                    "frequency_jd": j_count,
                    "recommendation": f"'{kw}' partially matched — use exact term for ATS compatibility",
                })
        elif r_count == 0 and kw_lower in resume_skills_lower:
            # In skills list but not found in text body — might be listed but not elaborated
            quality = _assess_placement(kw, resume_text)
            matched.append({
                "keyword": kw,
                "frequency_resume": 1,  # At least in skills
                "frequency_jd": j_count,
                "placement_quality": quality,
            })
        elif 0 < r_count <= 1 and j_count >= 3:
            # Present but underrepresented
            weak.append({
                "keyword": kw,
                "frequency_resume": r_count,
                "frequency_jd": j_count,
                "recommendation": f"'{kw}' mentioned only {r_count}× vs {j_count}× in JD — expand with specific use cases",
            })
        elif r_count > j_count * 3 and r_count > 5:
            # Overused — potential keyword stuffing
            overused.append({
                "keyword": kw,
                "frequency_resume": r_count,
                "frequency_jd": j_count,
                "recommendation": f"'{kw}' appears {r_count}× — ATS may flag keyword stuffing. Reduce to {j_count + 2}× max",
            })
        else:
            quality = _assess_placement(kw, resume_text)
            matched.append({
                "keyword": kw,
                "frequency_resume": r_count,
                "frequency_jd": j_count,
                "placement_quality": quality,
            })

    # Missing technologies (from JD technologies not in resume)
    missing_techs = [
        t for t in jd_technologies
        if t.lower() not in resume_lower and t.lower() not in resume_skills_lower
    ]

    # Missing domains
    missing_domains = [
        d for d in jd_domain
        if d.lower() not in resume_lower
    ]

    # Sort missing by impact score
    missing.sort(key=lambda x: x.get("impact_score", 0), reverse=True)

    # Generate impact-ranked actions
    actions = _generate_ranked_actions(missing, weak, overused)

    return {
        "matched_keywords": matched,
        "missing_keywords": missing,
        "weak_keywords": weak,
        "overused_keywords": overused,
        "missing_technologies": missing_techs,
        "missing_domains": missing_domains,
        "impact_ranked_actions": actions,
        "summary": {
            "total_jd_keywords": len(all_jd_keywords),
            "matched_count": len(matched),
            "missing_count": len(missing),
            "weak_count": len(weak),
            "overused_count": len(overused),
            "coverage_percentage": round(
                len(matched) / max(len(all_jd_keywords), 1) * 100, 1
            ),
        },
    }


def _count_keyword_frequency(text: str, keywords: list) -> dict:
    """Count how many times each keyword appears in text."""
    freq = {}
    for kw in keywords:
        kw_lower = kw.lower()
        # Use word boundary matching
        if len(kw) <= 2:
            pattern = r'(?<![a-zA-Z])' + re.escape(kw_lower) + r'(?![a-zA-Z])'
        else:
            pattern = r'\b' + re.escape(kw_lower) + r'\b'
        count = len(re.findall(pattern, text, re.IGNORECASE))
        freq[kw_lower] = count
    return freq


def _assess_placement(keyword: str, resume_text: str) -> str:
    """Assess where a keyword is placed in the resume."""
    text = resume_text.lower()
    kw = keyword.lower()

    # Check if in first 20% of resume (above the fold)
    first_fifth = text[:len(text) // 5]
    if kw in first_fifth:
        return "high"

    # Check if in first half
    first_half = text[:len(text) // 2]
    if kw in first_half:
        return "medium"

    return "low"


def _estimate_impact(keyword: str, jd_data: dict) -> float:
    """Estimate the ATS score impact of adding a missing keyword."""
    # Higher impact for required skills
    if keyword in jd_data.get("required_skills", []):
        base_impact = 0.9
    elif keyword in jd_data.get("frameworks", []):
        base_impact = 0.85
    elif keyword in jd_data.get("technologies", []):
        base_impact = 0.8
    elif keyword in jd_data.get("preferred_skills", []):
        base_impact = 0.6
    else:
        base_impact = 0.5

    # Check if it's in top_ats_keywords
    for ats_kw in jd_data.get("top_ats_keywords", []):
        if isinstance(ats_kw, dict) and ats_kw.get("keyword", "").lower() == keyword.lower():
            importance = ats_kw.get("importance", "medium")
            if importance == "critical":
                base_impact = min(base_impact + 0.1, 1.0)
            elif importance == "high":
                base_impact = min(base_impact + 0.05, 1.0)

    return round(base_impact, 2)


def _generate_ranked_actions(missing: list, weak: list, overused: list) -> list:
    """Generate impact-ranked actions combining all gap types."""
    actions = []
    rank = 1

    # Missing keywords (highest impact)
    for item in missing[:5]:
        actions.append({
            "rank": rank,
            "action": f"Add '{item['keyword']}' — {item.get('recommendation', '')}",
            "type": "missing",
            "estimated_score_boost": round(item.get("impact_score", 0.5) * 5, 1),
        })
        rank += 1

    # Weak keywords
    for item in weak[:3]:
        actions.append({
            "rank": rank,
            "action": f"Strengthen '{item['keyword']}' — {item.get('recommendation', '')}",
            "type": "weak",
            "estimated_score_boost": round(2.0, 1),
        })
        rank += 1

    # Overused keywords
    for item in overused[:2]:
        actions.append({
            "rank": rank,
            "action": f"Reduce '{item['keyword']}' usage — {item.get('recommendation', '')}",
            "type": "overused",
            "estimated_score_boost": round(1.0, 1),
        })
        rank += 1

    return actions
