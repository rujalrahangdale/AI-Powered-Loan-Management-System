import math
import re
from typing import List


DOMAIN_TERMS = [
    "loan", "home", "personal", "auto", "documents", "document", "property",
    "id_proof", "income_proof", "bank_statement", "employment_letter",
    "credit", "score", "cibil", "approval", "approved", "rejected",
    "rejection", "age", "emi", "dashboard", "helpdesk", "income",
    "bank", "statement", "property_docs", "eligibility", "tenure",
]

DOMAIN_PHRASES = [
    "home loan", "personal loan", "auto loan", "credit score", "cibil score",
    "bank statement", "property documents", "employment letter", "business days",
    "new application", "rejection reason",
]

STOPWORDS = {
    "the", "a", "an", "what", "is", "are", "for", "to", "of", "and", "in",
    "my", "your", "our", "does", "do", "how", "long", "can", "i", "if",
    "on", "with", "or", "by", "from", "be", "it",
}


class GoogleGenerativeAIEmbeddings:
    """Local deterministic fallback used for offline Phase 2 execution.

    It mimics the interface used by the tests and Chroma without requiring
    external Google API access.
    """

    def __init__(self, model: str = None, google_api_key: str = None, dimensions: int = 256, **kwargs):
        self.model = model or "local-hash-embeddings"
        self.google_api_key = google_api_key
        self.hash_dimensions = 64
        self.dimensions = len(DOMAIN_TERMS) + len(DOMAIN_PHRASES) + self.hash_dimensions

    def _tokenize(self, text: str) -> List[str]:
        return re.findall(r"[a-z0-9_]+", (text or "").lower())

    def _embed(self, text: str) -> List[float]:
        vector = [0.0] * self.dimensions
        lowered = (text or "").lower()
        tokens = self._tokenize(lowered)
        if not tokens:
            return vector

        for index, term in enumerate(DOMAIN_TERMS):
            vector[index] = float(tokens.count(term))

        phrase_offset = len(DOMAIN_TERMS)
        for index, phrase in enumerate(DOMAIN_PHRASES):
            vector[phrase_offset + index] = float(lowered.count(phrase)) * 2.0

        hash_offset = phrase_offset + len(DOMAIN_PHRASES)
        for token in tokens:
            if token in STOPWORDS:
                continue
            slot = hash(token) % self.hash_dimensions
            vector[hash_offset + slot] += 0.25

        norm = math.sqrt(sum(value * value for value in vector))
        if norm:
            vector = [value / norm for value in vector]
        return vector

    def embed_query(self, text: str) -> List[float]:
        return self._embed(text)

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        return [self._embed(text) for text in texts]
