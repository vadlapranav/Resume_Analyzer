"""
Centralized configuration for the ATS Resume Optimizer.
All paths, model names, API keys, and tunable parameters live here.

Loads from .env file using python-dotenv for security.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# ── Load .env ──────────────────────────────────────────
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

# ── Paths ──────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
UPLOAD_DIR = BASE_DIR / "uploads"
DATA_DIR = BASE_DIR / "data"
DB_PATH = BASE_DIR / "database" / "resume_analyzer.db"
SKILLS_TAXONOMY_PATH = DATA_DIR / "skills_taxonomy.json"
EXPORT_DIR = BASE_DIR / "exports"

# Create directories if they don't exist
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
EXPORT_DIR.mkdir(parents=True, exist_ok=True)
(BASE_DIR / "database").mkdir(parents=True, exist_ok=True)

# ── Application ───────────────────────────────────────
APP_ENV = os.getenv("APP_ENV", "development")
APP_HOST = os.getenv("APP_HOST", "0.0.0.0")
APP_PORT = int(os.getenv("APP_PORT", "8000"))
SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-in-production")
MAX_UPLOAD_SIZE_MB = int(os.getenv("MAX_UPLOAD_SIZE_MB", "10"))
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".doc"}

# ── AI Provider Configuration ─────────────────────────
AI_PROVIDER = os.getenv("AI_PROVIDER", "gemini")

# Grok / Groq / OpenAI Compatible
GROK_API_KEY = os.getenv("GROK_API_KEY", "")
GROK_MODEL = os.getenv("GROK_MODEL", "meta-llama/llama-4-scout-17b-16e-instruct")
GROK_BASE_URL = os.getenv("GROK_BASE_URL", "https://api.groq.com/openai/v1/chat/completions")

# Google Gemini
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")

# OpenAI
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

# Claude
CLAUDE_API_KEY = os.getenv("CLAUDE_API_KEY", "")
CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-sonnet-4-20250514")

# ── Database ──────────────────────────────────────────
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    f"sqlite:///{DB_PATH}"
)

# ── Redis ─────────────────────────────────────────────
REDIS_URL = os.getenv("REDIS_URL", "")

# ── Storage ───────────────────────────────────────────
STORAGE_BACKEND = os.getenv("STORAGE_BACKEND", "local")
S3_BUCKET = os.getenv("S3_BUCKET", "")
S3_REGION = os.getenv("S3_REGION", "us-east-1")

# ── Model Configuration ──────────────────────────────
# SBERT for semantic similarity (local, no API cost)
SBERT_MODEL_NAME = "all-MiniLM-L6-v2"
EMBEDDING_DIM = 384

# spaCy model for NER
SPACY_MODEL = "en_core_web_sm"

# ── ATS Scoring Weights ──────────────────────────────
# Formula: ATS = Σ(subscore_i × weight_i)
# All weights must sum to 1.0
ATS_WEIGHTS = {
    "keyword_match": float(os.getenv("ATS_KEYWORD_WEIGHT", "0.25")),
    "skill_match": float(os.getenv("ATS_SKILL_WEIGHT", "0.20")),
    "experience_match": float(os.getenv("ATS_EXPERIENCE_WEIGHT", "0.20")),
    "education_match": float(os.getenv("ATS_EDUCATION_WEIGHT", "0.10")),
    "project_match": float(os.getenv("ATS_PROJECT_WEIGHT", "0.15")),
    "domain_match": float(os.getenv("ATS_DOMAIN_WEIGHT", "0.10")),
}

# Legacy weights (backward compat)
SEMANTIC_WEIGHT = 0.60
KEYWORD_WEIGHT = 0.40

# ── API Configuration ────────────────────────────────
API_HOST = APP_HOST
API_PORT = APP_PORT
