from typing import List, Tuple

from app.config import settings
from app.rag.document_processor import Chunk, process_all_documents
from app.rag.embeddings import embed_query, embed_texts
from app.rag.vectorstore import vector_store


def build_index_if_needed(force: bool = False):
    """Load a persisted index, or build one from scratch from raw PDFs."""
    if not force and vector_store.load():
        return

    chunks = process_all_documents()
    if not chunks:
        vector_store.chunks = []
        return

    texts = [c.text for c in chunks]
    vectors = embed_texts(texts)
    vector_store.build(chunks, vectors)
    vector_store.save()


def retrieve(query: str, top_k: int = None) -> List[Tuple[Chunk, float]]:
    top_k = top_k or settings.top_k
    query_vector = embed_query(query)
    results = vector_store.search(query_vector, top_k)
    # Filter out weak matches below the relevance threshold
    filtered = [(c, s) for c, s in results if s >= settings.min_relevance_score]
    return filtered
