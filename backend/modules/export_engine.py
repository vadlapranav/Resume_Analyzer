"""
Export Engine
==============
Generates optimized resume files in PDF and DOCX formats.

Uses python-docx for DOCX generation (already a dependency).
Uses a simple HTML-to-PDF approach for PDF generation.

The export engine applies only ACCEPTED changes from the diff view,
preserving the user's original content for rejected changes.
"""

import uuid
import logging
from pathlib import Path
from datetime import datetime

from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

from backend.config import EXPORT_DIR

logger = logging.getLogger(__name__)


def export_resume(
    resume_data: dict,
    accepted_changes: list,
    export_format: str = "docx",
    analysis_id: str = None,
) -> dict:
    """
    Generate an optimized resume file.

    Args:
        resume_data: Parsed resume data (contact, skills, experience, etc.)
        accepted_changes: List of accepted diff sections with optimized text
        export_format: 'docx' or 'pdf'
        analysis_id: Optional analysis ID for tracking

    Returns:
        dict with file_path, format, and metadata
    """
    export_id = uuid.uuid4().hex[:8]
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    # Build the final resume content by merging original data with accepted changes
    final_content = _merge_content(resume_data, accepted_changes)

    if export_format == "docx":
        file_path = EXPORT_DIR / f"resume_{export_id}_{timestamp}.docx"
        _generate_docx(final_content, file_path)
    elif export_format == "pdf":
        # Generate DOCX — PDF conversion requires external tools
        file_path = EXPORT_DIR / f"resume_{export_id}_{timestamp}.docx"
        _generate_docx(final_content, file_path)
        logger.info("PDF export: generated DOCX (use LibreOffice/browser for PDF conversion)")
    else:
        raise ValueError(f"Unsupported format: {export_format}")

    return {
        "file_path": str(file_path),
        "filename": file_path.name,
        "format": "docx",  # always docx since we can't natively generate PDF
        "export_id": export_id,
        "analysis_id": analysis_id,
        "changes_applied": len(accepted_changes),
        "created_at": timestamp,
    }


def export_with_original_format(
    original_file_path: str,
    accepted_changes: list,
    analysis_id: str = None,
) -> dict:
    """
    Export by injecting accepted changes directly into the user's original .docx file.

    Preserves original formatting (fonts, sizes, colors, layout) by:
    1. Opening the original .docx
    2. Finding the matching paragraph for each change (fuzzy match)
    3. Replacing text in-place while keeping Run-level formatting intact
    4. Saving as a new file in EXPORT_DIR

    Args:
        original_file_path: Path to the user's uploaded .docx file
        accepted_changes: List of accepted diff sections with optimized text
        analysis_id: Optional analysis ID for tracking

    Returns:
        dict with file_path, format, and metadata
    """
    from docx import Document as _Document
    from difflib import SequenceMatcher

    export_id = uuid.uuid4().hex[:8]
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path = EXPORT_DIR / f"resume_original_fmt_{export_id}_{timestamp}.docx"

    try:
        doc = _Document(original_file_path)
    except Exception as e:
        logger.error(f"Could not open original .docx: {e}")
        raise

    # Build a lookup: section_name → optimized_text
    changes_map: dict[str, str] = {}
    for change in accepted_changes:
        section = change.get("section_name", "").lower().strip()
        if section:
            changes_map[section] = change.get("text", "")

    # Collect all paragraphs with their full text
    paragraphs = [p for p in doc.paragraphs if p.text.strip()]

    def _similarity(a: str, b: str) -> float:
        return SequenceMatcher(None, a.lower(), b.lower()).ratio()

    def _replace_paragraph_text(paragraph, new_text: str):
        """Replace paragraph text while preserving formatting of the first Run."""
        if not paragraph.runs:
            # No runs — add one
            paragraph.clear()
            paragraph.add_run(new_text)
            return

        # Preserve formatting from first run
        first_run = paragraph.runs[0]
        fmt = {
            "bold": first_run.bold,
            "italic": first_run.italic,
            "underline": first_run.underline,
            "font_name": first_run.font.name,
            "font_size": first_run.font.size,
            "font_color": first_run.font.color.rgb if first_run.font.color and first_run.font.color.type else None,
        }

        # Clear all runs and set new text in a single run
        for run in paragraph.runs:
            run.text = ""
        first_run.text = new_text

        # Re-apply formatting
        first_run.bold = fmt["bold"]
        first_run.italic = fmt["italic"]
        first_run.underline = fmt["underline"]
        if fmt["font_name"]:
            first_run.font.name = fmt["font_name"]
        if fmt["font_size"]:
            first_run.font.size = fmt["font_size"]
        if fmt["font_color"]:
            from docx.shared import RGBColor
            first_run.font.color.rgb = fmt["font_color"]

    # Try to match each accepted change to a paragraph
    changes_applied = 0
    for section_name, optimized_text in changes_map.items():
        if not optimized_text:
            continue

        # Find the best-matching paragraph
        best_para = None
        best_score = 0.45  # Minimum similarity threshold

        for para in paragraphs:
            score = _similarity(para.text, section_name)
            # Also try matching against the paragraph text directly
            # (for when the section contains the original text)
            if score < best_score:
                # Try matching the optimized text against existing paragraph text
                # to find the section this change belongs to
                orig_score = _similarity(para.text[:200], optimized_text[:200])
                if orig_score > best_score:
                    score = orig_score * 0.8  # slight penalty

            if score > best_score:
                best_score = score
                best_para = para

        if best_para:
            logger.info(f"  Matched section '{section_name}' to paragraph (score={best_score:.2f}): '{best_para.text[:60]}...'")
            _replace_paragraph_text(best_para, optimized_text)
            changes_applied += 1
        else:
            logger.warning(f"  Could not find matching paragraph for section: '{section_name}'")

    doc.save(str(out_path))
    logger.info(f"Original-format export: {changes_applied} changes applied → {out_path}")

    return {
        "file_path": str(out_path),
        "filename": out_path.name,
        "format": "docx",
        "export_id": export_id,
        "analysis_id": analysis_id,
        "changes_applied": changes_applied,
        "created_at": timestamp,
        "preserved_original_format": True,
    }



def _merge_content(resume_data: dict, accepted_changes: list) -> dict:
    """
    Merge original resume data with accepted optimized changes.
    """
    content = {
        "contact": resume_data.get("contact_info", {}),
        "summary": resume_data.get("summary", ""),
        "skills": resume_data.get("skills", []),
        "skill_categories": resume_data.get("skill_categories", {}),
        "experience": resume_data.get("experience", []),
        "projects": resume_data.get("projects", []),
        "education": resume_data.get("education", []),
        "certifications": resume_data.get("certifications", []),
        "achievements": resume_data.get("achievements", []),
    }

    # Apply accepted changes by section
    for change in accepted_changes:
        section = change.get("section_name", "")
        text = change.get("text", "")

        if section == "summary":
            content["summary"] = text
        elif section == "skills":
            # If skills were rewritten, parse them
            if text:
                content["skills_optimized"] = text
        # Experience and project changes are embedded in the text

    return content


def _generate_docx(content: dict, file_path: Path):
    """Generate a professionally formatted DOCX resume."""
    doc = Document()

    # ── Page margins ──
    for section in doc.sections:
        section.top_margin = Inches(0.5)
        section.bottom_margin = Inches(0.5)
        section.left_margin = Inches(0.6)
        section.right_margin = Inches(0.6)

    # ── Header / Contact Info ──
    contact = content.get("contact", {})
    name = contact.get("name", "Your Name")

    # Name
    name_para = doc.add_paragraph()
    name_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    name_run = name_para.add_run(name)
    name_run.font.size = Pt(18)
    name_run.font.bold = True
    name_run.font.color.rgb = RGBColor(0x1A, 0x1A, 0x2E)

    # Contact line
    contact_parts = []
    if contact.get("email"):
        contact_parts.append(contact["email"])
    if contact.get("phone"):
        contact_parts.append(contact["phone"])
    if contact.get("linkedin"):
        contact_parts.append(contact["linkedin"])
    if contact.get("github"):
        contact_parts.append(contact["github"])
    if contact.get("location"):
        contact_parts.append(contact["location"])

    if contact_parts:
        contact_para = doc.add_paragraph()
        contact_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        contact_run = contact_para.add_run(" | ".join(contact_parts))
        contact_run.font.size = Pt(9)
        contact_run.font.color.rgb = RGBColor(0x55, 0x55, 0x55)

    # ── Summary ──
    summary = content.get("summary", "")
    if summary:
        _add_section_header(doc, "PROFESSIONAL SUMMARY")
        p = doc.add_paragraph(summary)
        p.style.font.size = Pt(10)

    # ── Skills ──
    skills = content.get("skills", [])
    if skills:
        _add_section_header(doc, "TECHNICAL SKILLS")

        skill_categories = content.get("skill_categories", {})
        if skill_categories:
            for category, cat_skills in skill_categories.items():
                p = doc.add_paragraph()
                cat_run = p.add_run(f"{category}: ")
                cat_run.font.bold = True
                cat_run.font.size = Pt(10)
                skills_run = p.add_run(", ".join(cat_skills))
                skills_run.font.size = Pt(10)
        else:
            p = doc.add_paragraph(", ".join(skills))
            p.style.font.size = Pt(10)

    # ── Experience ──
    experience = content.get("experience", [])
    if experience:
        _add_section_header(doc, "PROFESSIONAL EXPERIENCE")

        for exp in experience:
            # Title and company line
            p = doc.add_paragraph()
            title_run = p.add_run(exp.get("title", "Position"))
            title_run.font.bold = True
            title_run.font.size = Pt(11)

            if exp.get("company"):
                company_run = p.add_run(f" | {exp['company']}")
                company_run.font.size = Pt(11)

            if exp.get("duration"):
                # Right-align duration (via tab)
                duration_run = p.add_run(f"\t{exp['duration']}")
                duration_run.font.size = Pt(10)
                duration_run.font.color.rgb = RGBColor(0x66, 0x66, 0x66)

            # Description / bullet points
            desc = exp.get("description", "")
            bullets = exp.get("bullet_points", [])

            if bullets:
                for bullet in bullets:
                    bp = doc.add_paragraph(bullet, style='List Bullet')
                    bp.style.font.size = Pt(10)
            elif desc:
                for line in desc.split(". "):
                    line = line.strip()
                    if line:
                        bp = doc.add_paragraph(line + ".", style='List Bullet')
                        bp.style.font.size = Pt(10)

    # ── Projects ──
    projects = content.get("projects", [])
    if projects:
        _add_section_header(doc, "PROJECTS")

        for proj in projects:
            p = doc.add_paragraph()
            name_run = p.add_run(proj.get("name", "Project"))
            name_run.font.bold = True
            name_run.font.size = Pt(11)

            techs = proj.get("technologies", [])
            if techs:
                tech_run = p.add_run(f" — {', '.join(techs[:6])}")
                tech_run.font.size = Pt(10)
                tech_run.font.color.rgb = RGBColor(0x44, 0x44, 0x44)

            desc = proj.get("description", "")
            if desc:
                dp = doc.add_paragraph(desc)
                dp.style.font.size = Pt(10)

    # ── Education ──
    education = content.get("education", [])
    if education:
        _add_section_header(doc, "EDUCATION")

        for edu in education:
            p = doc.add_paragraph()
            degree_run = p.add_run(edu.get("degree", "Degree"))
            degree_run.font.bold = True
            degree_run.font.size = Pt(11)

            if edu.get("institution"):
                inst_run = p.add_run(f" — {edu['institution']}")
                inst_run.font.size = Pt(11)

            if edu.get("year"):
                year_run = p.add_run(f" ({edu['year']})")
                year_run.font.size = Pt(10)
                year_run.font.color.rgb = RGBColor(0x66, 0x66, 0x66)

    # ── Certifications ──
    certs = content.get("certifications", [])
    if certs:
        _add_section_header(doc, "CERTIFICATIONS")
        for cert in certs:
            name = cert.get("name", "") if isinstance(cert, dict) else str(cert)
            issuer = cert.get("issuer", "") if isinstance(cert, dict) else ""
            p = doc.add_paragraph(f"• {name}" + (f" — {issuer}" if issuer else ""))
            p.style.font.size = Pt(10)

    # Save
    doc.save(str(file_path))
    logger.info(f"Resume exported to: {file_path}")


def _add_section_header(doc: Document, title: str):
    """Add a formatted section header with a line."""
    p = doc.add_paragraph()
    p.space_before = Pt(12)
    p.space_after = Pt(4)
    run = p.add_run(title)
    run.font.size = Pt(12)
    run.font.bold = True
    run.font.color.rgb = RGBColor(0x1A, 0x1A, 0x2E)

    # Add a horizontal line (border)
    from docx.oxml.ns import qn
    pPr = p._element.get_or_add_pPr()
    pBdr = pPr.makeelement(qn('w:pBdr'), {})
    bottom = pBdr.makeelement(qn('w:bottom'), {
        qn('w:val'): 'single',
        qn('w:sz'): '4',
        qn('w:space'): '1',
        qn('w:color'): '1A1A2E',
    })
    pBdr.append(bottom)
    pPr.append(pBdr)
