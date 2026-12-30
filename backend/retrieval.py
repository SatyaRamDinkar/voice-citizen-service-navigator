"""Hybrid retrieval (BM25 + semantic scoring) over info-pack chunks."""

from dataclasses import dataclass
import math
import re
from typing import Dict, List

from rank_bm25 import BM25Okapi

from backend.ingestion import InfoChunk

_TOKEN_RE = re.compile(r"[a-zA-Z0-9\u0900-\u097F\u0C00-\u0C7F]+")


def _tokenize(text: str) -> List[str]:
    return _TOKEN_RE.findall(text.lower())


@dataclass(frozen=True)
class RetrievalHit:
    """A retrieved info-pack chunk with hybrid relevance score."""

    chunk: InfoChunk
    score: float


class HybridRetriever:
    """Combines BM25 lexical search with character-ngram cosine similarity."""

    def __init__(self, chunks: List[InfoChunk]) -> None:
        self.chunks = chunks
        self._tokenized = [_tokenize(f"{c.section_id} {c.text}") for c in chunks]
        self._bm25 = BM25Okapi(self._tokenized) if chunks else None

    @staticmethod
    def _char_ngrams(text: str, n: int = 3) -> Dict[str, float]:
        cleaned = re.sub(r"\s+", " ", text.lower().strip())
        if len(cleaned) < n:
            return {cleaned: 1.0} if cleaned else {}
        counts: Dict[str, float] = {}
        for i in range(len(cleaned) - n + 1):
            gram = cleaned[i : i + n]
            counts[gram] = counts.get(gram, 0.0) + 1.0
        norm = math.sqrt(sum(v * v for v in counts.values())) or 1.0
        return {k: v / norm for k, v in counts.items()}

    @classmethod
    def _cosine(cls, a: Dict[str, float], b: Dict[str, float]) -> float:
        if not a or not b:
            return 0.0
        return sum(val * b.get(k, 0.0) for k, val in a.items())

    def search(self, query: str, top_k: int = 3) -> List[RetrievalHit]:
        """Return top_k grounded chunks ranked by hybrid BM25 + semantic score."""
        if not self.chunks or not query.strip():
            return []

        q_tokens = _tokenize(query)
        bm25_scores = self._bm25.get_scores(q_tokens) if self._bm25 else [0.0] * len(self.chunks)
        max_bm25 = max(bm25_scores) if len(bm25_scores) > 0 and max(bm25_scores) > 0 else 1.0

        q_vec = self._char_ngrams(query)
        hits: List[RetrievalHit] = []
        for idx, chunk in enumerate(self.chunks):
            norm_bm25 = float(bm25_scores[idx]) / max_bm25
            sem_score = self._cosine(q_vec, self._char_ngrams(f"{chunk.section_id} {chunk.text}"))
            hybrid = round(0.65 * norm_bm25 + 0.35 * sem_score, 4)
            hits.append(RetrievalHit(chunk=chunk, score=hybrid))

        hits.sort(key=lambda h: h.score, reverse=True)
        return hits[:top_k]
