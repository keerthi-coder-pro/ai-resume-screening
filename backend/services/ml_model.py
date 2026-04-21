import math
import re

try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity as sk_cosine_similarity
except Exception:  # pragma: no cover - optional dependency
    TfidfVectorizer = None
    sk_cosine_similarity = None


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9\+\#\.]{2,}", (text or "").lower())


def _fallback_cosine(text_a: str, text_b: str) -> float:
    """Simple term-frequency cosine to keep scoring available without sklearn."""
    tokens_a = _tokenize(text_a)
    tokens_b = _tokenize(text_b)
    if not tokens_a or not tokens_b:
        return 0.0

    vec_a: dict[str, float] = {}
    vec_b: dict[str, float] = {}
    for t in tokens_a:
        vec_a[t] = vec_a.get(t, 0.0) + 1.0
    for t in tokens_b:
        vec_b[t] = vec_b.get(t, 0.0) + 1.0

    vocab = set(vec_a) | set(vec_b)
    dot = sum(vec_a.get(k, 0.0) * vec_b.get(k, 0.0) for k in vocab)
    norm_a = math.sqrt(sum(v * v for v in vec_a.values()))
    norm_b = math.sqrt(sum(v * v for v in vec_b.values()))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def ml_score(resume_text: str, job_description: str) -> float:
    docs = [resume_text or "", job_description or ""]
    if TfidfVectorizer and sk_cosine_similarity:
        tfidf = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
        matrix = tfidf.fit_transform(docs)
        score = float(sk_cosine_similarity(matrix[0:1], matrix[1:2])[0][0])
    else:
        score = _fallback_cosine(docs[0], docs[1])

    return round(max(0.0, min(1.0, score)) * 100, 2)