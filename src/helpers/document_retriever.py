from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from langchain.schema import Document
from langchain_chroma import Chroma
from sentence_transformers import CrossEncoder

from .constants import VECTOR_STORE_DIR, bi_encoder

logger = logging.getLogger(__name__)
cross_encoder = None


class SentenceTransformerEmbeddings:
    def __init__(self, model):
        self.model = model

    def embed_documents(self, texts):
        return self.model.encode(texts).tolist()

    def embed_query(self, text):
        return self.model.encode(text).tolist()


def get_cross_encoder():
    global cross_encoder
    if cross_encoder is None:
        cross_encoder = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")
    return cross_encoder


def format_result(doc: Document, score: Optional[float] = None) -> Dict[str, Any]:
    content = doc.page_content
    question = ""
    answer = ""
    if "Question:" in content and "Answer:" in content:
        parts = content.split("Answer:", 1)
        question = parts[0].replace("Question:", "").strip()
        answer = parts[1].strip() if len(parts) > 1 else ""

    result: Dict[str, Any] = {"question": question, "answer": answer}
    if score is not None:
        result["retrieval_score"] = round(float(score), 4)
    return result


def get_vector_store() -> Chroma:
    embeddings = SentenceTransformerEmbeddings(bi_encoder)
    return Chroma(
        collection_name="oncology_qa",
        embedding_function=embeddings,
        persist_directory=str(VECTOR_STORE_DIR),
    )


def search_qa(query: str, k: int = 5, use_cross_encoder: bool = False) -> List[Dict[str, Any]]:
    """Retrieve relevant Q&A pairs with optional cross-encoder reranking."""
    try:
        vector_store = get_vector_store()
        fetch_count = k * 3 if use_cross_encoder else k

        if not use_cross_encoder:
            try:
                results = vector_store.similarity_search_with_relevance_scores(query, k=fetch_count)
                return [format_result(doc, score) for doc, score in results[:k]]
            except Exception:
                # Some Chroma/LangChain combinations do not expose normalized relevance scores.
                docs = vector_store.similarity_search(query, k=fetch_count)
                return [format_result(doc) for doc in docs[:k]]

        initial_results = vector_store.similarity_search(query, k=fetch_count)
        if not initial_results:
            return []

        query_doc_pairs = [(query, doc.page_content) for doc in initial_results]
        scores = get_cross_encoder().predict(query_doc_pairs)
        top_results = sorted(
            zip(initial_results, scores), key=lambda item: item[1], reverse=True
        )[:k]
        return [format_result(doc, float(score)) for doc, score in top_results]
    except Exception as exc:
        logger.error("Search failed for query %r: %s", query, exc, exc_info=True)
        return []
