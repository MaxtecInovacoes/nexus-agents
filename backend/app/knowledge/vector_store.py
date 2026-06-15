from typing import List, Dict, Any, Optional
import chromadb
from chromadb.config import Settings
import logging

from app.core.config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)


class VectorStore:
    """
    Wrapper for ChromaDB vector database.
    Handles storage and retrieval of embeddings.
    """

    def __init__(self, collection_name: str):
        self.collection_name = f"kb_{collection_name}"
        self.client = chromadb.PersistentClient(
            path=settings.chroma_persist_directory
        )
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"}
        )

    async def add(
        self,
        id: str,
        content: str,
        embedding: List[float],
        metadata: Dict[str, Any] = None,
    ):
        """Add a document to the vector store"""
        try:
            self.collection.add(
                ids=[id],
                embeddings=[embedding],
                documents=[content],
                metadatas=[metadata or {}]
            )
        except Exception as e:
            logger.error(f"Error adding to vector store: {e}")
            raise

    async def search(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        filter_metadata: Dict[str, Any] = None,
    ) -> List[Dict[str, Any]]:
        """Search for similar documents"""
        try:
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
                where=filter_metadata,
                include=["documents", "metadatas", "distances"]
            )

            # Format results
            formatted_results = []
            if results["documents"] and results["documents"][0]:
                for i, doc in enumerate(results["documents"][0]):
                    formatted_results.append({
                        "content": doc,
                        "score": 1 - results["distances"][0][i],  # Convert distance to similarity
                        "metadata": results["metadatas"][0][i] if results["metadatas"] else {}
                    })

            return formatted_results

        except Exception as e:
            logger.error(f"Error searching vector store: {e}")
            return []

    async def delete(self, id: str):
        """Delete a document by ID"""
        try:
            self.collection.delete(ids=[id])
        except Exception as e:
            logger.error(f"Error deleting from vector store: {e}")

    async def delete_by_filter(self, filter_metadata: Dict[str, Any]):
        """Delete documents matching filter"""
        try:
            self.collection.delete(where=filter_metadata)
        except Exception as e:
            logger.error(f"Error deleting from vector store: {e}")

    async def count(self) -> int:
        """Get total number of documents"""
        return self.collection.count()

    async def get(self, id: str) -> Optional[Dict[str, Any]]:
        """Get a document by ID"""
        try:
            result = self.collection.get(ids=[id])
            if result["documents"] and result["documents"][0]:
                return {
                    "content": result["documents"][0],
                    "metadata": result["metadatas"][0] if result["metadatas"] else {},
                    "embedding": result["embeddings"][0] if result.get("embeddings") else None,
                }
            return None
        except Exception as e:
            logger.error(f"Error getting from vector store: {e}")
            return None

    async def update(
        self,
        id: str,
        content: Optional[str] = None,
        embedding: Optional[List[float]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ):
        """Update a document"""
        try:
            self.collection.update(
                ids=[id],
                documents=[content] if content else None,
                embeddings=[embedding] if embedding else None,
                metadatas=[metadata] if metadata else None,
            )
        except Exception as e:
            logger.error(f"Error updating vector store: {e}")
            raise
