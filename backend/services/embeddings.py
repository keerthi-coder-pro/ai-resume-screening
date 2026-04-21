import os
import re
from collections import Counter
from math import sqrt

try:
    from openai import OpenAI
except Exception:  # pragma: no cover - optional dependency
    OpenAI = None


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9\+\#\.]{2,}", (text or "").lower())


def _counter_cosine(a: Counter, b: Counter) -> float:
    if not a or not b:
        return 0.0
    keys = set(a) | set(b)
    dot = sum(a.get(k, 0.0) * b.get(k, 0.0) for k in keys)
    norm_a = sqrt(sum(v * v for v in a.values()))
    norm_b = sqrt(sum(v * v for v in b.values()))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def _openai_similarity(text_a: str, text_b: str) -> float | None:
    if not OpenAI:
        return None
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return None
    try:
        client = OpenAI(api_key=api_key)
        response = client.embeddings.create(
            model="text-embedding-3-small",
            input=[text_a or "", text_b or ""],
        )
        emb_a = response.data[0].embedding
        emb_b = response.data[1].embedding
        dot = sum(x * y for x, y in zip(emb_a, emb_b))
        norm_a = sqrt(sum(x * x for x in emb_a))
        norm_b = sqrt(sum(y * y for y in emb_b))
        if norm_a == 0.0 or norm_b == 0.0:
            return 0.0
        return dot / (norm_a * norm_b)
    except Exception:
        return None


def semantic_score(resume_text: str, job_description: str) -> float:
    score = _openai_similarity(resume_text, job_description)
    if score is None:
        score = _counter_cosine(Counter(_tokenize(resume_text)), Counter(_tokenize(job_description)))

    return round(max(0.0, min(1.0, score)) * 100, 2)