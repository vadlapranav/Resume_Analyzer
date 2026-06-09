"""
Export Router
==============
Handles resume export in PDF/DOCX format.

POST /api/v1/export — Generate and download optimized resume

Two export modes:
  1. Original-format: inject changes into user's uploaded .docx (preserves fonts/layout)
  2. Standard format: generate a fresh DOCX from the parsed data
"""

import json
import logging
from pathlib import Path

from fastapi import APIRouter, Form, HTTPException
from fastapi.responses import FileResponse

from backend.database.db import get_analysis, get_resume
from backend.modules.export_engine import export_resume, export_with_original_format
from backend.modules.diff_engine import apply_changes

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1", tags=["Export"])


@router.post("/export")
async def export_optimized_resume(
    analysis_id: str = Form(...),
    format: str = Form(default="docx"),
    accepted_diff_ids: str = Form(default="[]"),
    use_original_format: str = Form(default="auto"),  # "auto", "yes", "no"
):
    """
    Export the optimized resume as DOCX.

    Mode selection (use_original_format):
    - "auto": use original-format if upload was .docx, else standard
    - "yes":  always attempt original-format (fails gracefully to standard)
    - "no":   always use standard template-based export
    """
    if format not in ("docx", "pdf"):
        raise HTTPException(400, f"Unsupported format: {format}. Use 'docx' or 'pdf'")

    # Parse accepted_diff_ids list
    try:
        diff_ids: list[str] = json.loads(accepted_diff_ids)
        if not isinstance(diff_ids, list):
            diff_ids = []
    except (json.JSONDecodeError, TypeError):
        diff_ids = []

    # Get analysis
    analysis = get_analysis(analysis_id)
    if not analysis:
        raise HTTPException(404, f"Analysis not found: {analysis_id}")

    # Get resume data
    resume = get_resume(analysis["resume_id"])
    if not resume:
        raise HTTPException(404, f"Resume not found: {analysis['resume_id']}")

    # Build list of accepted changes
    # Priority: if diff_ids were passed, use those; otherwise fall back to DB status
    all_diffs = analysis.get("diffs", [])
    if diff_ids:
        # Frontend explicitly told us which diffs to accept
        accepted = [
            {
                "section_name": d["section_name"],
                "text": d["optimized_text"],
                "keywords_added": d.get("keywords_added", []),
            }
            for d in all_diffs
            if d["id"] in diff_ids
        ]
    else:
        # Fall back to DB status (set via /apply-changes)
        accepted = [
            {
                "section_name": d["section_name"],
                "text": d["optimized_text"],
                "keywords_added": d.get("keywords_added", []),
            }
            for d in all_diffs
            if d.get("status") == "accepted"
        ]

    # Determine export mode
    original_file_path = resume.get("file_path", "")
    file_type = resume.get("file_type", "")
    is_docx_upload = file_type == ".docx" and original_file_path

    should_use_original = (
        use_original_format == "yes"
        or (use_original_format == "auto" and is_docx_upload)
    )

    try:
        if should_use_original and original_file_path and Path(original_file_path).exists():
            logger.info(f"Using original-format export for {original_file_path}")
            result = export_with_original_format(
                original_file_path=original_file_path,
                accepted_changes=accepted,
                analysis_id=analysis_id,
            )
        else:
            if should_use_original and not (original_file_path and Path(original_file_path).exists()):
                logger.warning("Original file not found, falling back to Magic Template Engine")
            
            from backend.modules.template_engine import select_template, inject_template
            from backend.modules.export_engine import _merge_content, export_resume
            from backend.config import PROJECT_ROOT, EXPORT_DIR
            import uuid
            from datetime import datetime
            
            templates_dir = PROJECT_ROOT / "ats_templates"
            selected_name = select_template(resume, templates_dir)
            
            if selected_name:
                logger.info(f"AI Template Engine selected: {selected_name}")
                template_path = templates_dir / selected_name
                
                export_id = uuid.uuid4().hex[:8]
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                out_path = EXPORT_DIR / f"resume_magic_{export_id}_{timestamp}.docx"
                
                final_content = _merge_content(resume, accepted)
                changes = inject_template(template_path, final_content, out_path)
                
                if changes > 0:
                    result = {
                        "file_path": str(out_path),
                        "filename": out_path.name,
                        "format": "docx",
                        "export_id": export_id,
                        "analysis_id": analysis_id,
                        "changes_applied": changes,
                        "created_at": timestamp,
                    }
                else:
                    logger.warning("Magic template injection yielded 0 changes, falling back to legacy generator")
                    result = export_resume(resume, accepted, format, analysis_id)
            else:
                logger.warning("No templates found, falling back to legacy generator")
                result = export_resume(resume, accepted, format, analysis_id)

        file_path = Path(result["file_path"])
        if not file_path.exists():
            raise HTTPException(500, "Export file was not created")

        return FileResponse(
            path=str(file_path),
            filename=result["filename"],
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Export error: {e}", exc_info=True)
        raise HTTPException(500, f"Export failed: {str(e)}")
