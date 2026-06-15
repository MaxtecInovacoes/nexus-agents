"""
Service to handle WhatsApp message dumping from wpp-bridge.
Handles deduplication and efficient batch saving.
"""
from typing import Optional, List, Dict
from datetime import datetime
from sqlalchemy import select, and_, func
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID
import hashlib
import re

from app.models.entities import Conversation, Message, Agent


class WPPDumpService:
    """Service for dumping WhatsApp messages to database with deduplication."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self._chat_cache: dict = {}

    def _generate_conversation_key(self, chat_id: str, agent_id: Optional[str] = None) -> str:
        return f"{agent_id or 'default'}:{chat_id}"

    def _generate_message_hash(self, from_number: str, body: str, timestamp: int) -> str:
        content = f"{from_number}:{body}:{timestamp}"
        return hashlib.md5(content.encode()).hexdigest()

    async def _get_or_create_conversation(
        self,
        chat_id: str,
        chat_name: str,
        agent_id: Optional[str] = None
    ) -> Conversation:
        """Get existing conversation or create new one for this WhatsApp chat."""
        cache_key = self._generate_conversation_key(chat_id, agent_id)

        # Check cache first
        if cache_key in self._chat_cache:
            return self._chat_cache[cache_key]

        # Try to find existing conversation by chat_id in metadata
        result = await self.db.execute(
            select(Conversation).where(
                and_(
                    Conversation.channel == "whatsapp",
                    Conversation.session_id == chat_id
                )
            )
        )
        existing = result.scalar_one_or_none()

        if existing:
            self._chat_cache[cache_key] = existing
            return existing

        # Find a default agent for WhatsApp if not provided
        if not agent_id:
            result = await self.db.execute(
                select(Agent).limit(1)
            )
            agent = result.scalar_one_or_none()
            if agent:
                agent_id = str(agent.id)
            else:
                # No agent exists, skip
                raise ValueError("Nenhum agente encontrado. Crie um agente primeiro.")

        # Convert string to UUID
        agent_uuid = UUID(agent_id)

        # Create new conversation
        conversation = Conversation(
            agent_id=agent_uuid,
            channel="whatsapp",
            user_id=chat_id,
            session_id=chat_id,
            extra_data={
                "chat_name": chat_name,
                "source": "wpp_bridge_dump"
            }
        )
        self.db.add(conversation)
        await self.db.flush()

        self._chat_cache[cache_key] = conversation
        return conversation

    async def save_message(
        self,
        from_number: str,
        from_name: str,
        body: str,
        timestamp: int,
        chat_id: str,
        chat_name: str,
        is_group: bool = False,
        agent_id: Optional[str] = None
    ) -> bool:
        """
        Save a single message from WhatsApp dump.
        Returns True if saved, False if duplicate.
        """
        # Skip group messages if configured
        if is_group:
            return False

        # Check for duplicate using message hash in metadata
        msg_hash = self._generate_message_hash(from_number, body, timestamp)

        # Get or create conversation
        conversation = await self._get_or_create_conversation(
            chat_id=chat_id,
            chat_name=chat_name,
            agent_id=agent_id
        )

        # Check if this exact message already exists
        result = await self.db.execute(
            select(Message).where(
                and_(
                    Message.conversation_id == conversation.id,
                    Message.extra_data.contains({"msg_hash": msg_hash})
                )
            )
        )
        existing = result.scalar_one_or_none()

        if existing:
            return False  # Duplicate

        # Determine role based on number format
        # WhatsApp user numbers end with @c.us, our number ends with @s.whatsapp.net
        role = "user"
        if "@c.us" not in from_number and "@s.whatsapp.net" not in from_number:
            role = "user"
        elif body.startswith("!"):
            role = "assistant"  # Commands from our bot

        # Create message
        message = Message(
            conversation_id=conversation.id,
            role=role,
            content=body,
            extra_data={
                "source": "wpp_bridge",
                "from_number": from_number,
                "from_name": from_name,
                "msg_hash": msg_hash,
                "chat_name": chat_name
            }
        )
        self.db.add(message)

        # Update conversation metadata with latest message
        conversation.extra_data["last_message"] = body[:100]
        conversation.extra_data["last_timestamp"] = timestamp

        await self.db.commit()
        return True

    async def save_messages_batch(
        self,
        messages: list,
        agent_id: Optional[str] = None
    ) -> dict:
        """
        Save a batch of messages efficiently.
        Returns stats about saved messages.
        """
        saved = 0
        duplicates = 0
        errors = 0

        for msg in messages:
            try:
                result = await self.save_message(
                    from_number=msg.get("from", ""),
                    from_name=msg.get("fromName", "Desconhecido"),
                    body=msg.get("body", ""),
                    timestamp=msg.get("timestamp", 0),
                    chat_id=msg.get("chatId", ""),
                    chat_name=msg.get("chatName", ""),
                    is_group=msg.get("isGroup", False),
                    agent_id=agent_id
                )
                if result:
                    saved += 1
                else:
                    duplicates += 1
            except Exception as e:
                errors += 1

        return {
            "saved": saved,
            "duplicates": duplicates,
            "errors": errors,
            "total": len(messages)
        }


class DocumentDeduplicationService:
    """Service to find and remove duplicate documents in knowledge bases."""

    def __init__(self, db: AsyncSession):
        self.db = db

    def _normalize_text(self, text: str) -> str:
        """Normalize text for comparison."""
        text = text.lower().strip()
        text = re.sub(r'\s+', ' ', text)  # Collapse whitespace
        text = re.sub(r'[^\w\s]', '', text)  # Remove punctuation
        return text

    def _calculate_similarity(self, text1: str, text2: str) -> float:
        """Calculate similarity between two texts (0-1)."""
        norm1 = self._normalize_text(text1)
        norm2 = self._normalize_text(text2)

        if norm1 == norm2:
            return 1.0

        words1 = set(norm1.split())
        words2 = set(norm2.split())

        if not words1 or not words2:
            return 0.0

        intersection = words1 & words2
        union = words1 | words2

        return len(intersection) / len(union)

    async def find_duplicates(self, kb_id: str, similarity_threshold: float = 0.8) -> List[Dict]:
        """Find duplicate documents in a knowledge base."""
        from app.models.entities import Document

        result = await self.db.execute(
            select(Document).where(Document.knowledge_base_id == kb_id)
        )
        documents = result.scalars().all()

        duplicates = []
        processed = set()

        for i, doc1 in enumerate(documents):
            if doc1.id in processed:
                continue

            similar = []
            for doc2 in documents[i + 1:]:
                if doc2.id in processed:
                    continue

                similarity = self._calculate_similarity(doc1.content, doc2.content)
                if similarity >= similarity_threshold:
                    similar.append({
                        "id": str(doc2.id),
                        "title": doc2.title,
                        "similarity": round(similarity, 2),
                        "created_at": doc2.created_at.isoformat()
                    })
                    processed.add(doc2.id)

            if similar:
                duplicates.append({
                    "original": {
                        "id": str(doc1.id),
                        "title": doc1.title,
                        "content_preview": doc1.content[:200],
                        "created_at": doc1.created_at.isoformat()
                    },
                    "duplicates": similar
                })

        return duplicates

    async def remove_duplicates(self, kb_id: str, keep_newest: bool = True) -> Dict:
        """Remove duplicate documents, keeping either newest or oldest."""
        from app.models.entities import Document

        duplicates = await self.find_duplicates(kb_id)

        removed_count = 0
        for dup_group in duplicates:
            original_id = dup_group["original"]["id"]

            for dup in dup_group["duplicates"]:
                doc_id = dup["id"]

                result = await self.db.execute(
                    select(Document).where(Document.id == doc_id)
                )
                doc = result.scalar_one_or_none()

                if doc:
                    await self.db.delete(doc)
                    removed_count += 1

        await self.db.commit()

        return {
            "removed": removed_count,
            "groups_found": len(duplicates)
        }


class MessageLoopPrevention:
    """Prevents the bot from responding to its own messages or creating loops."""

    # Track recently processed messages to prevent duplicates
    _recent_messages: Dict[str, float] = {}
    _lock_threshold = 60  # seconds

    @classmethod
    def should_process(cls, from_number: str, body: str, bot_number: str = None) -> bool:
        """
        Check if message should be processed.
        Returns False if it's a duplicate, bot's own message, or loop.
        """
        msg_hash = hashlib.md5(f"{from_number}:{body}".encode()).hexdigest()

        import time
        current_time = time.time()

        # Check if already processed recently
        if msg_hash in cls._recent_messages:
            if current_time - cls._recent_messages[msg_hash] < cls._lock_threshold:
                return False

        # Check if message is from the bot itself
        if bot_number and from_number == bot_number:
            return False

        # Check for command prefix (bot commands should be ignored)
        if body.strip().startswith('!') or body.strip().startswith('/'):
            return False

        # Check for very short auto-responses (likely an echo)
        if len(body.strip()) < 5 and any(x in body.lower() for x in ['ok', 'sim', '👍', '✅', 'kkk', 'haha']):
            return False

        # Mark as processed
        cls._recent_messages[msg_hash] = current_time

        # Cleanup old entries
        cls._recent_messages = {
            k: v for k, v in cls._recent_messages.items()
            if current_time - v < cls._lock_threshold
        }

        return True
