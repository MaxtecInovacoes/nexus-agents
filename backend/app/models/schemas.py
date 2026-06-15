from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List, Dict, Any, Literal
from datetime import datetime
from uuid import UUID, uuid4
from enum import Enum


# ============== Enums ==============

class AgentNiche(str, Enum):
    VENDAS = "vendas"
    SUPORTE = "suporte"
    ATENDIMENTO = "atendimento"
    CUSTOMIZADO = "customizado"


class AgentStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    TRAINING = "training"


class ChannelType(str, Enum):
    WEB = "web"
    SLACK = "slack"
    WHATSAPP = "whatsapp"
    DISCORD = "discord"
    TELEGRAM = "telegram"


class MessageRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class IntegrationStatus(str, Enum):
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"
    ERROR = "error"


# ============== Agent Schemas ==============

class AgentBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    niche: AgentNiche = AgentNiche.CUSTOMIZADO
    system_prompt: str
    tools: List[str] = Field(default_factory=list)
    settings: Dict[str, Any] = Field(default_factory=dict)


class AgentCreate(AgentBase):
    knowledge_base_id: Optional[UUID] = None
    integrations: List[str] = Field(default_factory=list)


class AgentUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = None
    system_prompt: Optional[str] = None
    tools: Optional[List[str]] = None
    settings: Optional[Dict[str, Any]] = None
    status: Optional[AgentStatus] = None
    knowledge_base_id: Optional[UUID] = None
    integrations: Optional[List[str]] = None


class AgentResponse(AgentBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    status: AgentStatus
    created_at: datetime
    updated_at: datetime
    knowledge_base_id: Optional[UUID] = None
    integrations: List[str] = []


# ============== Message Schemas ==============

class MessageBase(BaseModel):
    content: str
    role: MessageRole = MessageRole.USER


class MessageCreate(MessageBase):
    metadata: Optional[Dict[str, Any]] = None


class MessageResponse(MessageBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    conversation_id: UUID
    metadata: Dict[str, Any] = {}
    created_at: datetime


# ============== Conversation Schemas ==============

class ConversationBase(BaseModel):
    channel: ChannelType = ChannelType.WEB
    user_id: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ConversationCreate(ConversationBase):
    agent_id: UUID


class ConversationResponse(ConversationBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    agent_id: UUID
    status: str
    messages_count: int = 0
    started_at: datetime
    ended_at: Optional[datetime] = None


class ChatRequest(BaseModel):
    message: str
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class ChatResponse(BaseModel):
    message: str
    conversation_id: UUID
    message_id: UUID
    agent_id: UUID
    metadata: Optional[Dict[str, Any]] = None


# ============== Knowledge Base Schemas ==============

class DocumentBase(BaseModel):
    title: str
    content: str
    metadata: Dict[str, Any] = Field(default_factory=dict)


class DocumentCreate(DocumentBase):
    chunked: bool = False


class DocumentResponse(DocumentBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    knowledge_base_id: UUID
    chunk_count: int = 0
    created_at: datetime


class KnowledgeBaseBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None


class KnowledgeBaseCreate(KnowledgeBaseBase):
    pass


class KnowledgeBaseResponse(KnowledgeBaseBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    document_count: int = 0
    created_at: datetime
    updated_at: datetime


class KnowledgeSearchRequest(BaseModel):
    query: str
    top_k: int = 5


class KnowledgeSearchResult(BaseModel):
    content: str
    score: float
    metadata: Dict[str, Any]


# ============== Memory Schemas ==============

class MemoryBase(BaseModel):
    content: str
    scope: str = "/"
    importance: float = Field(default=0.5, ge=0.0, le=1.0)
    categories: List[str] = Field(default_factory=list)


class MemoryCreate(MemoryBase):
    agent_id: Optional[UUID] = None
    user_id: Optional[str] = None


class MemoryResponse(MemoryBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    agent_id: Optional[UUID] = None
    user_id: Optional[str] = None
    embedding: Optional[List[float]] = None
    created_at: datetime


# ============== Integration Schemas ==============

class IntegrationConfig(BaseModel):
    webhook_url: Optional[str] = None
    bot_token: Optional[str] = None
    api_key: Optional[str] = None
    extra: Dict[str, Any] = Field(default_factory=dict)


class IntegrationCreate(BaseModel):
    type: Literal["slack", "whatsapp", "discord", "telegram"]
    config: IntegrationConfig


class IntegrationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    type: str
    status: IntegrationStatus
    config: Dict[str, Any] = {}
    created_at: datetime
    updated_at: datetime


# ============== Analytics Schemas ==============

class AgentMetrics(BaseModel):
    total_conversations: int = 0
    total_messages: int = 0
    avg_response_time_ms: float = 0.0
    success_rate: float = 0.0
    active_sessions: int = 0


class DashboardMetrics(BaseModel):
    total_agents: int = 0
    active_agents: int = 0
    total_conversations_today: int = 0
    total_messages_today: int = 0
    avg_response_time_ms: float = 0.0
