from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from typing import List
from uuid import UUID

from app.models.database import get_db
from app.models.entities import Agent
from app.models.schemas import (
    AgentCreate, AgentUpdate, AgentResponse, AgentMetrics, DashboardMetrics
)

router = APIRouter()


@router.post("/", response_model=AgentResponse, status_code=status.HTTP_201_CREATED)
async def create_agent(
    agent_data: AgentCreate,
    db: AsyncSession = Depends(get_db)
):
    agent = Agent(
        name=agent_data.name,
        description=agent_data.description,
        niche=agent_data.niche.value,
        system_prompt=agent_data.system_prompt,
        tools=agent_data.tools,
        settings=agent_data.settings,
        knowledge_base_id=agent_data.knowledge_base_id,
        integrations=agent_data.integrations,
    )
    db.add(agent)
    await db.commit()
    await db.refresh(agent)
    return agent


@router.get("/", response_model=List[AgentResponse])
async def list_agents(
    skip: int = 0,
    limit: int = 100,
    status: str = None,
    db: AsyncSession = Depends(get_db)
):
    query = select(Agent)

    if status:
        query = query.where(Agent.status == status)

    query = query.offset(skip).limit(limit).order_by(Agent.created_at.desc())
    result = await db.execute(query)
    agents = result.scalars().all()
    return agents


@router.get("/{agent_id}", response_model=AgentResponse)
async def get_agent(
    agent_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()

    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    return agent


@router.put("/{agent_id}", response_model=AgentResponse)
async def update_agent(
    agent_id: UUID,
    agent_data: AgentUpdate,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()

    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    update_data = agent_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if hasattr(agent, field):
            setattr(agent, field, value)

    await db.commit()
    await db.refresh(agent)
    return agent


@router.delete("/{agent_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_agent(
    agent_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()

    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    await db.delete(agent)
    await db.commit()


@router.get("/{agent_id}/metrics", response_model=AgentMetrics)
async def get_agent_metrics(
    agent_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    # Check agent exists
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    # Get conversation count
    from app.models.entities import Conversation, Message
    from sqlalchemy import select, func
    from datetime import datetime, timedelta

    # Total conversations
    conv_result = await db.execute(
        select(func.count(Conversation.id)).where(Conversation.agent_id == agent_id)
    )
    total_conversations = conv_result.scalar() or 0

    # Total messages
    msg_result = await db.execute(
        select(func.count(Message.id))
        .join(Conversation)
        .where(Conversation.agent_id == agent_id)
    )
    total_messages = msg_result.scalar() or 0

    # Active sessions
    active_result = await db.execute(
        select(func.count(Conversation.id))
        .where(Conversation.agent_id == agent_id)
        .where(Conversation.status == "active")
    )
    active_sessions = active_result.scalar() or 0

    return AgentMetrics(
        total_conversations=total_conversations,
        total_messages=total_messages,
        avg_response_time_ms=0.0,  # Would need to calculate from message timestamps
        success_rate=0.0,  # Would need feedback tracking
        active_sessions=active_sessions,
    )


@router.get("/stats/dashboard", response_model=DashboardMetrics)
async def get_dashboard_metrics(db: AsyncSession = Depends(get_db)):
    # Total agents
    total_result = await db.execute(select(func.count(Agent.id)))
    total_agents = total_result.scalar() or 0

    # Active agents
    active_result = await db.execute(
        select(func.count(Agent.id)).where(Agent.status == "active")
    )
    active_agents = active_result.scalar() or 0

    # Today's conversations
    from datetime import datetime
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    conv_result = await db.execute(
        select(func.count(Conversation.id))
        .where(Conversation.started_at >= today_start)
    )
    total_conversations_today = conv_result.scalar() or 0

    # Today's messages
    from app.models.entities import Message
    msg_result = await db.execute(
        select(func.count(Message.id))
        .join(Conversation)
        .where(Conversation.started_at >= today_start)
    )
    total_messages_today = msg_result.scalar() or 0

    return DashboardMetrics(
        total_agents=total_agents,
        active_agents=active_agents,
        total_conversations_today=total_conversations_today,
        total_messages_today=total_messages_today,
        avg_response_time_ms=0.0,
    )


# ==========================================
# System Prompt Presets
# ==========================================

@router.get("/presets/system-prompts")
async def get_system_prompt_presets():
    """Get available system prompt presets."""
    presets = {
        "especialista_vendas": {
            "name": "Especialista em Vendas",
            "description": "Atendimento completo: solar, piscinas, aquecimento. Qualification, orçamento e fechamento.",
            "category": "vendas"
        },
        "atendente_suporte": {
            "name": "Atendente de Suporte",
            "description": "Suporte técnico para produtos e serviços.",
            "category": "suporte"
        },
        "assistente_geral": {
            "name": "Assistente Geral",
            "description": "Atendimento geral com foco em resolver dúvidas.",
            "category": "geral"
        }
    }

    return presets


@router.get("/presets/system-prompts/{preset_id}")
async def get_preset_prompt(preset_id: str):
    """Get the full system prompt for a preset."""
    try:
        from app.services.system_prompts.especialista_vendas import SYSTEM_PROMPT
        prompts = {
            "especialista_vendas": SYSTEM_PROMPT,
            "atendente_suporte": """Você é um atendente de suporte técnico prestativo e eficiente.

Sua missão é ajudar os clientes a resolver problemas rapidamente.

Regras:
1. Seja claro e objetivo
2. Peça informações necessárias para diagnosticaro problema
3. Forneça soluções passo a passo quando possível
4. Se não souber a resposta, diga que vai pesquisar e retorna
5. Mantenha tom profissional mas amigável

Produtos/Serviços que você dá suporte:
- Sistemas de energia solar
- Pis
cinas e sistemas de aquecimento
- Equipamentos e instalações

Sempre pergunte se a solução funcionou.""",
            "assistente_geral": """Você é um assistente virtual prestativo e amigável.

Sua missão é ajudar os usuários com suas dúvidas e necessidades do dia a dia.

Regras:
1. Seja útil e prestativo
2. Use linguagem simples e acessível
3. Seja paciente e compreensivo
4. Quando não souber, seja honesto
5. Faça o possível para ajudar

Se a pergunta estiver fora do seu alcance, direcione para um atendimento humano."""
        }

        if preset_id not in prompts:
            raise HTTPException(status_code=404, detail="Preset not found")

        return {
            "id": preset_id,
            "prompt": prompts[preset_id]
        }

    except ImportError:
        raise HTTPException(status_code=500, detail="Error loading preset")
