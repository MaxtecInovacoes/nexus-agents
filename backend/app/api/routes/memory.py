from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List, Optional
from uuid import UUID
import logging

from app.models.database import get_db
from app.models.entities import Memory
from app.models.schemas import MemoryCreate, MemoryResponse
from app.agents.memory import MemorySystem

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/", response_model=MemoryResponse, status_code=201)
async def create_memory(
    memory_data: MemoryCreate,
    db: AsyncSession = Depends(get_db)
):
    memory = Memory(
        agent_id=memory_data.agent_id,
        user_id=memory_data.user_id,
        scope=memory_data.scope,
        content=memory_data.content,
        importance=memory_data.importance,
        categories=memory_data.categories,
    )
    db.add(memory)
    await db.commit()
    await db.refresh(memory)
    return memory


@router.get("/", response_model=List[MemoryResponse])
async def list_memories(
    agent_id: Optional[UUID] = None,
    user_id: Optional[str] = None,
    scope: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db)
):
    query = select(Memory)

    if agent_id:
        query = query.where(Memory.agent_id == agent_id)
    if user_id:
        query = query.where(Memory.user_id == user_id)
    if scope:
        query = query.where(Memory.scope.like(f"{scope}%"))

    query = query.offset(skip).limit(limit).order_by(Memory.created_at.desc())
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/search", response_model=List[MemoryResponse])
async def search_memories(
    q: str,
    agent_id: Optional[UUID] = None,
    user_id: Optional[str] = None,
    limit: int = 10,
    db: AsyncSession = Depends(get_db)
):
    memory_system = MemorySystem(db)
    results = await memory_system.search(q, agent_id, user_id, limit)
    return results


@router.get("/{memory_id}", response_model=MemoryResponse)
async def get_memory(
    memory_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Memory).where(Memory.id == memory_id))
    memory = result.scalar_one_or_none()

    if not memory:
        raise HTTPException(status_code=404, detail="Memory not found")

    return memory


@router.delete("/{memory_id}", status_code=204)
async def delete_memory(
    memory_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Memory).where(Memory.id == memory_id))
    memory = result.scalar_one_or_none()

    if not memory:
        raise HTTPException(status_code=404, detail="Memory not found")

    await db.delete(memory)
    await db.commit()


@router.delete("/scope/{scope}", status_code=204)
async def delete_memories_by_scope(
    scope: str,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Memory).where(Memory.scope.like(f"{scope}%"))
    )
    memories = result.scalars().all()

    for memory in memories:
        await db.delete(memory)

    await db.commit()


@router.post("/consolidate")
async def consolidate_memories(
    agent_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    memory_system = MemorySystem(db)
    await memory_system.consolidate(agent_id)
    return {"status": "consolidated"}
