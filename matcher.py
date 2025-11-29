from sentence_transformers import SentenceTransformer, util
from typing import List
from logger_config import get_logger

# Load model once at import time (kept small and fast)
logger = get_logger(__name__)
model = SentenceTransformer('all-MiniLM-L6-v2')
logger.info("SentenceTransformer model loaded: all-MiniLM-L6-v2")


def embed_texts(texts: List[str], batch_size: int = 32):
    """Embed a list of texts using the shared SentenceTransformer model.

    Returns a tensor of shape (n_texts, embedding_dim).
    """
    if not texts:
        logger.debug("embed_texts called with empty texts list")
        return None
    return model.encode(texts, convert_to_tensor=True, batch_size=batch_size, show_progress_bar=False)


def compute_similarity_scores(resume_text: str, job_texts: List[str], batch_size: int = 32) -> List[float]:
    """Compute cosine similarity scores (0-100) between a single resume and many job texts.

    This is vectorized: resume is embedded once and job_texts are embedded in a batch.
    """
    if not resume_text or not job_texts:
        logger.debug("compute_similarity_scores called with empty resume_text or job_texts")
        return []

    resume_emb = model.encode(resume_text, convert_to_tensor=True)
    job_embs = embed_texts(job_texts, batch_size=batch_size)
    if job_embs is None:
        return []

    sims = util.pytorch_cos_sim(resume_emb, job_embs)[0]
    # convert to percentage float values
    scores = [round(float(s) * 100, 2) for s in sims]
    logger.debug("Computed %d similarity scores", len(scores))
    return scores


def calculate_similarity(resume_text: str, job_description: str) -> float:
    """Backward-compatible single-pair similarity function.

    Internally uses the same model but kept for compatibility with existing callers.
    """
    scores = compute_similarity_scores(resume_text, [job_description])
    return scores[0] if scores else 0.0
