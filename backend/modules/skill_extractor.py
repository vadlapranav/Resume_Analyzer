"""
Skill Extractor Module (Enhanced)
==================================
Converts raw resume text → structured JSON with contact info, skills,
education, experience, projects, certifications, and achievements.

Architecture: spaCy NER + regex + taxonomy
  - spaCy handles entity recognition (person names, organizations, dates)
  - Regex handles structured patterns (email, phone, degrees, URLs)
  - Skills taxonomy handles domain skill matching (500+ skills)

Why not use an LLM for extraction?
  - Deterministic results (same input = same output)
  - No API costs or latency
  - Works offline
  - For an MVP, regex + taxonomy is 90% as good and 100x cheaper
"""

import re
import json
import spacy
from pathlib import Path
from typing import Optional

from backend.config import SKILLS_TAXONOMY_PATH


# ── Load resources at module level (singleton pattern) ──────────
_nlp = None
_taxonomy = None


def _get_nlp():
    """Lazy-load spaCy model to avoid slow startup."""
    global _nlp
    if _nlp is None:
        try:
            _nlp = spacy.load("en_core_web_sm")
        except OSError:
            import subprocess
            subprocess.run(["python", "-m", "spacy", "download", "en_core_web_sm"], check=True)
            _nlp = spacy.load("en_core_web_sm")
    return _nlp


def _get_taxonomy() -> dict:
    """Load the skills taxonomy from JSON file."""
    global _taxonomy
    if _taxonomy is None:
        with open(SKILLS_TAXONOMY_PATH, "r", encoding="utf-8") as f:
            _taxonomy = json.load(f)
    return _taxonomy


def _build_skills_set(taxonomy: dict) -> set:
    """Flatten taxonomy into a set of lowercase skill names for fast lookup."""
    skills = set()
    for category_skills in taxonomy.values():
        for skill in category_skills:
            skills.add(skill.lower())
    return skills


# ── Contact Info Extraction ─────────────────────────────────────

def extract_email(text: str) -> Optional[str]:
    """Extract the first email address found."""
    match = re.search(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", text)
    return match.group(0) if match else None


def extract_phone(text: str) -> Optional[str]:
    """Extract phone number (handles various formats)."""
    patterns = [
        r"\+?\d{1,3}[-.\s]?\(?\d{2,4}\)?[-.\s]?\d{3,4}[-.\s]?\d{3,4}",
        r"\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}",
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return match.group(0).strip()
    return None


def extract_linkedin(text: str) -> Optional[str]:
    """Extract LinkedIn profile URL."""
    match = re.search(r"(?:https?://)?(?:www\.)?linkedin\.com/in/[\w-]+/?", text, re.IGNORECASE)
    return match.group(0) if match else None


def extract_github(text: str) -> Optional[str]:
    """Extract GitHub profile URL."""
    match = re.search(r"(?:https?://)?(?:www\.)?github\.com/[\w-]+/?", text, re.IGNORECASE)
    return match.group(0) if match else None


def extract_location(text: str) -> Optional[str]:
    """Extract location from resume header area."""
    nlp = _get_nlp()
    # Look in first 500 chars (header area)
    doc = nlp(text[:500])
    for ent in doc.ents:
        if ent.label_ in ("GPE", "LOC"):
            return ent.text.strip()
    # Fallback: common patterns
    loc_match = re.search(
        r'(?:Location|Address|City|Based in)[:\s]*([A-Z][a-zA-Z\s,]+)',
        text[:500]
    )
    return loc_match.group(1).strip() if loc_match else None


def extract_name(text: str) -> Optional[str]:
    """Extract person name using spaCy NER."""
    nlp = _get_nlp()
    doc = nlp(text[:500])
    for ent in doc.ents:
        if ent.label_ == "PERSON":
            name = ent.text.strip()
            if 2 < len(name) < 50:
                return name
    return None


def extract_contact_info(text: str) -> dict:
    """Extract all contact information from resume text."""
    return {
        "name": extract_name(text),
        "email": extract_email(text),
        "phone": extract_phone(text),
        "location": extract_location(text),
        "linkedin": extract_linkedin(text),
        "github": extract_github(text),
    }


# ── Skills Extraction ──────────────────────────────────────────

def extract_skills(text: str) -> tuple[list[str], dict[str, list[str]]]:
    """
    Extract skills using taxonomy matching with word boundary matching.
    Returns: (flat_skills_list, categorized_skills_dict)
    """
    taxonomy = _get_taxonomy()
    text_lower = text.lower()

    found_skills = []
    categorized = {}
    seen = set()

    for category, skills in taxonomy.items():
        category_found = []
        for skill in skills:
            skill_lower = skill.lower()

            if skill_lower in seen:
                continue

            if len(skill) <= 2:
                pattern = r"(?<![a-zA-Z])" + re.escape(skill_lower) + r"(?![a-zA-Z])"
            else:
                pattern = r"(?i)\b" + re.escape(skill_lower) + r"\b"

            if re.search(pattern, text_lower):
                found_skills.append(skill)
                category_found.append(skill)
                seen.add(skill_lower)

        if category_found:
            categorized[category] = category_found

    return found_skills, categorized


# ── Education Extraction ───────────────────────────────────────

def extract_education(text: str) -> list[dict]:
    """Extract education details using regex patterns."""
    education = []

    degree_patterns = [
        r"(?:B\.?Tech|B\.?S\.?c?|B\.?E\.?|Bachelor(?:'s)?(?:\s+of\s+\w+)?)",
        r"(?:M\.?Tech|M\.?S\.?c?|M\.?E\.?|Master(?:'s)?(?:\s+of\s+\w+)?)",
        r"(?:Ph\.?D\.?|Doctorate)",
        r"(?:MBA|BBA|BCA|MCA)",
        r"(?:B\.?A\.?|M\.?A\.?)",
    ]

    combined_pattern = "|".join(degree_patterns)

    lines = text.split("\n")
    in_education = False
    edu_lines = []

    for line in lines:
        line_stripped = line.strip()
        if not line_stripped:
            continue

        if re.search(r"(?i)^(?:education|academic|qualification)", line_stripped):
            in_education = True
            continue

        if in_education and re.search(
            r"(?i)^(?:experience|work|project|skill|certif|award|achieve|hobby|interest|summary|objective)",
            line_stripped
        ):
            in_education = False
            continue

        if in_education:
            edu_lines.append(line_stripped)

    search_text = "\n".join(edu_lines) if edu_lines else text

    for match in re.finditer(combined_pattern, search_text, re.IGNORECASE):
        start = max(0, search_text.rfind("\n", 0, match.start()) + 1)
        end = search_text.find("\n", match.end())
        if end == -1:
            end = len(search_text)
        context = search_text[start:end].strip()

        year_match = re.search(
            r"(?:19|20)\d{2}(?:\s*[-–]\s*(?:19|20)\d{2}|(?:\s*[-–]\s*(?:Present|Current)))?",
            context
        )

        entry = {
            "degree": match.group(0).strip(),
            "institution": None,
            "year": year_match.group(0).strip() if year_match else None,
            "field_of_study": None,
        }

        nlp = _get_nlp()
        doc = nlp(context)
        for ent in doc.ents:
            if ent.label_ == "ORG":
                entry["institution"] = ent.text
                break

        education.append(entry)

    return education


# ── Experience Extraction ──────────────────────────────────────

def extract_experience(text: str) -> list[dict]:
    """Extract work experience using section detection and date parsing."""
    experience = []
    lines = text.split("\n")

    in_experience = False
    exp_lines = []

    for line in lines:
        line_stripped = line.strip()
        if not line_stripped:
            continue

        if re.search(r"(?i)^(?:experience|work\s*(?:experience|history)|employment|professional)", line_stripped):
            in_experience = True
            continue

        if in_experience and re.search(
            r"(?i)^(?:education|academic|skill|certif|project|award|achieve|hobby|interest|summary|objective)",
            line_stripped
        ):
            in_experience = False
            continue

        if in_experience:
            exp_lines.append(line_stripped)

    if not exp_lines:
        return experience

    nlp = _get_nlp()
    current_entry = {"title": None, "company": None, "duration": None, "description": ""}
    date_pattern = r"(?:(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\w*\.?\s+)?(?:19|20)\d{2}\s*[-–]\s*(?:(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\w*\.?\s+)?(?:(?:19|20)\d{2}|Present|Current)"

    for line in exp_lines:
        date_match = re.search(date_pattern, line, re.IGNORECASE)

        if date_match:
            if current_entry["title"] or current_entry["company"]:
                current_entry["description"] = current_entry["description"].strip()
                experience.append(current_entry)

            current_entry = {
                "title": None,
                "company": None,
                "duration": date_match.group(0).strip(),
                "description": "",
            }

            doc = nlp(line)
            for ent in doc.ents:
                if ent.label_ == "ORG" and not current_entry["company"]:
                    current_entry["company"] = ent.text

            remaining = re.sub(date_pattern, "", line, flags=re.IGNORECASE).strip()
            remaining = remaining.strip("|-–•·,")
            if remaining and not current_entry["title"]:
                current_entry["title"] = remaining.strip()
        else:
            current_entry["description"] += line + " "

    if current_entry["title"] or current_entry["company"]:
        current_entry["description"] = current_entry["description"].strip()
        experience.append(current_entry)

    return experience


# ── Project Extraction (NEW) ──────────────────────────────────

def extract_projects(text: str) -> list[dict]:
    """
    Extract projects from resume text.
    Looks for a 'Projects' section and parses individual project entries.
    """
    projects = []
    lines = text.split("\n")

    in_projects = False
    project_lines = []

    for line in lines:
        line_stripped = line.strip()
        if not line_stripped:
            continue

        if re.search(r"(?i)^(?:projects?|personal\s*projects?|key\s*projects?|academic\s*projects?)", line_stripped):
            in_projects = True
            continue

        if in_projects and re.search(
            r"(?i)^(?:education|academic|skill|certif|experience|work|award|achieve|hobby|interest|summary|objective)",
            line_stripped
        ):
            in_projects = False
            continue

        if in_projects:
            project_lines.append(line_stripped)

    if not project_lines:
        return projects

    # Parse project entries (separated by lines that look like titles)
    current_project = {"name": None, "description": "", "technologies": [], "url": None, "metrics": []}
    taxonomy_skills = _build_skills_set(_get_taxonomy())

    for line in project_lines:
        # Check if this is a project title (short line, possibly bold/capitalized)
        is_title = (
            len(line) < 80
            and not line.startswith(("-", "•", "–", "*"))
            and (line[0].isupper() if line else False)
            and not re.match(r'^\d', line)
        )

        # Check for URLs
        url_match = re.search(r'https?://\S+', line)

        if is_title and current_project["name"]:
            # Save previous project and start new one
            current_project["description"] = current_project["description"].strip()
            if current_project["name"]:
                projects.append(current_project)
            current_project = {"name": line.strip("|-–•·: "), "description": "", "technologies": [], "url": None, "metrics": []}
        elif is_title and not current_project["name"]:
            current_project["name"] = line.strip("|-–•·: ")
        else:
            current_project["description"] += line + " "

            # Extract technologies mentioned
            for word in line.lower().split():
                clean_word = word.strip(".,;:()[]")
                if clean_word in taxonomy_skills and clean_word not in [t.lower() for t in current_project["technologies"]]:
                    current_project["technologies"].append(clean_word.title())

        if url_match:
            current_project["url"] = url_match.group(0)

        # Check for metrics
        metric_match = re.findall(r'\d+%|\$[\d,]+|\d+x|\d+\+\s*(?:users?|requests?|downloads?)', line, re.IGNORECASE)
        current_project["metrics"].extend(metric_match)

    # Don't forget last project
    if current_project["name"]:
        current_project["description"] = current_project["description"].strip()
        projects.append(current_project)

    return projects


# ── Certification Extraction (NEW) ────────────────────────────

def extract_certifications(text: str) -> list[dict]:
    """Extract certifications from resume text."""
    certs = []
    lines = text.split("\n")

    in_certs = False
    cert_lines = []

    for line in lines:
        line_stripped = line.strip()
        if not line_stripped:
            continue

        if re.search(r"(?i)^(?:certif|licenses?|accreditation)", line_stripped):
            in_certs = True
            continue

        if in_certs and re.search(
            r"(?i)^(?:education|skill|experience|project|award|hobby|interest|summary)",
            line_stripped
        ):
            in_certs = False
            continue

        if in_certs:
            cert_lines.append(line_stripped)

    for line in cert_lines:
        line_clean = re.sub(r'^[-•*]\s*', '', line).strip()
        if line_clean:
            # Try to extract issuer
            parts = re.split(r'\s*[-–|,]\s*', line_clean, maxsplit=1)
            cert = {"name": parts[0].strip()}
            if len(parts) > 1:
                cert["issuer"] = parts[1].strip()
            else:
                cert["issuer"] = None

            # Extract year
            year_match = re.search(r'((?:19|20)\d{2})', line_clean)
            cert["year"] = year_match.group(1) if year_match else None

            certs.append(cert)

    return certs


# ── Achievement Extraction (NEW) ──────────────────────────────

def extract_achievements(text: str) -> list[str]:
    """Extract achievements/awards from resume text."""
    achievements = []
    lines = text.split("\n")

    in_achievements = False

    for line in lines:
        line_stripped = line.strip()
        if not line_stripped:
            continue

        if re.search(r"(?i)^(?:achieve|award|honor|recognition|accomplishment)", line_stripped):
            in_achievements = True
            continue

        if in_achievements and re.search(
            r"(?i)^(?:education|skill|experience|project|certif|hobby|interest|summary)",
            line_stripped
        ):
            in_achievements = False
            continue

        if in_achievements:
            clean = re.sub(r'^[-•*]\s*', '', line_stripped).strip()
            if clean:
                achievements.append(clean)

    return achievements


# ── Summary Extraction (NEW) ──────────────────────────────────

def extract_summary(text: str) -> Optional[str]:
    """Extract professional summary/objective from resume."""
    lines = text.split("\n")
    in_summary = False
    summary_lines = []

    for line in lines:
        line_stripped = line.strip()
        if not line_stripped:
            if in_summary and summary_lines:
                break  # End of summary section
            continue

        if re.search(r"(?i)^(?:summary|objective|profile|about\s*me|professional\s*summary)", line_stripped):
            in_summary = True
            continue

        if in_summary and re.search(
            r"(?i)^(?:education|skill|experience|project|certif|award|achieve)",
            line_stripped
        ):
            break

        if in_summary:
            summary_lines.append(line_stripped)

    return " ".join(summary_lines) if summary_lines else None


# ── Main Orchestrator ──────────────────────────────────────────

def extract_all(text: str) -> dict:
    """
    Master function: extract all structured data from resume text.

    Returns a dict with:
      - contact: {name, email, phone, location, linkedin, github}
      - skills: [list of skills]
      - skill_categories: {category: [skills]}
      - education: [{degree, institution, year}]
      - experience: [{title, company, duration, description}]
      - projects: [{name, description, technologies, url, metrics}]
      - certifications: [{name, issuer, year}]
      - achievements: [list of achievements]
      - summary: string or null
    """
    contact = extract_contact_info(text)
    skills, skill_categories = extract_skills(text)
    education = extract_education(text)
    experience_entries = extract_experience(text)
    projects = extract_projects(text)
    certifications = extract_certifications(text)
    achievements = extract_achievements(text)
    summary = extract_summary(text)

    return {
        "contact": contact,
        "skills": skills,
        "skill_categories": skill_categories,
        "education": education,
        "experience": experience_entries,
        "projects": projects,
        "certifications": certifications,
        "achievements": achievements,
        "summary": summary,
    }
