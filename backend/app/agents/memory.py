from typing import List, Optional, Dict, Any
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, delete
import logging

from app.models.entities import Memory

logger = logging.getLogger(__name__)


class MemorySystem:
    """
    Memory system for agents that learns from interactions.
    Implements hierarchical memory with importance scoring.
    """

    def __init__(self, db: AsyncSession):
        self.db = db
        self.EMBEDDING_MODEL = "text-embedding-3-small"

    async def add_memory(
        self,
        content: str,
        agent_id: Optional[UUID] = None,
        user_id: Optional[str] = None,
        scope: str = "/",
        importance: float = 0.5,
        categories: List[str] = None,
        embedding: List[float] = None,
    ) -> Memory:
        """Add a new memory"""

        # Generate embedding if not provided
        if embedding is None:
            embedding = await self._generate_embedding(content)

        memory = Memory(
            agent_id=agent_id,
            user_id=user_id,
            scope=scope,
            content=content,
            importance=importance,
            categories=categories or [],
            embedding=embedding,
        )

        self.db.add(memory)
        await self.db.commit()
        await self.db.refresh(memory)

        return memory

    async def search(
        self,
        query: str,
        agent_id: Optional[UUID] = None,
        user_id: Optional[str] = None,
        limit: int = 10,
    ) -> List[Memory]:
        """Search memories using semantic similarity"""

        query_embedding = await self._generate_embedding(query)

        # Build query
        stmt = select(Memory)
        if agent_id:
            stmt = stmt.where(Memory.agent_id == agent_id)
        if user_id:
            stmt = stmt.where(Memory.user_id == user_id)

        result = await self.db.execute(stmt)
        memories = result.scalars().all()

        # Calculate similarity scores
        scored_memories = []
        for mem in memories:
            if mem.embedding:
                similarity = self._cosine_similarity(query_embedding, mem.embedding)
                # Apply importance and recency weighting
                recency_score = self._calculate_recency_score(mem.created_at)
                final_score = (
                    similarity * 0.5 +
                    mem.importance * 0.3 +
                    recency_score * 0.2
                )
                scored_memories.append((mem, final_score))

        # Sort by score and return top results
        scored_memories.sort(key=lambda x: x[1], reverse=True)
        return [mem for mem, score in scored_memories[:limit]]

    async def get_recent_memories(
        self,
        agent_id: Optional[UUID] = None,
        user_id: Optional[str] = None,
        scope: Optional[str] = None,
        limit: int = 5,
    ) -> List[Memory]:
        """Get recent memories for context"""

        stmt = select(Memory).order_by(Memory.created_at.desc())

        if agent_id:
            stmt = stmt.where(Memory.agent_id == agent_id)
        if user_id:
            stmt = stmt.where(Memory.user_id == user_id)
        if scope:
            stmt = stmt.where(Memory.scope.like(f"{scope}%"))

        stmt = stmt.limit(limit)
        result = await self.db.execute(stmt)

        return list(result.scalars().all())

    async def consolidate(self, agent_id: UUID):
        """
        Consolidate memories - merge similar memories and remove duplicates.
        Called periodically to optimize memory storage.
        """
        # Get all memories for agent
        result = await self.db.execute(
            select(Memory)
            .where(Memory.agent_id == agent_id)
            .order_by(Memory.created_at.desc())
        )
        memories = list(result.scalars().all())

        # Find and merge similar memories
        to_delete = []
        for i, mem1 in enumerate(memories):
            if mem1.id in to_delete:
                continue

            for mem2 in memories[i+1:]:
                if mem2.id in to_delete:
                    continue

                # Check similarity
                if mem1.embedding and mem2.embedding:
                    similarity = self._cosine_similarity(
                        mem1.embedding,
                        mem2.embedding
                    )

                    # If very similar, merge or delete
                    if similarity > 0.85:
                        # Keep the more important or recent one
                        if mem1.importance >= mem2.importance:
                            to_delete.append(mem2.id)
                        else:
                            to_delete.append(mem1.id)

        # Delete duplicates
        for mem_id in to_delete:
            await self.db.execute(
                delete(Memory).where(Memory.id == mem_id)
            )

        await self.db.commit()
        logger.info(f"Consolidated memories for agent {agent_id}: removed {len(to_delete)} duplicates")

    async def forget_scope(self, scope: str):
        """Delete all memories in a scope"""
        await self.db.execute(
            delete(Memory).where(Memory.scope.like(f"{scope}%"))
        )
        await self.db.commit()

    async def _generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for text using OpenAI"""
        try:
            import openai

            client = openai.OpenAI(api_key=settings.openai_api_key)
            response = client.embeddings.create(
                model=self.EMBEDDING_MODEL,
                input=text,
            )
            return response.data[0].embedding

        except Exception as e:
            logger.error(f"Error generating embedding: {e}")
            # Return zero vector as fallback
            return [0.0] * 1536

    def _cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """Calculate cosine similarity between two vectors"""
        if not vec1 or not vec2 or len(vec1) != len(vec2):
            return 0.0

        dot_product = sum(a * b for a, b in zip(vec1, vec2))
        magnitude1 = sum(a * a for a in vec1) ** 0.5
        magnitude2 = sum(b * b for b in vec2) ** 0.5

        if magnitude1 == 0 or magnitude2 == 0:
            return 0.0

        return dot_product / (magnitude1 * magnitude2)

    def _calculate_recency_score(self, created_at, half_life_days: float = 7) -> float:
        """Calculate recency score with decay"""
        from datetime import datetime

        if not created_at:
            return 0.0

        age_days = (datetime.utcnow() - created_at).total_seconds() / 86400
        return 0.5 ** (age_days / half_life_days)


# Import settings
from app.core.config import get_settings
settings = get_settings()
