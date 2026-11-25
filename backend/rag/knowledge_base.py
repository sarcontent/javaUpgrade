import os
import json
import logging
import numpy as np
from typing import List, Dict
from pathlib import Path

from sentence_transformers import SentenceTransformer
import faiss

from rag.migration_docs import MIGRATION_DOCUMENTS
from utils.config import get_settings

logger = logging.getLogger(__name__)


class MigrationKnowledgeBase:
    """
    RAG Knowledge Hub using FAISS + sentence-transformers.
    Sources (in priority order):
      1. Official Java/Spring release notes fetched live via doc_fetcher.py
      2. Static migration_docs.py as fallback if fetch fails or is offline
    """

    def __init__(self):
        settings = get_settings()
        self.index_dir = Path(settings.rag_index_dir)
        self.index_dir.mkdir(parents=True, exist_ok=True)
        self.index_path = self.index_dir / "migration.index"
        self.meta_path = self.index_dir / "migration_meta.json"

        self.model = SentenceTransformer(settings.embedding_model_id)
        self.dimension = 384  # all-MiniLM-L6-v2 output dim
        self.index: faiss.IndexFlatL2 = None
        self.documents: List[Dict] = []
        self.source_summary: Dict = {}

        self._load_or_build_index()

    def _load_or_build_index(self):
        if self.index_path.exists() and self.meta_path.exists():
            logger.info("[RAG] Loading existing FAISS index")
            self.index = faiss.read_index(str(self.index_path))
            with open(self.meta_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                self.documents = data.get("documents", data) if isinstance(data, dict) else data
                self.source_summary = data.get("summary", {}) if isinstance(data, dict) else {}
        else:
            logger.info("[RAG] No existing index — building from official sources")
            self._build_index()

    def _build_index(self, force_static: bool = False):
        """Build FAISS index. Tries official sources first, falls back to static."""
        if force_static:
            docs = MIGRATION_DOCUMENTS
            source = "static"
        else:
            docs = self._fetch_with_fallback()
            source = "official+static"

        self.documents = docs
        self.source_summary = {
            "total": len(docs),
            "source": source,
            "official": sum(1 for d in docs if d.get("source") == "official"),
            "static": sum(1 for d in docs if d.get("source") != "official"),
        }

        texts = [f"{doc['title']}. {doc['content']}" for doc in self.documents]
        embeddings = self.model.encode(texts, show_progress_bar=False)
        embeddings = np.array(embeddings, dtype=np.float32)

        self.index = faiss.IndexFlatL2(self.dimension)
        self.index.add(embeddings)

        faiss.write_index(self.index, str(self.index_path))
        with open(self.meta_path, "w", encoding="utf-8") as f:
            json.dump({"documents": self.documents, "summary": self.source_summary}, f, ensure_ascii=False)

        logger.info(f"[RAG] Indexed {len(self.documents)} documents ({self.source_summary})")

    def _fetch_with_fallback(self) -> List[Dict]:
        """Try official fetch, merge with static docs, deduplicate by id."""
        from rag.doc_fetcher import fetch_official_docs

        official_docs = []
        try:
            official_docs = fetch_official_docs()
        except Exception as e:
            logger.warning(f"[RAG] Official fetch failed entirely: {e}")

        # Tag static docs so we can distinguish them
        static_docs = [{**d, "source": "static"} for d in MIGRATION_DOCUMENTS]

        if not official_docs:
            logger.warning("[RAG] No official docs fetched — using static fallback only")
            return static_docs

        # Merge: official first, then static docs not already covered
        official_ids = {d["id"].split("_chunk")[0] for d in official_docs}
        extra_static = [d for d in static_docs if d["id"] not in official_ids]

        merged = official_docs + extra_static
        logger.info(f"[RAG] Merged: {len(official_docs)} official chunks + {len(extra_static)} static docs")
        return merged

    def retrieve(self, query: str, top_k: int = 5) -> List[Dict]:
        """Retrieve top_k most relevant documents for a query."""
        query_embedding = self.model.encode([query], show_progress_bar=False)
        query_embedding = np.array(query_embedding, dtype=np.float32)
        distances, indices = self.index.search(query_embedding, top_k)
        return [self.documents[idx] for idx in indices[0] if 0 <= idx < len(self.documents)]

    def retrieve_context(self, query: str, top_k: int = 5) -> str:
        """Return retrieved documents as a formatted context string."""
        docs = self.retrieve(query, top_k)
        return "\n\n".join(f"### {d['title']}\n{d['content']}" for d in docs)

    def rebuild_index(self) -> Dict:
        """Force re-fetch official docs and rebuild the index."""
        for path in [self.index_path, self.meta_path]:
            if path.exists():
                path.unlink()
        self._build_index()
        return self.source_summary

    def get_summary(self) -> Dict:
        return {**self.source_summary, "total_indexed": len(self.documents)}


_kb_instance: MigrationKnowledgeBase = None


def get_knowledge_base() -> MigrationKnowledgeBase:
    global _kb_instance
    if _kb_instance is None:
        _kb_instance = MigrationKnowledgeBase()
    return _kb_instance
