"""
Template Engine
================
Maps parsed resume data into ATS-friendly DOCX templates.

Two modes:
  1. AI-powered: Uses the LLM to intelligently map resume data to template placeholders.
  2. Rule-based fallback: Uses pattern matching to map data without AI (when API fails).

Default fallback template: student-template-v1.docx
"""

import json
import re
import logging
from pathlib import Path
from copy import deepcopy
from docx import Document
from docx.shared import Pt

from backend.core.ai_provider import get_ai_provider

logger = logging.getLogger(__name__)

FALLBACK_TEMPLATE = "student-template-v1.docx"

TEMPLATE_MAPPING_PROMPT = """You are an advanced data mapping engine.
You are given a list of placeholder strings extracted from a generic resume template, and the user's actual resume data.
Your job is to map the user's real data to the template placeholders.

TEMPLATE STRINGS:
{template_strings}

USER DATA:
{user_data}

Rules:
1. Return a JSON dictionary mapping the exact template string to the user's replacement string.
2. For generic text like "FIRST LAST", map it to the user's real name.
3. For contact info like "first.last@resumeworded.com", map it to the user's actual email.
4. For generic experience entries, map them sequentially to the user's real experience.
5. If the template has MORE items than the user, map the extras to empty string "".
6. Do NOT change the keys (they must exactly match the template strings).
7. Any line containing "DELETE THIS PAGE" or "Notes from the Resume Worded team" should map to "".

Return ONLY the JSON dictionary, no markdown fences.
"""


def select_template(resume_data: dict, templates_dir: Path) -> str:
    """Select the best template. Always falls back to student-template-v1.docx."""
    available = [
        f.name for f in templates_dir.iterdir()
        if f.suffix == '.docx' and not f.name.startswith('~$')
    ]

    if not available:
        logger.warning("No .docx templates found in ats_templates/")
        return None

    # Ensure fallback exists
    if FALLBACK_TEMPLATE not in available:
        logger.warning(f"{FALLBACK_TEMPLATE} not found, using first available")
        return available[0]

    # Try AI selection
    try:
        ai = get_ai_provider()
        exp = resume_data.get("experience", [])
        edu = resume_data.get("education", [])
        num_roles = len(exp)

        prompt = (
            f"Templates: {json.dumps(available)}\n"
            f"User has {num_roles} roles and education: "
            f"{edu[0].get('degree','Unknown') if edu else 'None'}.\n"
            f"Pick the best template filename. Return ONLY JSON: "
            f'{{\"selected_template\": \"filename.docx\"}}'
        )
        result = ai.generate_json(prompt, max_tokens=256)
        selected = result.get("selected_template")
        if selected in available:
            logger.info(f"AI selected template: {selected}")
            return selected
    except Exception as e:
        logger.warning(f"AI template selection failed: {e}")

    # Rule-based fallback
    exp_count = len(resume_data.get("experience", []))
    if exp_count >= 3:
        for t in available:
            if "experienced" in t.lower():
                return t

    logger.info(f"Using fallback template: {FALLBACK_TEMPLATE}")
    return FALLBACK_TEMPLATE


def _replace_run_text(paragraph, new_text: str):
    """Replace paragraph text while preserving formatting of the first Run."""
    if not paragraph.runs:
        paragraph.add_run(new_text)
        return

    first_run = paragraph.runs[0]
    fmt = {
        "bold": first_run.bold,
        "italic": first_run.italic,
        "underline": first_run.underline,
        "font_name": first_run.font.name,
        "font_size": first_run.font.size,
        "font_color": first_run.font.color.rgb if first_run.font.color and first_run.font.color.type else None,
    }

    for run in paragraph.runs:
        run.text = ""
    first_run.text = new_text

    first_run.bold = fmt["bold"]
    first_run.italic = fmt["italic"]
    first_run.underline = fmt["underline"]
    if fmt["font_name"]:
        first_run.font.name = fmt["font_name"]
    if fmt["font_size"]:
        first_run.font.size = fmt["font_size"]
    if fmt["font_color"]:
        first_run.font.color.rgb = fmt["font_color"]


def inject_template(template_path: Path, user_data: dict, out_path: Path) -> int:
    """
    Inject user data into an ATS template using AI.
    If the AI fails, returns 0 so the router can fall back to the generic generator.
    """
    doc = Document(template_path)

    # 1. Extract all text from the template
    template_strings = []
    for p in doc.paragraphs:
        txt = p.text.strip()
        if txt and txt not in template_strings:
            template_strings.append(txt)

    for t in doc.tables:
        for row in t.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    txt = p.text.strip()
                    if txt and txt not in template_strings:
                        template_strings.append(txt)

    if not template_strings:
        logger.warning("Template is empty.")
        return 0

    # 2. Build minimal user data
    minimal_data = {
        "contact": user_data.get("contact", user_data.get("contact_info", {})),
        "summary": user_data.get("summary", ""),
        "skills": user_data.get("skills_optimized", user_data.get("skills", [])),
        "experience": user_data.get("experience", []),
        "education": user_data.get("education", []),
        "projects": user_data.get("projects", []),
    }

    # 3. Use AI mapping
    try:
        ai = get_ai_provider()
        prompt = TEMPLATE_MAPPING_PROMPT.format(
            template_strings=json.dumps(template_strings, indent=2),
            user_data=json.dumps(minimal_data, indent=2, default=str)
        )
        logger.info(f"Asking AI to map {len(template_strings)} template strings...")
        mapping = ai.generate_json(prompt, max_tokens=8192)
        if not mapping or not isinstance(mapping, dict) or len(mapping) < 3:
            logger.warning("AI returned insufficient mapping.")
            return 0
    except Exception as e:
        logger.warning(f"AI mapping failed ({e}). Returning 0 changes.")
        return 0

    # 4. Inject mapped data
    changes_applied = 0

    def process_paragraph(p):
        nonlocal changes_applied
        txt = p.text.strip()
        if txt in mapping:
            new_text = mapping[txt]
            if new_text is not None and str(new_text) != txt:
                _replace_run_text(p, str(new_text))
                changes_applied += 1

    for p in doc.paragraphs:
        process_paragraph(p)

    for t in doc.tables:
        for row in t.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    process_paragraph(p)

    if changes_applied == 0:
        return 0

    # Save the output
    doc.save(str(out_path))
    logger.info(f"Template injection: {changes_applied} replacements → {out_path.name}")
    return changes_applied
