"""
Embedding Engine Module
=======================
Generates dense vector representations of text using Sentence-BERT.

Why all-MiniLM-L6-v2?
  - 384-dimensional embeddings (compact, fast for FAISS)
  - 5x faster than all-mpnet-base-v2 with ~95% quality
  - ~80MB download (one-time), runs on CPU or GPU
  - Trained on 1B+ sentence pairs for semantic similarity

Why not OpenAI text-embedding-3?
  - No API costs
  - Works offline (interview/demo friendly)
  - Deterministic results
  - Full control over the model
"""

import numpy as np
from sentence_transformers import SentenceTransformer

from backend.config import SBERT_MODEL_NAME, EMBEDDING_DIM


# ── Singleton model loader ──────────────────────────────────────
_model = None


def _get_model() -> SentenceTransformer:
    """
    Lazy-load the SBERT model.
    First call downloads ~80MB, subsequent calls reuse the cached model.
    """
    global _model
    if _model is None:
        print(f"Loading SBERT model: {SBERT_MODEL_NAME}...")
        _model = SentenceTransformer(SBERT_MODEL_NAME)
        print(f"Model loaded! Embedding dim: {EMBEDDING_DIM}")
    return _model


def get_embedding(text: str) -> np.ndarray:
    """
    Generate embedding for a single text.
    
    Args:
        text: Input text (resume or job description)
    
    Returns:
        384-dimensional float32 numpy array (L2 normalized)
    """
    model = _get_model()
    embedding = model.encode(text, normalize_embeddings=True, show_progress_bar=False)
    return np.array(embedding, dtype=np.float32)


def get_embeddings_batch(texts: list[str]) -> np.ndarray:
    """
    Generate embeddings for multiple texts efficiently.
    Uses batching internally for GPU acceleration.
    
    Args:
        texts: List of input texts
    
    Returns:
        (N, 384) float32 numpy array
    """
    model = _get_model()
    embeddings = model.encode(texts, normalize_embeddings=True, show_progress_bar=False, batch_size=32)
    return np.array(embeddings, dtype=np.float32)


def cosine_similarity(embedding_a: np.ndarray, embedding_b: np.ndarray) -> float:
    """
    Compute cosine similarity between two embeddings.
    Since embeddings are L2-normalized, this is just a dot product.
    
    Returns:
        Similarity score between -1 and 1 (typically 0 to 1 for similar texts)
    """
    return float(np.dot(embedding_a, embedding_b))
