from typing import Optional, Dict, Any, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import logging

from app.models.entities import Agent, Conversation, Message, KnowledgeBase
from app.agents.manager import AgentManager
from app.knowledge.rag import RAGPipeline
from app.agents.memory import MemorySystem

logger = logging.getLogger(__name__)


class ChatService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.agent_manager = AgentManager()

    async def process_message(
        self,
        agent: Agent,
        conversation: Conversation,
        user_message: str,
    ) -> str:
        """Process a user message through the agent"""

        try:
            # Get conversation history
            messages = await self._get_conversation_history(conversation.id)

            # Get relevant memories
            memory_system = MemorySystem(self.db)
            memories = await memory_system.get_recent_memories(
                agent_id=agent.id,
                user_id=conversation.user_id,
                limit=5,
            )
            memory_context = self._format_memory_context(memories)

            # Get knowledge base context if available
            knowledge_context = ""
            if agent.knowledge_base_id:
                rag = RAGPipeline(str(agent.knowledge_base_id))
                docs = await rag.search(user_message, top_k=3)
                knowledge_context = self._format_knowledge_context(docs)

            # Build system prompt with context
            system_prompt = agent.system_prompt
            if memory_context:
                system_prompt += f"\n\n## Contexto de Memória\n{memory_context}"
            if knowledge_context:
                system_prompt += f"\n\n## Base de Conhecimento\n{knowledge_context}"

            # Process through agent
            response = await self.agent_manager.chat(
                agent_id=agent.id,
                system_prompt=system_prompt,
                message=user_message,
                history=messages,
                tools=agent.tools,
                settings=agent.settings,
            )

            # Learn from interaction
            await self._learn_from_interaction(
                agent=agent,
                conversation=conversation,
                user_message=user_message,
                response=response,
            )

            return response

        except Exception as e:
            logger.error(f"Error processing message: {e}")
            return f"Desculpe, ocorreu um erro: {str(e)}"

    async def _get_conversation_history(
        self,
        conversation_id,
        limit: int = 20
    ) -> List[Dict[str, str]]:
        result = await self.db.execute(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.desc())
            .limit(limit)
        )
        messages = result.scalars().all()
        return [
            {"role": msg.role, "content": msg.content}
            for msg in reversed(messages)
        ]

    def _format_memory_context(self, memories: List) -> str:
        if not memories:
            return ""
        return "\n".join([
            f"- {mem.content}"
            for mem in memories
        ])

    def _format_knowledge_context(self, docs: List[Dict]) -> str:
        if not docs:
            return ""
        return "\n".join([
            f"[Referência] {doc['content'][:500]}..."
            for doc in docs
        ])

    async def _learn_from_interaction(
        self,
        agent: Agent,
        conversation: Conversation,
        user_message: str,
        response: str,
    ):
        """Extract learning from the interaction and save to memory"""
        memory_system = MemorySystem(self.db)

        # Simple learning: save successful response patterns
        if len(response) > 10 and len(user_message) > 5:
            await memory_system.add_memory(
                content=f"Interação: usuário perguntou sobre '{user_message[:50]}...' e agente respondeu bem.",
                agent_id=agent.id,
                user_id=conversation.user_id,
                scope=f"/agent/{agent.id}/interactions",
                importance=0.5,
                categories=["interaction", "learning"],
            )
