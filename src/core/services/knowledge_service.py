import logging
import threading
import uuid

from langchain_core.documents import Document
from langchain_qdrant import QdrantVectorStore
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance, FieldCondition, Filter, MatchValue, VectorParams,
)

from src.core.errors import ServiceUnavailableError
from src.core.services.disease_catalog import DiseaseCatalog

logger = logging.getLogger(__name__)
_NAMESPACE = uuid.UUID("6f1c1b7e-5a53-4a43-9a0e-2f2b6f0c9a11")


class KnowledgeService:
    """RAG knowledge base of plant diseases stored in Qdrant.

    * lookup(label): exact metadata-filtered retrieval when the label is a known class
    * falls back to semantic similarity search for free text (e.g. a doctor's input)
    """

    def __init__(self, client: QdrantClient, embeddings, collection: str,
                 vector_size: int, catalog: DiseaseCatalog):
        self._client = client
        self._embeddings = embeddings
        self._collection = collection
        self._vector_size = vector_size
        self._entries = catalog.entries
        self._store = None
        self._lock = threading.Lock()

    # ---- Qdrant-backed ----
    def ensure_ready(self) -> None:
        """Create the collection and (idempotently) index the knowledge base."""
        if self._store is not None:
            return
        with self._lock:
            if self._store is not None:
                return
            try:
                if not self._client.collection_exists(self._collection):
                    self._client.create_collection(
                        collection_name=self._collection,
                        vectors_config=VectorParams(size=self._vector_size, distance=Distance.COSINE),
                    )
                store = QdrantVectorStore(
                    client=self._client, collection_name=self._collection,
                    embedding=self._embeddings,
                )
                if self._client.count(self._collection).count != len(self._entries):
                    docs = [Document(page_content=e["text"], metadata={"disease": e["disease"]})
                            for e in self._entries]
                    ids = [str(uuid.uuid5(_NAMESPACE, e["disease"])) for e in self._entries]
                    store.add_documents(docs, ids=ids)  # deterministic ids -> no duplicates
                    logger.info("Indexed %d knowledge documents", len(docs))
                self._store = store
            except Exception as exc:
                raise ServiceUnavailableError(
                    f"Knowledge base unavailable (Qdrant/embeddings): {exc}"
                ) from exc

    def lookup(self, disease: str) -> str:
        self.ensure_ready()
        points, _ = self._client.scroll(
            self._collection,
            scroll_filter=Filter(must=[FieldCondition(key="metadata.disease",
                                                      match=MatchValue(value=disease))]),
            limit=1, with_payload=True,
        )
        if points:
            return points[0].payload["page_content"]
        docs = self._store.similarity_search(disease, k=1)
        return docs[0].page_content if docs else "No relevant information found in the database."
