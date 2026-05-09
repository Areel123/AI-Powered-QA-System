from pinecone import Pinecone
from app.core.config import settings
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)

class VectorStore:
    def __init__(self):
        try:
            self.pc = Pinecone(api_key=settings.PINECONE_API_KEY)
            self.index_name = settings.PINECONE_INDEX_NAME
            self.index = self.pc.Index(self.index_name)
            logger.info(f"Connected to Pinecone index: {self.index_name}")
        except Exception as e:
            logger.error(f"Failed to connect to Pinecone: {e}")
            raise e

    def upsert_vectors(self, vectors: List[Dict[str, Any]], namespace: str = "default"):
        """
        Upserts vectors to Pinecone.
        vectors format: [{"id": "...", "values": [...], "metadata": {...}}]
        """
        try:
            # Pinecone upsert in batches is safer for large documents
            batch_size = 100
            for i in range(0, len(vectors), batch_size):
                batch = vectors[i:i + batch_size]
                self.index.upsert(vectors=batch, namespace=namespace)
            logger.info(f"Successfully upserted {len(vectors)} vectors to Pinecone.")
        except Exception as e:
            logger.error(f"Error upserting vectors to Pinecone: {e}")
            raise e

    def query_similar(self, query_vector: List[float], top_k: int = 5, namespace: str = "default", filter_dict: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """Queries Pinecone for similar vectors with optional metadata filtering."""
        try:
            results = self.index.query(
                vector=query_vector,
                top_k=top_k,
                include_metadata=True,
                namespace=namespace,
                filter=filter_dict
            )
            return results.get("matches", [])
        except Exception as e:
            logger.error(f"Error querying Pinecone: {e}")
            raise e

# Global instance
vector_store = None

def get_vector_store():
    global vector_store
    if vector_store is None:
        vector_store = VectorStore()
    return vector_store
