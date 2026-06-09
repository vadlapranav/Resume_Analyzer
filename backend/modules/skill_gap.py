"""
Skill Gap Detector Module
==========================
Enhanced gap detection with semantic fuzzy matching.

Why fuzzy matching?
  - Resumes use many skill name variations:
    "React.js" vs "ReactJS" vs "React" — all the same skill
  - Simple string matching creates false negatives
  - SBERT embeddings can detect semantic similarity between skill names
"""

import numpy as np
from backend.modules.embedding_engine import get_embeddings_batch, cosine_similarity


# Similarity threshold for fuzzy skill matching
FUZZY_THRESHOLD = 0.75


def fuzzy_match_skills(
    resume_skills: list[str],
    jd_skills: list[str],
    threshold: float = FUZZY_THRESHOLD,
) -> dict:
    """
    Perform fuzzy matching between resume and JD skills using embeddings.
    
    This catches cases like:
      - "React.js" ≈ "ReactJS" ≈ "React"
      - "Machine Learning" ≈ "ML"
      - "Amazon Web Services" ≈ "AWS"
    
    Returns:
        {
            "matched": [exact matches],
            "missing": [truly missing skills],
            "partial_matches": [{"jd_skill": ..., "resume_skill": ..., "similarity": ...}],
        }
    """
    if not resume_skills or not jd_skills:
        return {
            "matched": [],
            "missing": jd_skills or [],
            "partial_matches": [],
        }
    
    # Exact matching first (fast path)
    resume_lower = {s.lower(): s for s in resume_skills}
    
    exact_matched = []
    remaining_jd = []
    
    for skill in jd_skills:
        if skill.lower() in resume_lower:
            exact_matched.append(skill)
        else:
            remaining_jd.append(skill)
    
    if not remaining_jd:
        return {
            "matched": exact_matched,
            "missing": [],
            "partial_matches": [],
        }
    
    # Semantic fuzzy matching for remaining skills
    partial_matches = []
    truly_missing = []
    
    try:
        # Get embeddings for remaining JD skills and all resume skills
        jd_embeddings = get_embeddings_batch(remaining_jd)
        resume_embeddings = get_embeddings_batch(resume_skills)
        
        # Compute similarity matrix
        similarity_matrix = np.dot(jd_embeddings, resume_embeddings.T)
        
        for i, jd_skill in enumerate(remaining_jd):
            best_idx = np.argmax(similarity_matrix[i])
            best_score = float(similarity_matrix[i][best_idx])
            
            if best_score >= threshold:
                partial_matches.append({
                    "jd_skill": jd_skill,
                    "resume_skill": resume_skills[best_idx],
                    "similarity": round(best_score, 3),
                })
            else:
                truly_missing.append(jd_skill)
    
    except Exception:
        # If embedding fails, treat all remaining as missing
        truly_missing = remaining_jd
    
    return {
        "matched": exact_matched,
        "missing": truly_missing,
        "partial_matches": partial_matches,
    }


def detect_gaps(resume_skills: list[str], jd_skills: list[str]) -> dict:
    """
    Full skill gap detection with fuzzy matching.
    
    Returns a comprehensive gap analysis:
      - matched_skills: Skills found in both
      - missing_skills: Skills truly absent from resume
      - partial_matches: Skills with similar (but not exact) counterparts
      - match_percentage: Overall coverage
      - gap_severity: low/medium/high/critical
    """
    result = fuzzy_match_skills(resume_skills, jd_skills)
    
    total_jd = len(jd_skills)
    total_covered = len(result["matched"]) + len(result["partial_matches"])
    match_pct = round((total_covered / max(total_jd, 1)) * 100, 1)
    
    if match_pct >= 80:
        severity = "low"
    elif match_pct >= 60:
        severity = "medium"
    elif match_pct >= 40:
        severity = "high"
    else:
        severity = "critical"
    
    return {
        "matched_skills": result["matched"],
        "missing_skills": result["missing"],
        "partial_matches": result["partial_matches"],
        "match_percentage": match_pct,
        "gap_severity": severity,
    }
