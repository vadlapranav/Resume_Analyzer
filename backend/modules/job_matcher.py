"""
Job Matcher Module
==================
Computes resume ↔ job description similarity using hybrid scoring:
  1. Semantic score (SBERT cosine similarity) — catches synonyms & intent
  2. Keyword score (Jaccard overlap of extracted skills) — catches exact ATS keywords
  3. ATS score (weighted combination) — realistic hiring system simulation

Why hybrid scoring?
  - Pure semantic similarity misses that ATS systems do keyword matching
  - Pure keyword matching misses synonyms ("ML" ≈ "machine learning")
  - Combining both gives candidates actionable, realistic scores
"""

import numpy as np
from backend.modules.embedding_engine import get_embedding, cosine_similarity
from backend.config import SEMANTIC_WEIGHT, KEYWORD_WEIGHT


def compute_semantic_score(resume_text: str, jd_text: str) -> float:
    """
    Compute semantic similarity between resume and JD using SBERT.
    
    Returns:
        Score from 0 to 100 (percentage)
    """
    resume_emb = get_embedding(resume_text)
    jd_emb = get_embedding(jd_text)
    
    similarity = cosine_similarity(resume_emb, jd_emb)
    # Convert from [-1, 1] range to [0, 100] percentage
    score = max(0, similarity) * 100
    return round(score, 2)


def compute_keyword_score(resume_skills: list[str], jd_skills: list[str]) -> float:
    """
    Compute skill keyword overlap using Jaccard-like scoring.
    
    Strategy: What percentage of JD-required skills are in the resume?
    This is a recall-oriented metric (from the JD's perspective).
    
    Returns:
        Score from 0 to 100
    """
    if not jd_skills:
        return 0.0
    
    resume_set = {s.lower() for s in resume_skills}
    jd_set = {s.lower() for s in jd_skills}
    
    matched = resume_set & jd_set
    score = (len(matched) / len(jd_set)) * 100
    return round(score, 2)


def compute_ats_score(semantic_score: float, keyword_score: float) -> float:
    """
    Compute weighted ATS compatibility score.
    
    Formula: ATS = 0.60 * semantic + 0.40 * keyword
    
    Why 60/40?
      - Modern ATS systems use both semantic and keyword matching
      - Semantic gets higher weight because it better captures overall fit
      - Keyword weight ensures critical skills aren't missed
    """
    score = (SEMANTIC_WEIGHT * semantic_score) + (KEYWORD_WEIGHT * keyword_score)
    return round(score, 2)


def find_matched_skills(resume_skills: list[str], jd_skills: list[str]) -> list[str]:
    """Find skills that appear in both resume and JD."""
    resume_set = {s.lower() for s in resume_skills}
    matched = [skill for skill in jd_skills if skill.lower() in resume_set]
    return matched


def find_missing_skills(resume_skills: list[str], jd_skills: list[str]) -> list[str]:
    """Find JD-required skills that are missing from the resume."""
    resume_set = {s.lower() for s in resume_skills}
    missing = [skill for skill in jd_skills if skill.lower() not in resume_set]
    return missing


def full_match_analysis(
    resume_text: str,
    jd_text: str,
    resume_skills: list[str],
    jd_skills: list[str],
) -> dict:
    """
    Run the complete match pipeline:
      1. Semantic similarity (SBERT)
      2. Keyword overlap
      3. ATS score
      4. Skill gap identification
    
    Returns:
        dict matching the MatchResult schema
    """
    semantic = compute_semantic_score(resume_text, jd_text)
    keyword = compute_keyword_score(resume_skills, jd_skills)
    ats = compute_ats_score(semantic, keyword)
    
    matched = find_matched_skills(resume_skills, jd_skills)
    missing = find_missing_skills(resume_skills, jd_skills)
    
    # Calculate match percentage
    match_pct = round((len(matched) / max(len(jd_skills), 1)) * 100, 1)
    
    # Determine gap severity
    if match_pct >= 80:
        severity = "low"
    elif match_pct >= 60:
        severity = "medium"
    elif match_pct >= 40:
        severity = "high"
    else:
        severity = "critical"
    
    # Generate basic recommendations
    recommendations = _generate_recommendations(missing, severity, ats)
    
    return {
        "semantic_score": semantic,
        "keyword_score": keyword,
        "ats_score": ats,
        "skill_gap": {
            "matched_skills": matched,
            "missing_skills": missing,
            "partial_matches": [],  # Will be enhanced with fuzzy matching in skill_gap.py
            "match_percentage": match_pct,
            "gap_severity": severity,
        },
        "recommendations": recommendations,
    }


def _generate_recommendations(missing_skills: list[str], severity: str, ats_score: float) -> list[str]:
    """Generate actionable recommendations based on gap analysis."""
    recommendations = []
    
    if ats_score < 50:
        recommendations.append(
            "⚠️ Your ATS score is below 50%. Consider tailoring your resume specifically for this role."
        )
    
    if severity in ("high", "critical"):
        recommendations.append(
            f"🔴 You're missing {len(missing_skills)} key skills. Focus on acquiring the top 3-5 most critical ones."
        )
    
    if missing_skills:
        top_missing = missing_skills[:5]
        recommendations.append(
            f"📚 Priority skills to learn: {', '.join(top_missing)}"
        )
    
    if ats_score >= 70:
        recommendations.append(
            "✅ Good match! Make sure these matching skills are prominently featured in your resume."
        )
    
    if not recommendations:
        recommendations.append("🎯 Strong match! Your resume aligns well with this position.")
    
    return recommendations
