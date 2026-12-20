"""Local semantic retrieval of historical IT incidents."""

import numpy as np
from sentence_transformers import SentenceTransformer


class IncidentRetriever:
    def __init__(self, incidents: list[dict], model: SentenceTransformer):
        if not incidents:
            raise ValueError("Incident dataset cannot be empty")

        self.incidents = incidents
        self.model = model

        texts = [f"{i['summary']}. {i['description']}" for i in incidents]
        self.embeddings = model.encode(texts, normalize_embeddings=True)

    def search(self, query: str, top_k: int = 3, application: str | None = None, environment: str | None = None) -> list[dict]:
        if not query.strip():
            raise ValueError("Search query cannot be empty")

        if top_k < 1:
            raise ValueError("top_k must be positive")

        candidate_indices = [
            idx for idx, incident in enumerate(self.incidents)
            if (application is None or incident.get("application") == application)
            and (environment is None or incident.get("environment") == environment)
        ]

        if not candidate_indices:
            return []

        query_embedding = self.model.encode(query, normalize_embeddings=True)
        scores = self.embeddings[candidate_indices] @ query_embedding

        ranking = np.argsort(-scores, kind="stable")[:top_k]

        return [{**self.incidents[candidate_indices[idx]], "score": float(scores[idx])} for idx in ranking]