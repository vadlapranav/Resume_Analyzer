"""
Duplicate Keyword Checker
==========================
Detects ATS anti-patterns in resume text:
  - Keyword stuffing (same keyword 4+ times)
  - Phrase repetition (identical bullet openings / repeated phrases)
  - Variant duplication (e.g., "JavaScript" + "JS" + "Javascript")
  - Section redundancy (same achievement described in multiple sections)

Returns a DuplicateReport with findings categorized by severity
(warning / critical) and actionable recommendations.
"""

import re
import logging
from collections import Counter
from typing import Optional

logger = logging.getLogger(__name__)

# ── Known abbreviation/variant mappings ─────────────────
VARIANT_GROUPS = [
    {"javascript", "js", "ecmascript"},
    {"typescript", "ts"},
    {"python", "py"},
    {"react", "reactjs", "react.js"},
    {"angular", "angularjs", "angular.js"},
    {"vue", "vuejs", "vue.js"},
    {"node", "nodejs", "node.js"},
    {"express", "expressjs", "express.js"},
    {"next", "nextjs", "next.js"},
    {"nuxt", "nuxtjs", "nuxt.js"},
    {"mongodb", "mongo"},
    {"postgresql", "postgres", "psql"},
    {"kubernetes", "k8s"},
    {"amazon web services", "aws"},
    {"google cloud platform", "gcp"},
    {"microsoft azure", "azure"},
    {"machine learning", "ml"},
    {"artificial intelligence", "ai"},
    {"natural language processing", "nlp"},
    {"continuous integration", "ci"},
    {"continuous deployment", "cd"},
    {"ci/cd", "cicd", "ci cd"},
    {"docker", "containerization"},
    {"rest", "restful", "rest api", "restful api"},
    {"graphql", "graph ql"},
    {"html", "html5"},
    {"css", "css3"},
    {"sass", "scss"},
    {"tailwind", "tailwindcss", "tailwind css"},
]


def check_duplicates(
    resume_text: str,
    resume_skills: list,
    resume_data: dict = None,
) -> dict:
    """
    Comprehensive duplicate and redundancy analysis.

    Args:
        resume_text: Full raw resume text
        resume_skills: Extracted skills list
        resume_data: Parsed resume data (for section-level analysis)

    Returns:
        DuplicateReport dict with issues and summary
    """
    issues = []

    # 1. Keyword stuffing detection
    stuffing_issues = _detect_keyword_stuffing(resume_text, resume_skills)
    issues.extend(stuffing_issues)

    # 2. Phrase repetition detection
    phrase_issues = _detect_phrase_repetition(resume_text)
    issues.extend(phrase_issues)

    # 3. Variant duplication detection
    variant_issues = _detect_variant_duplication(resume_text, resume_skills)
    issues.extend(variant_issues)

    # 4. Section redundancy detection
    if resume_data:
        redundancy_issues = _detect_section_redundancy(resume_data)
        issues.extend(redundancy_issues)

    # Sort by severity (critical first)
    severity_order = {"critical": 0, "warning": 1, "info": 2}
    issues.sort(key=lambda x: severity_order.get(x.get("severity", "info"), 2))

    # Build summary
    critical_count = sum(1 for i in issues if i["severity"] == "critical")
    warning_count = sum(1 for i in issues if i["severity"] == "warning")

    return {
        "issues": issues,
        "summary": {
            "total_issues": len(issues),
            "critical_count": critical_count,
            "warning_count": warning_count,
            "has_keyword_stuffing": any(
                i["issue_type"] == "keyword_stuffing" for i in issues
            ),
            "has_phrase_repetition": any(
                i["issue_type"] == "phrase_repetition" for i in issues
            ),
            "has_variant_duplication": any(
                i["issue_type"] == "variant_duplication" for i in issues
            ),
            "has_section_redundancy": any(
                i["issue_type"] == "section_redundancy" for i in issues
            ),
        },
    }


# ── Detectors ────────────────────────────────────────────


def _detect_keyword_stuffing(resume_text: str, skills: list) -> list:
    """
    Detect keywords that appear an excessive number of times.
    Threshold: 4+ occurrences for short keywords, 3+ for phrases.
    """
    issues = []
    text_lower = resume_text.lower()

    # Check each skill for excessive frequency
    for skill in skills:
        skill_lower = skill.lower()

        # Word-boundary matching
        if len(skill) <= 2:
            pattern = r'(?<![a-zA-Z])' + re.escape(skill_lower) + r'(?![a-zA-Z])'
        else:
            pattern = r'\b' + re.escape(skill_lower) + r'\b'

        count = len(re.findall(pattern, text_lower, re.IGNORECASE))

        # Thresholds based on keyword type
        threshold = 4 if len(skill.split()) == 1 else 3

        if count >= threshold + 2:
            # Critical: very excessive
            issues.append({
                "issue_type": "keyword_stuffing",
                "severity": "critical",
                "keyword": skill,
                "occurrences": count,
                "threshold": threshold,
                "recommendation": (
                    f"'{skill}' appears {count} times — ATS systems flag this as "
                    f"keyword stuffing. Reduce to {threshold - 1}–{threshold} "
                    f"natural mentions. Use variations or context instead."
                ),
            })
        elif count >= threshold:
            # Warning: borderline
            issues.append({
                "issue_type": "keyword_stuffing",
                "severity": "warning",
                "keyword": skill,
                "occurrences": count,
                "threshold": threshold,
                "recommendation": (
                    f"'{skill}' appears {count} times — approaching the stuffing "
                    f"threshold. Consider reducing to {threshold - 1} occurrences "
                    f"and using the term more naturally."
                ),
            })

    return issues


def _detect_phrase_repetition(resume_text: str) -> list:
    """
    Detect repeated phrases and identical bullet-point openings.
    Checks for:
      - Identical or near-identical bullet points
      - Repeated opening verb patterns (e.g., "Developed and implemented..." x3)
    """
    issues = []

    # Split text into bullet-like lines
    lines = []
    for line in resume_text.split("\n"):
        line = line.strip()
        # Match bullet-like patterns
        cleaned = re.sub(r'^[\s•\-\*\u2022\u2023\u25E6\u2043\u2219]+', '', line).strip()
        if cleaned and len(cleaned) > 15:
            lines.append(cleaned)

    # 1. Check for duplicate lines (exact or near-exact)
    line_lower_map = {}
    for line in lines:
        normalized = re.sub(r'\s+', ' ', line.lower().strip())
        if normalized in line_lower_map:
            line_lower_map[normalized].append(line)
        else:
            line_lower_map[normalized] = [line]

    for normalized, occurrences in line_lower_map.items():
        if len(occurrences) >= 2:
            issues.append({
                "issue_type": "phrase_repetition",
                "severity": "critical",
                "keyword": occurrences[0][:80] + ("..." if len(occurrences[0]) > 80 else ""),
                "occurrences": len(occurrences),
                "threshold": 1,
                "recommendation": (
                    f"This phrase appears {len(occurrences)} times verbatim. "
                    f"Remove duplicates — each bullet should describe a unique achievement."
                ),
            })

    # 2. Check for repeated opening patterns (first 3-4 words)
    opening_counter = Counter()
    for line in lines:
        words = line.split()[:4]
        if len(words) >= 3:
            opening = " ".join(words).lower()
            opening_counter[opening] += 1

    for opening, count in opening_counter.items():
        if count >= 3:
            issues.append({
                "issue_type": "phrase_repetition",
                "severity": "warning",
                "keyword": opening.title(),
                "occurrences": count,
                "threshold": 2,
                "recommendation": (
                    f"'{opening.title()}...' used to start {count} bullet points. "
                    f"Vary your action verbs to keep each bullet engaging."
                ),
            })

    return issues


def _detect_variant_duplication(resume_text: str, skills: list) -> list:
    """
    Detect when multiple variants of the same technology are listed.
    E.g., both "JavaScript" and "JS" in the skills section wastes space.
    """
    issues = []
    text_lower = resume_text.lower()
    skills_lower = {s.lower() for s in skills}

    for group in VARIANT_GROUPS:
        found_variants = []
        for variant in group:
            # Check in skills list
            if variant in skills_lower:
                found_variants.append(variant)
            # Also check in text with word boundaries
            elif len(variant) > 2:
                pattern = r'\b' + re.escape(variant) + r'\b'
                if re.search(pattern, text_lower):
                    found_variants.append(variant)

        if len(found_variants) >= 2:
            # Pick the longest variant as the recommended one
            recommended = max(found_variants, key=len)
            others = [v for v in found_variants if v != recommended]

            issues.append({
                "issue_type": "variant_duplication",
                "severity": "warning",
                "keyword": ", ".join(found_variants),
                "occurrences": len(found_variants),
                "threshold": 1,
                "recommendation": (
                    f"Multiple variants found: {', '.join(found_variants)}. "
                    f"Use '{recommended}' consistently to avoid wasting space "
                    f"and confusing ATS parsers. Remove: {', '.join(others)}"
                ),
            })

    return issues


def _detect_section_redundancy(resume_data: dict) -> list:
    """
    Detect when the same achievement or description appears in
    multiple resume sections (e.g., same project described in
    both Experience and Projects).
    """
    issues = []

    # Gather all descriptive text blocks by section
    sections = {}

    # Experience descriptions
    for i, exp in enumerate(resume_data.get("experience", [])):
        desc = exp.get("description", "")
        if isinstance(desc, list):
            desc = " ".join(desc)
        bullets = exp.get("bullet_points", [])
        text = desc + " " + " ".join(bullets) if bullets else desc
        if text.strip():
            sections[f"experience_{i}"] = text.strip()

    # Project descriptions
    for i, proj in enumerate(resume_data.get("projects", [])):
        desc = proj.get("description", "")
        if isinstance(desc, list):
            desc = " ".join(desc)
        if desc.strip():
            sections[f"project_{i}"] = desc.strip()

    # Summary
    summary = resume_data.get("summary", "")
    if summary:
        sections["summary"] = summary

    # Compare section pairs for high overlap
    section_keys = list(sections.keys())
    for i in range(len(section_keys)):
        for j in range(i + 1, len(section_keys)):
            key_a = section_keys[i]
            key_b = section_keys[j]
            text_a = sections[key_a].lower()
            text_b = sections[key_b].lower()

            # Skip very short sections
            if len(text_a) < 50 or len(text_b) < 50:
                continue

            # Calculate word overlap
            words_a = set(text_a.split())
            words_b = set(text_b.split())

            # Remove common stop words
            stop_words = {
                "the", "a", "an", "and", "or", "but", "in", "on", "at",
                "to", "for", "of", "with", "by", "is", "was", "are",
                "were", "be", "been", "being", "have", "has", "had",
                "do", "does", "did", "will", "would", "could", "should",
                "may", "might", "can", "shall", "this", "that", "these",
                "those", "i", "we", "they", "it", "from", "as", "not",
            }
            words_a -= stop_words
            words_b -= stop_words

            if not words_a or not words_b:
                continue

            overlap = len(words_a & words_b)
            smaller = min(len(words_a), len(words_b))
            overlap_ratio = overlap / smaller if smaller > 0 else 0

            if overlap_ratio > 0.6:
                severity = "critical" if overlap_ratio > 0.8 else "warning"
                issues.append({
                    "issue_type": "section_redundancy",
                    "severity": severity,
                    "keyword": f"{key_a} ↔ {key_b}",
                    "occurrences": round(overlap_ratio * 100),
                    "threshold": 60,
                    "recommendation": (
                        f"{key_a.replace('_', ' ').title()} and "
                        f"{key_b.replace('_', ' ').title()} share "
                        f"{round(overlap_ratio * 100)}% content overlap. "
                        f"Differentiate these sections — highlight different "
                        f"aspects, metrics, or responsibilities in each."
                    ),
                })

    return issues
