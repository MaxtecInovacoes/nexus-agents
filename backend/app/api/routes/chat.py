from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from typing import Optional
from uuid import UUID
import logging

from app.models.database import get_db
from app.models.entities import Agent, Conversation, Message
from app.models.schemas import ChatRequest, ChatResponse, MessageResponse
from app.agents.manager import AgentManager
from app.services.chat_service import ChatService

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/{agent_id}/chat", response_model=ChatResponse)
async def chat(
    agent_id: UUID,
    request: ChatRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    # Get agent
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()

    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    if agent.status != "active":
        raise HTTPException(status_code=400, detail="Agent is not active")

    # Get or create conversation
    conversation = None
    if request.session_id:
        result = await db.execute(
            select(Conversation)
            .where(Conversation.session_id == request.session_id)
            .options(selectinload(Conversation.messages))
        )
        conversation = result.scalar_one_or_none()

    if not conversation:
        conversation = Conversation(
            agent_id=agent_id,
            user_id=request.user_id,
            session_id=request.session_id,
            channel="web",
            extra_data=request.metadata or {},
        )
        db.add(conversation)
        await db.flush()

    # Save user message
    user_message = Message(
        conversation_id=conversation.id,
        role="user",
        content=request.message,
        extra_data={"user_id": request.user_id} if request.user_id else {},
    )
    db.add(user_message)

    # Refresh to get IDs
    await db.flush()
    await db.refresh(conversation)
    await db.refresh(user_message)

    # Process with agent
    try:
        chat_service = ChatService(db)
        response_text = await chat_service.process_message(
            agent=agent,
            conversation=conversation,
            user_message=request.message,
        )
    except Exception as e:
        logger.error(f"Error processing message: {e}")
        response_text = "Desculpe, houve um erro ao processar sua mensagem."

    # Save assistant message
    assistant_message = Message(
        conversation_id=conversation.id,
        role="assistant",
        content=response_text,
        extra_data={"agent_id": str(agent_id)},
    )
    db.add(assistant_message)
    await db.commit()

    return ChatResponse(
        message=response_text,
        conversation_id=conversation.id,
        message_id=user_message.id,
        agent_id=agent_id,
    )


@router.get("/{agent_id}/conversations")
async def list_conversations(
    agent_id: UUID,
    skip: int = 0,
    limit: int = 50,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Conversation)
        .where(Conversation.agent_id == agent_id)
        .options(selectinload(Conversation.messages))
        .order_by(Conversation.started_at.desc())
        .offset(skip)
        .limit(limit)
    )
    conversations = result.scalars().all()

    return [
        {
            "id": str(conv.id),
            "agent_id": str(conv.agent_id),
            "channel": conv.channel,
            "user_id": conv.user_id,
            "status": conv.status,
            "messages_count": len(conv.messages),
            "started_at": conv.started_at.isoformat(),
            "ended_at": conv.ended_at.isoformat() if conv.ended_at else None,
        }
        for conv in conversations
    ]


@router.get("/conversations/{conversation_id}/messages")
async def get_conversation_messages(
    conversation_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at)
    )
    messages = result.scalars().all()

    return [
        {
            "id": str(msg.id),
            "conversation_id": str(msg.conversation_id),
            "role": msg.role,
            "content": msg.content,
            "metadata": msg.extra_data,
            "created_at": msg.created_at.isoformat(),
        }
        for msg in messages
    ]
