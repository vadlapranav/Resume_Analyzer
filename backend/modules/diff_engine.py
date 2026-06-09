"""
Diff Engine
============
Generates structured diffs between original and optimized resume sections.

Supports:
  - Accept/reject per change
  - Score impact tracking per change
  - Change type classification (rewrite, addition, removal)
  - Summary statistics

The diff engine is stateless — it transforms rewrite results into
a format suitable for the frontend diff view.
"""

import uuid
import logging
from difflib import SequenceMatcher

logger = logging.getLogger(__name__)


def generate_diffs(rewrite_result: dict) -> dict:
    """
    Transform rewrite results into structured diffs for the UI.

    Args:
        rewrite_result: Output from resume_rewriter.rewrite_resume()

    Returns:
        DiffView dict with individual diffs and summary
    """
    sections = rewrite_result.get("sections", [])
    diffs = []

    for i, section in enumerate(sections):
        original = section.get("original_text", "").strip()
        optimized = section.get("optimized_text", "").strip()

        # Skip if no actual change
        if original == optimized:
            continue

        diff_entry = {
            "id": f"diff_{uuid.uuid4().hex[:8]}",
            "section_name": section.get("section_name", "unknown"),
            "display_order": i,
            "original_text": original,
            "optimized_text": optimized,
            "reason_for_change": section.get("reason_for_change", ""),
            "change_type": _classify_change(original, optimized),
            "keywords_added": section.get("keywords_added", []),
            "score_impact": section.get("score_impact_estimate", 0),
            "status": "pending",  # pending, accepted, rejected
            "factual_basis": section.get("factual_basis", ""),
        }

        # Compute word-level diffs
        word_diffs = compute_word_diffs(original, optimized)
        diff_entry["word_diff_original"] = word_diffs["original"]
        diff_entry["word_diff_optimized"] = word_diffs["optimized"]

        diffs.append(diff_entry)

    # Generate summary
    summary = {
        "total_changes": len(diffs),
        "by_type": _count_by_type(diffs),
        "by_section": _count_by_section(diffs),
        "estimated_total_score_boost": round(
            sum(d["score_impact"] for d in diffs), 1
        ),
        "all_keywords_added": list(set(
            kw for d in diffs for kw in d.get("keywords_added", [])
        )),
    }

    return {
        "diffs": diffs,
        "summary": summary,
    }


def apply_changes(diffs: list, decisions: dict) -> dict:
    """
    Apply accept/reject decisions to diffs.

    Args:
        diffs: List of diff entries
        decisions: Dict mapping diff_id → "accepted" or "rejected"

    Returns:
        Updated diffs and final resume sections
    """
    accepted_sections = []
    rejected_sections = []
    updated_diffs = []

    for diff in diffs:
        diff_id = diff["id"]
        decision = decisions.get(diff_id, "pending")
        diff["status"] = decision

        if decision == "accepted":
            accepted_sections.append({
                "section_name": diff["section_name"],
                "text": diff["optimized_text"],
                "keywords_added": diff.get("keywords_added", []),
            })
        elif decision == "rejected":
            rejected_sections.append({
                "section_name": diff["section_name"],
                "text": diff["original_text"],
            })

        updated_diffs.append(diff)

    accepted_score_boost = sum(
        d["score_impact"] for d in updated_diffs if d["status"] == "accepted"
    )

    return {
        "diffs": updated_diffs,
        "accepted_sections": accepted_sections,
        "rejected_sections": rejected_sections,
        "accepted_count": len(accepted_sections),
        "rejected_count": len(rejected_sections),
        "estimated_score_boost": round(accepted_score_boost, 1),
        "total_keywords_added": list(set(
            kw for s in accepted_sections for kw in s.get("keywords_added", [])
        )),
    }


def compute_word_diffs(original: str, optimized: str) -> dict:
    """
    Compute word-level diffs between original and optimized text.

    Returns:
        {
            "original": [{"text": "word", "type": "unchanged"|"removed"}, ...],
            "optimized": [{"text": "word", "type": "unchanged"|"added"}, ...],
        }
    """
    orig_words = original.split()
    opt_words = optimized.split()

    matcher = SequenceMatcher(None, orig_words, opt_words, autojunk=False)

    orig_tokens = []
    opt_tokens = []

    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            for w in orig_words[i1:i2]:
                orig_tokens.append({"text": w, "type": "unchanged"})
            for w in opt_words[j1:j2]:
                opt_tokens.append({"text": w, "type": "unchanged"})
        elif tag == "replace":
            for w in orig_words[i1:i2]:
                orig_tokens.append({"text": w, "type": "removed"})
            for w in opt_words[j1:j2]:
                opt_tokens.append({"text": w, "type": "added"})
        elif tag == "delete":
            for w in orig_words[i1:i2]:
                orig_tokens.append({"text": w, "type": "removed"})
        elif tag == "insert":
            for w in opt_words[j1:j2]:
                opt_tokens.append({"text": w, "type": "added"})

    return {"original": orig_tokens, "optimized": opt_tokens}


def _classify_change(original: str, optimized: str) -> str:
    """Classify the type of change."""
    if not original.strip():
        return "addition"
    if not optimized.strip():
        return "removal"

    # Calculate similarity (rough)
    orig_words = set(original.lower().split())
    opt_words = set(optimized.lower().split())

    if not orig_words:
        return "addition"

    overlap = len(orig_words & opt_words) / len(orig_words)

    if overlap < 0.3:
        return "rewrite"
    elif len(opt_words) > len(orig_words) * 1.5:
        return "expansion"
    else:
        return "refinement"


def _count_by_type(diffs: list) -> dict:
    """Count diffs by change type."""
    counts = {}
    for d in diffs:
        ct = d.get("change_type", "rewrite")
        counts[ct] = counts.get(ct, 0) + 1
    return counts


def _count_by_section(diffs: list) -> dict:
    """Count diffs by section name."""
    counts = {}
    for d in diffs:
        section = d.get("section_name", "unknown")
        counts[section] = counts.get(section, 0) + 1
    return counts
