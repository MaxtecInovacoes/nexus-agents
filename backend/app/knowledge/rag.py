from typing import List, Dict, Any
import logging
import uuid

from app.knowledge.vector_store import VectorStore
from app.core.config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)


class RAGPipeline:
    """
    Retrieval Augmented Generation pipeline for knowledge bases.
    Handles document chunking, embedding, and retrieval.
    """

    def __init__(self, knowledge_base_id: str):
        self.kb_id = knowledge_base_id
        self.vector_store = VectorStore(knowledge_base_id)
        self.chunk_size = 1000
        self.chunk_overlap = 200
        self.embedding_model = "text-embedding-3-small"

    async def process_document(
        self,
        document_id: str,
        content: str,
        metadata: Dict[str, Any] = None,
    ) -> List[Dict[str, Any]]:
        """
        Process a document: chunk, embed, and store in vector database.
        Returns list of chunks with their metadata.
        """
        chunks = self._chunk_text(content, metadata or {})

        # Generate embeddings and store
        stored_chunks = []
        for i, chunk in enumerate(chunks):
            chunk_id = f"{document_id}_{i}"

            # Generate embedding
            embedding = await self._generate_embedding(chunk["content"])

            # Store in vector database
            await self.vector_store.add(
                id=chunk_id,
                content=chunk["content"],
                embedding=embedding,
                metadata={
                    "document_id": document_id,
                    "chunk_index": i,
                    **chunk.get("metadata", {})
                }
            )

            stored_chunks.append({
                "id": chunk_id,
                "content": chunk["content"],
                "metadata": chunk.get("metadata", {})
            })

        logger.info(f"Processed document {document_id}: {len(chunks)} chunks")
        return stored_chunks

    async def search(
        self,
        query: str,
        top_k: int = 5,
        filter_metadata: Dict[str, Any] = None,
    ) -> List[Dict[str, Any]]:
        """
        Search knowledge base for relevant documents.
        Returns list of documents with relevance scores.
        """
        # Generate query embedding
        query_embedding = await self._generate_embedding(query)

        # Search vector store
        results = await self.vector_store.search(
            query_embedding=query_embedding,
            top_k=top_k,
            filter_metadata=filter_metadata,
        )

        return results

    async def delete_document(self, document_id: str):
        """Delete all chunks for a document"""
        await self.vector_store.delete_by_filter({"document_id": document_id})

    def _chunk_text(
        self,
        text: str,
        metadata: Dict[str, Any],
        chunk_size: int = None,
        overlap: int = None,
    ) -> List[Dict[str, Any]]:
        """
        Split text into overlapping chunks for better retrieval.
        """
        size = chunk_size or self.chunk_size
        overlap_size = overlap or self.chunk_overlap

        chunks = []
        start = 0

        while start < len(text):
            end = start + size
            chunk_text = text[start:end]

            # Try to break at sentence or paragraph boundary
            if end < len(text):
                for sep in ['\n\n', '\n', '. ', ' ']:
                    last_sep = chunk_text.rfind(sep)
                    if last_sep > size * 0.5:
                        chunk_text = chunk_text[:last_sep + len(sep)]
                        end = start + len(chunk_text)
                        break

            chunks.append({
                "content": chunk_text.strip(),
                "metadata": metadata
            })

            start = end - overlap_size
            if start < 0:
                start = 0

        return chunks

    async def _generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for text"""
        try:
            import openai

            client = openai.OpenAI(api_key=settings.openai_api_key)
            response = client.embeddings.create(
                model=self.embedding_model,
                input=text,
            )
            return response.data[0].embedding

        except Exception as e:
            logger.error(f"Error generating embedding: {e}")
            # Return zero vector as fallback
            return [0.0] * 1536

    async def get_relevant_context(
        self,
        query: str,
        max_tokens: int = 4000,
        top_k: int = 5,
    ) -> str:
        """
        Get relevant context for a query, formatted as a string.
        Respects token limit.
        """
        results = await self.search(query, top_k=top_k)

        context_parts = []
        current_tokens = 0
        tokens_per_word = 0.75  # Approximate

        for result in results:
            result_tokens = len(result["content"]) * tokens_per_word
            if current_tokens + result_tokens > max_tokens:
                break

            context_parts.append(result["content"])
            current_tokens += result_tokens

        if context_parts:
            return "--- CONTEXTO RELEVANTE ---\n\n" + "\n\n---\n\n".join(context_parts)

        return ""


# Utility function for quick searches
async def quick_search(kb_id: str, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
    """Quick search utility function"""
    rag = RAGPipeline(kb_id)
    return await rag.search(query, top_k=top_k)
