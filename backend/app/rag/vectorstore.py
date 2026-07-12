"""
A thin FAISS wrapper that persists both the vector index and chunk metadata
to disk, so the app doesn't need to re-embed documents on every restart.
"""

import json
import os
from dataclasses import asdict
from typing import List, Tuple

import faiss
import numpy as np

from app.config import settings
from app.rag.document_processor import Chunk


class VectorStore:
    def __init__(self):
        self.index: faiss.Index | None = None
        self.chunks: List[Chunk] = []

    # -- building -----------------------------------------------------
    def build(self, chunks: List[Chunk], vectors: np.ndarray):
        dim = vectors.shape[1]
        index = faiss.IndexFlatIP(dim)  # inner product on normalized vecs = cosine sim
        index.add(vectors)
        self.index = index
        self.chunks = chunks

    def save(self):
        if self.index is None:
            raise RuntimeError("No index built yet.")
        faiss.write_index(self.index, settings.index_path)
        with open(settings.meta_path, "w", encoding="utf-8") as f:
            json.dump([asdict(c) for c in self.chunks], f, ensure_ascii=False, indent=2)

    def load(self) -> bool:
        if not (os.path.exists(settings.index_path) and os.path.exists(settings.meta_path)):
            return False
        self.index = faiss.read_index(settings.index_path)
        with open(settings.meta_path, "r", encoding="utf-8") as f:
            raw = json.load(f)
        self.chunks = [Chunk(**c) for c in raw]
        return True

    # -- querying -------------------------------------------------------
    def search(self, query_vector: np.ndarray, top_k: int) -> List[Tuple[Chunk, float]]:
        if self.index is None or self.index.ntotal == 0:
            return []
        query_vector = np.expand_dims(query_vector, axis=0)
        scores, indices = self.index.search(query_vector, min(top_k, self.index.ntotal))
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx == -1:
                continue
            results.append((self.chunks[idx], float(score)))
        return results

    @property
    def total_chunks(self) -> int:
        return len(self.chunks)

    @property
    def total_documents(self) -> int:
        return len({c.document for c in self.chunks})


vector_store = VectorStore()
