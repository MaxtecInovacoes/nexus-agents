// API Types
export interface Agent {
  id: string;
  name: string;
  description?: string;
  niche: 'vendas' | 'suporte' | 'atendimento' | 'customizado';
  system_prompt: string;
  tools: string[];
  settings: Record<string, any>;
  status: 'active' | 'inactive' | 'training';
  knowledge_base_id?: string;
  integrations: string[];
  created_at: string;
  updated_at: string;
}

export interface CreateAgentRequest {
  name: string;
  description?: string;
  niche: 'vendas' | 'suporte' | 'atendimento' | 'customizado';
  system_prompt: string;
  tools?: string[];
  settings?: Record<string, any>;
  knowledge_base_id?: string;
  integrations?: string[];
}

export interface Conversation {
  id: string;
  agent_id: string;
  channel: 'web' | 'slack' | 'whatsapp' | 'discord' | 'telegram';
  user_id?: string;
  status: string;
  messages_count: number;
  started_at: string;
  ended_at?: string;
}

export interface Message {
  id: string;
  conversation_id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  metadata: Record<string, any>;
  created_at: string;
}

export interface ChatRequest {
  message: string;
  user_id?: string;
  session_id?: string;
  metadata?: Record<string, any>;
}

export interface ChatResponse {
  message: string;
  conversation_id: string;
  message_id: string;
  agent_id: string;
}

export interface KnowledgeBase {
  id: string;
  name: string;
  description?: string;
  document_count: number;
  created_at: string;
  updated_at: string;
}

export interface Document {
  id: string;
  title: string;
  source?: string;
  chunk_count: number;
  created_at: string;
}

export interface Integration {
  id: string;
  type: 'slack' | 'whatsapp' | 'discord' | 'telegram';
  name: string;
  status: 'connected' | 'disconnected' | 'error';
  config: Record<string, any>;
  created_at: string;
  updated_at: string;
}

export interface DashboardMetrics {
  total_agents: number;
  active_agents: number;
  total_conversations_today: number;
  total_messages_today: number;
  avg_response_time_ms: number;
}

export interface AgentMetrics {
  total_conversations: number;
  total_messages: number;
  avg_response_time_ms: number;
  success_rate: number;
  active_sessions: number;
}

export interface Memory {
  id: string;
  agent_id?: string;
  user_id?: string;
  scope: string;
  content: string;
  importance: number;
  categories: string[];
  created_at: string;
}
