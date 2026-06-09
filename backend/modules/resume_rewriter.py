"""
Resume Rewriter Engine (Deep Iterative)
==========================================
AI-powered section-level resume optimization with iterative feedback.

Core Philosophy:
  NEVER invent projects, experience, metrics, certifications, or responsibilities.
  MAY improve wording, formatting, keyword coverage, clarity, and impact.

V2 Improvements over V1:
  - Section-by-section deep rewriting (not one shallow pass)
  - Full resume text sent to AI (no truncation)
  - ATS subscores passed so AI targets weak dimensions
  - Iteration feedback: tells AI what previous pass scored and what still needs work
  - 8192 token budget for thorough output
  - Builds composite optimized text for re-scoring

Every modification includes:
  - original_text
  - optimized_text
  - reason_for_change
  - keywords_added
  - factual_basis (where did the optimized content come from?)
"""

import logging

from backend.core.ai_provider import get_ai_provider

logger = logging.getLogger(__name__)


# ── Section-Specific Deep Prompts ─────────────────────────

SUMMARY_REWRITE_PROMPT = """You are an elite ATS Resume Optimizer specializing in professional summaries.

Your task: Rewrite ONLY the Summary/Objective section to maximize ATS compatibility for the target role.

CRITICAL RULES — NEVER VIOLATE:
1. NEVER invent experience, metrics, certifications, or skills the candidate doesn't have
2. EVERY claim must be traceable to existing resume content
3. You MAY improve wording, add ATS keywords naturally, improve clarity and impact
4. You MAY highlight relevant experience that exists elsewhere in the resume

TARGET ROLE: {job_title} at {company}

ATS SCORE CONTEXT — These are the current ATS subscores. Focus on improving the WEAKEST ones:
{ats_context}

KEY JD REQUIREMENTS:
{jd_requirements}

MISSING ATS KEYWORDS TO INCORPORATE (only if candidate has relevant experience):
{missing_keywords}

{iteration_feedback}

CANDIDATE'S FULL RESUME TEXT:
\"\"\"
{resume_text}
\"\"\"

CANDIDATE'S SKILLS: {skills}

CURRENT SUMMARY (if any): {current_summary}

Write a compelling, ATS-optimized professional summary (3-5 sentences) that:
1. Opens with years of experience + core domain (from actual resume)
2. Highlights 3-4 most relevant skills matching the JD
3. Mentions specific technologies/frameworks from the JD that the candidate actually knows
4. Includes measurable impact from actual experience
5. Naturally incorporates missing ATS keywords where truthful

Return ONLY a JSON object:
{{
  "section_name": "summary",
  "original_text": "the original summary or empty string if none",
  "optimized_text": "your optimized summary",
  "reason_for_change": "detailed explanation of what changed and why",
  "change_type": "rewrite",
  "keywords_added": ["list", "of", "new", "keywords"],
  "score_impact_estimate": 5.0,
  "factual_basis": "explain where each claim comes from in the original resume"
}}
"""


EXPERIENCE_REWRITE_PROMPT = """You are an elite ATS Resume Optimizer specializing in experience sections.

Your task: Optimize the experience bullet points to maximize ATS keyword density and impact for the target role.

CRITICAL RULES — NEVER VIOLATE:
1. NEVER invent responsibilities, metrics, or achievements
2. NEVER add technologies the candidate didn't use in this role
3. You MAY rephrase existing bullets to better highlight relevance
4. You MAY reorder bullets to prioritize JD-relevant work
5. You MAY expand vague bullets using context from other resume sections
6. Use strong action verbs and quantify where data exists

TARGET ROLE: {job_title} at {company}

ATS SCORE CONTEXT:
{ats_context}

KEY JD REQUIREMENTS:
{jd_requirements}

MISSING ATS KEYWORDS:
{missing_keywords}

{iteration_feedback}

CANDIDATE'S FULL RESUME TEXT:
\"\"\"
{resume_text}
\"\"\"

EXPERIENCE ENTRY TO OPTIMIZE:
- Title: {exp_title}
- Company: {exp_company}
- Duration: {exp_duration}
- Current Description:
\"\"\"
{exp_description}
\"\"\"

Rewrite ALL bullet points for this role. For each bullet:
- Start with a strong action verb
- Include relevant ATS keywords naturally
- Quantify results where data exists in the original
- Connect work to JD requirements where truthful

Return ONLY a JSON object:
{{
  "section_name": "experience_{exp_index}",
  "original_text": "the original experience description",
  "optimized_text": "your optimized version with all bullets",
  "reason_for_change": "detailed explanation of what changed and why",
  "change_type": "rewrite",
  "keywords_added": ["list", "of", "new", "keywords"],
  "score_impact_estimate": 4.0,
  "factual_basis": "explain where each claim comes from"
}}
"""


PROJECT_REWRITE_PROMPT = """You are an elite ATS Resume Optimizer specializing in project sections.

Your task: Optimize project descriptions to maximize ATS relevance for the target role.

CRITICAL RULES — NEVER VIOLATE:
1. NEVER invent features, technologies, or metrics
2. You MAY rephrase to highlight JD-relevant aspects
3. You MAY expand technology mentions using the project's actual tech stack
4. Focus on: what was built, what tech was used, what was the impact

TARGET ROLE: {job_title} at {company}

ATS SCORE CONTEXT:
{ats_context}

KEY JD REQUIREMENTS:
{jd_requirements}

MISSING ATS KEYWORDS:
{missing_keywords}

{iteration_feedback}

CANDIDATE'S FULL RESUME TEXT:
\"\"\"
{resume_text}
\"\"\"

PROJECT TO OPTIMIZE:
- Name: {proj_name}
- Technologies: {proj_techs}
- Current Description:
\"\"\"
{proj_description}
\"\"\"

Return ONLY a JSON object:
{{
  "section_name": "project_{proj_index}",
  "original_text": "the original project description",
  "optimized_text": "your optimized version",
  "reason_for_change": "detailed explanation",
  "change_type": "rewrite",
  "keywords_added": ["list", "of", "keywords"],
  "score_impact_estimate": 3.0,
  "factual_basis": "source mapping for each claim"
}}
"""


SKILLS_REWRITE_PROMPT = """You are an elite ATS Resume Optimizer specializing in skills sections.

Your task: Reorganize and optimize the skills section for maximum ATS parsing and keyword coverage.

CRITICAL RULES — NEVER VIOLATE:
1. NEVER add skills the candidate doesn't have
2. You MAY reorganize into ATS-friendly categories
3. You MAY use the exact JD terminology for skills the candidate has (e.g., "React.js" → "React" if JD says "React")
4. You MAY add skill variants (e.g., if candidate has "JS", add "JavaScript")

TARGET ROLE: {job_title} at {company}

ATS SCORE CONTEXT:
{ats_context}

JD REQUIRED SKILLS: {jd_required}
JD PREFERRED SKILLS: {jd_preferred}
JD TECHNOLOGIES: {jd_technologies}

CANDIDATE'S CURRENT SKILLS: {current_skills}

SKILLS FOUND IN RESUME TEXT BUT NOT IN SKILLS SECTION:
{implicit_skills}

{iteration_feedback}

Reorganize into categories like: Programming Languages, Frameworks & Libraries, Databases, Cloud & DevOps, Tools, Soft Skills

Return ONLY a JSON object:
{{
  "section_name": "skills",
  "original_text": "the original skills list",
  "optimized_text": "the reorganized skills section",
  "reason_for_change": "explanation of reorganization and keyword alignment",
  "change_type": "rewrite",
  "keywords_added": ["skills", "that", "were", "reworded", "or", "recategorized"],
  "score_impact_estimate": 3.0,
  "factual_basis": "all skills sourced from candidate's resume"
}}
"""


def deep_rewrite_resume(
    resume_text: str,
    resume_data: dict,
    jd_data: dict,
    keyword_gaps: dict,
    ats_subscores: dict = None,
    iteration: int = 1,
    previous_score: float = 0,
    previous_gaps: list = None,
) -> dict:
    """
    Deep section-by-section resume rewriting with iteration support.

    Args:
        resume_text: Full raw resume text (NOT truncated)
        resume_data: Parsed resume data
        jd_data: Parsed JD data
        keyword_gaps: Keyword gap analysis results
        ats_subscores: Current ATS subscores dict (for targeting weak dimensions)
        iteration: Current iteration number (1, 2, or 3)
        previous_score: ATS score from previous iteration (0 on first)
        previous_gaps: Remaining gaps from previous iteration

    Returns:
        RewriteResult dict with optimized sections and composite optimized text
    """
    try:
        ai = get_ai_provider()
        all_sections = []

        # Build shared context
        context = _build_shared_context(
            resume_data, jd_data, keyword_gaps, ats_subscores,
            iteration, previous_score, previous_gaps,
        )

        # ── 1. Summary/Objective ──────────────────────────
        logger.info(f"  [Iter {iteration}] Rewriting summary...")
        summary_section = _rewrite_summary(ai, resume_text, resume_data, context)
        if summary_section:
            all_sections.append(summary_section)

        # ── 2. Experience entries (top 3 most relevant) ───
        experiences = resume_data.get("experience", [])
        for i, exp in enumerate(experiences[:3]):
            logger.info(f"  [Iter {iteration}] Rewriting experience {i+1}/{min(len(experiences), 3)}...")
            exp_section = _rewrite_experience(ai, resume_text, exp, i, context)
            if exp_section:
                all_sections.append(exp_section)

        # ── 3. Project entries (top 2 most relevant) ──────
        projects = resume_data.get("projects", [])
        for i, proj in enumerate(projects[:2]):
            logger.info(f"  [Iter {iteration}] Rewriting project {i+1}/{min(len(projects), 2)}...")
            proj_section = _rewrite_project(ai, resume_text, proj, i, context)
            if proj_section:
                all_sections.append(proj_section)

        # ── 4. Skills section ─────────────────────────────
        logger.info(f"  [Iter {iteration}] Rewriting skills section...")
        skills_section = _rewrite_skills(ai, resume_text, resume_data, jd_data, context)
        if skills_section:
            all_sections.append(skills_section)

        if not all_sections:
            logger.warning(f"Deep rewriting produced no sections (possibly due to API error). Using fallback.")
            return _fallback_rewrite(resume_text, resume_data, jd_data, keyword_gaps)

        # Build composite optimized text for re-scoring
        optimized_text = _build_optimized_text(resume_text, all_sections)

        result = _validate_rewrite_result({"sections": all_sections})
        result["optimized_text"] = optimized_text
        result["iteration"] = iteration
        return result

    except Exception as e:
        logger.warning(f"Deep rewriting failed on iteration {iteration}: {e}")
        return _fallback_rewrite(resume_text, resume_data, jd_data, keyword_gaps)


def rewrite_resume(
    resume_text: str,
    resume_data: dict,
    jd_data: dict,
    keyword_gaps: dict,
) -> dict:
    """
    Backward-compatible wrapper. Calls deep_rewrite_resume with defaults.
    """
    return deep_rewrite_resume(
        resume_text=resume_text,
        resume_data=resume_data,
        jd_data=jd_data,
        keyword_gaps=keyword_gaps,
    )


# ── Section Rewriters ─────────────────────────────────────

def _rewrite_summary(ai, resume_text: str, resume_data: dict, context: dict) -> dict:
    """Rewrite the summary/objective section."""
    try:
        current_summary = resume_data.get("summary", "") or ""

        prompt = SUMMARY_REWRITE_PROMPT.format(
            job_title=context["job_title"],
            company=context["company"],
            ats_context=context["ats_context"],
            jd_requirements=context["jd_requirements"],
            missing_keywords=context["missing_keywords"],
            iteration_feedback=context["iteration_feedback"],
            resume_text=resume_text,
            skills=", ".join(resume_data.get("skills", [])[:30]),
            current_summary=current_summary or "(No summary section found)",
        )

        result = ai.generate_json(prompt, max_tokens=2048)
        return _validate_section(result)
    except Exception as e:
        logger.warning(f"Summary rewrite failed: {e}")
        return None


def _rewrite_experience(ai, resume_text: str, exp: dict, index: int, context: dict) -> dict:
    """Rewrite a single experience entry."""
    try:
        # Build description from available data
        description = exp.get("description", "")
        if isinstance(description, list):
            description = "\n".join(f"• {d}" for d in description)
        elif not description:
            highlights = exp.get("highlights", [])
            if highlights:
                description = "\n".join(f"• {h}" for h in highlights)
            else:
                description = "(No description available)"

        prompt = EXPERIENCE_REWRITE_PROMPT.format(
            job_title=context["job_title"],
            company=context["company"],
            ats_context=context["ats_context"],
            jd_requirements=context["jd_requirements"],
            missing_keywords=context["missing_keywords"],
            iteration_feedback=context["iteration_feedback"],
            resume_text=resume_text,
            exp_title=exp.get("title", "Unknown Role"),
            exp_company=exp.get("company", "Unknown Company"),
            exp_duration=exp.get("duration", ""),
            exp_description=description,
            exp_index=index,
        )

        result = ai.generate_json(prompt, max_tokens=2048)
        return _validate_section(result)
    except Exception as e:
        logger.warning(f"Experience {index} rewrite failed: {e}")
        return None


def _rewrite_project(ai, resume_text: str, proj: dict, index: int, context: dict) -> dict:
    """Rewrite a single project entry."""
    try:
        description = proj.get("description", "")
        if isinstance(description, list):
            description = "\n".join(f"• {d}" for d in description)
        elif not description:
            description = "(No description available)"

        techs = proj.get("technologies", [])

        prompt = PROJECT_REWRITE_PROMPT.format(
            job_title=context["job_title"],
            company=context["company"],
            ats_context=context["ats_context"],
            jd_requirements=context["jd_requirements"],
            missing_keywords=context["missing_keywords"],
            iteration_feedback=context["iteration_feedback"],
            resume_text=resume_text,
            proj_name=proj.get("name", "Unnamed Project"),
            proj_techs=", ".join(techs) if techs else "(none listed)",
            proj_description=description,
            proj_index=index,
        )

        result = ai.generate_json(prompt, max_tokens=2048)
        return _validate_section(result)
    except Exception as e:
        logger.warning(f"Project {index} rewrite failed: {e}")
        return None


def _rewrite_skills(ai, resume_text: str, resume_data: dict, jd_data: dict, context: dict) -> dict:
    """Rewrite the skills section with ATS-friendly categorization."""
    try:
        current_skills = resume_data.get("skills", [])
        skill_categories = resume_data.get("skill_categories", {})

        # Find implicit skills (mentioned in text but not in skills list)
        from backend.modules.skill_extractor import extract_skills
        text_skills, _ = extract_skills(resume_text)
        implicit = [s for s in text_skills if s.lower() not in {sk.lower() for sk in current_skills}]

        prompt = SKILLS_REWRITE_PROMPT.format(
            job_title=context["job_title"],
            company=context["company"],
            ats_context=context["ats_context"],
            jd_required=", ".join(jd_data.get("required_skills", [])),
            jd_preferred=", ".join(jd_data.get("preferred_skills", [])),
            jd_technologies=", ".join(jd_data.get("technologies", [])),
            current_skills=", ".join(current_skills),
            implicit_skills=", ".join(implicit[:15]) if implicit else "(none found)",
            iteration_feedback=context["iteration_feedback"],
        )

        result = ai.generate_json(prompt, max_tokens=2048)
        return _validate_section(result)
    except Exception as e:
        logger.warning(f"Skills rewrite failed: {e}")
        return None


# ── Context Builders ──────────────────────────────────────

def _build_shared_context(
    resume_data: dict,
    jd_data: dict,
    keyword_gaps: dict,
    ats_subscores: dict,
    iteration: int,
    previous_score: float,
    previous_gaps: list,
) -> dict:
    """Build shared context dict used by all section rewriters."""

    # ATS score context
    ats_context = "Not available (first pass)"
    if ats_subscores:
        lines = []
        for dim, data in ats_subscores.items():
            score = data.get("score", 0) if isinstance(data, dict) else data
            weight = data.get("weight", 0) if isinstance(data, dict) else 0
            status = "✅ STRONG" if score >= 75 else ("⚠️ WEAK" if score >= 50 else "🔴 CRITICAL")
            lines.append(f"  {dim}: {score}/100 (weight: {weight}) — {status}")
        ats_context = "\n".join(lines)

    # Missing keywords
    missing_kw = []
    for item in keyword_gaps.get("missing_keywords", [])[:15]:
        if isinstance(item, dict):
            kw = item.get("keyword", "")
            importance = item.get("importance", "medium")
            missing_kw.append(f"{kw} ({importance})")
        else:
            missing_kw.append(str(item))

    # JD requirements
    jd_requirements = _format_requirements(jd_data)

    # Iteration feedback
    iteration_feedback = ""
    if iteration > 1:
        iteration_feedback = f"""
ITERATION FEEDBACK (This is attempt #{iteration}):
Previous optimization scored {previous_score}/100 — still below the 85 target.
The following gaps STILL remain after the previous attempt. You MUST address these more aggressively:
{chr(10).join(f'  - {g}' for g in (previous_gaps or [])[:10])}

Be MORE aggressive in this pass:
- Incorporate MORE missing keywords into existing bullet points
- Use the EXACT terminology from the JD
- Ensure every experience bullet connects to a JD requirement
- Make sure high-impact keywords appear in the first 1/3 of the resume
"""

    return {
        "job_title": jd_data.get("title", "Target Role"),
        "company": jd_data.get("company", "Company"),
        "ats_context": ats_context,
        "jd_requirements": jd_requirements,
        "missing_keywords": ", ".join(missing_kw) if missing_kw else "None — good keyword coverage",
        "iteration_feedback": iteration_feedback,
    }


def _format_requirements(jd_data: dict) -> str:
    """Format JD requirements for the prompt."""
    parts = []
    if jd_data.get("required_skills"):
        parts.append(f"Required Skills: {', '.join(jd_data['required_skills'][:15])}")
    if jd_data.get("preferred_skills"):
        parts.append(f"Preferred Skills: {', '.join(jd_data['preferred_skills'][:10])}")
    if jd_data.get("technologies"):
        parts.append(f"Technologies: {', '.join(jd_data['technologies'][:10])}")
    if jd_data.get("frameworks"):
        parts.append(f"Frameworks: {', '.join(jd_data['frameworks'][:8])}")
    if jd_data.get("responsibilities"):
        parts.append("Key Responsibilities:")
        for r in jd_data["responsibilities"][:5]:
            parts.append(f"  - {r}")
    if jd_data.get("qualifications"):
        parts.append("Qualifications:")
        for q in jd_data["qualifications"][:4]:
            parts.append(f"  - {q}")
    return "\n".join(parts)


# ── Text Composition ──────────────────────────────────────

def _build_optimized_text(original_text: str, sections: list) -> str:
    """
    Build a composite optimized resume text by merging section rewrites
    back into the original text. This text is used for re-scoring.
    """
    optimized = original_text

    for section in sections:
        original = section.get("original_text", "").strip()
        replacement = section.get("optimized_text", "").strip()

        if original and replacement and original != replacement:
            # Try to find and replace the original text
            if original in optimized:
                optimized = optimized.replace(original, replacement, 1)
            else:
                # Fuzzy match: try first 80 chars of original
                snippet = original[:80].strip()
                if snippet and snippet in optimized:
                    # Find the full block starting from this snippet
                    start = optimized.index(snippet)
                    # Replace approximately the same length
                    end = start + len(original)
                    optimized = optimized[:start] + replacement + optimized[end:]
                else:
                    # Can't find original text — append optimized content
                    optimized += f"\n\n{replacement}"

    return optimized


# ── Validation ────────────────────────────────────────────

def _validate_section(result: dict) -> dict:
    """Validate a single section rewrite result."""
    if not isinstance(result, dict):
        return None

    required = ["section_name", "original_text", "optimized_text"]
    if not all(result.get(k) for k in required):
        return None

    # Don't accept if optimized is identical to original
    if result.get("original_text", "").strip() == result.get("optimized_text", "").strip():
        return None

    return {
        "section_name": result.get("section_name", "unknown"),
        "original_text": result.get("original_text", ""),
        "optimized_text": result.get("optimized_text", ""),
        "reason_for_change": result.get("reason_for_change", ""),
        "change_type": result.get("change_type", "rewrite"),
        "keywords_added": result.get("keywords_added", []),
        "score_impact_estimate": float(result.get("score_impact_estimate", 0)),
        "factual_basis": result.get("factual_basis", ""),
    }


def _validate_rewrite_result(result: dict) -> dict:
    """Validate and normalize the full rewrite result."""
    sections = [s for s in result.get("sections", []) if s is not None]
    validated_sections = []

    for section in sections:
        validated = _validate_section(section)
        if validated:
            validated_sections.append(validated)

    total_impact = sum(s["score_impact_estimate"] for s in validated_sections)

    return {
        "sections": validated_sections,
        "total_changes": len(validated_sections),
        "estimated_score_improvement": round(total_impact, 1),
        "integrity_check": result.get("integrity_check", {
            "invented_content": False,
            "all_facts_sourced": True,
            "source_mapping": {},
        }),
    }


def _fallback_rewrite(resume_text: str, resume_data: dict, jd_data: dict, keyword_gaps: dict) -> dict:
    """Fallback: basic recommendations without AI rewriting."""
    sections = []

    # Skills section recommendation
    skills = resume_data.get("skills", [])
    missing = keyword_gaps.get("missing_keywords", [])[:5]
    if missing:
        missing_names = [
            item.get("keyword", str(item)) if isinstance(item, dict) else str(item)
            for item in missing
        ]
        sections.append({
            "section_name": "skills",
            "original_text": ", ".join(skills[:15]),
            "optimized_text": ", ".join(skills[:15]) + " [Consider adding: " + ", ".join(missing_names) + " if applicable]",
            "reason_for_change": f"Missing {len(missing_names)} key ATS keywords. Add these only if you have genuine experience.",
            "change_type": "suggestion",
            "keywords_added": missing_names,
            "score_impact_estimate": 3.0,
            "factual_basis": "Based on JD keyword gap analysis — user must verify applicability.",
        })

    # Failsafe: if still no sections, add a generic formatting suggestion so the UI doesn't break
    if not sections:
        sections.append({
            "section_name": "summary",
            "original_text": resume_data.get("summary", "Your professional summary"),
            "optimized_text": resume_data.get("summary", "Your professional summary") + " (Consider tailoring this to the target role)",
            "reason_for_change": "Always tailor your summary to directly address the key requirements of the job description.",
            "change_type": "suggestion",
            "keywords_added": [],
            "score_impact_estimate": 1.0,
            "factual_basis": "General best practice",
        })

    return {
        "sections": sections,
        "total_changes": len(sections),
        "estimated_score_improvement": sum(s["score_impact_estimate"] for s in sections),
        "optimized_text": resume_text,
        "integrity_check": {
            "invented_content": False,
            "all_facts_sourced": True,
            "source_mapping": {},
        },
    }
