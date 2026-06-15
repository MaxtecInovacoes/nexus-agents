from typing import Dict, Any, List, Optional
from uuid import UUID
import logging

logger = logging.getLogger(__name__)


class AgentBase:
    """Base class for all agents"""

    def __init__(
        self,
        agent_id: UUID,
        name: str,
        system_prompt: str,
        tools: List[str] = None,
        settings: Dict[str, Any] = None,
    ):
        self.agent_id = agent_id
        self.name = name
        self.system_prompt = system_prompt
        self.tools = tools or []
        self.settings = settings or {}
        self.conversation_history = []

    def add_to_history(self, role: str, content: str):
        """Add message to conversation history"""
        self.conversation_history.append({
            "role": role,
            "content": content
        })

    def clear_history(self):
        """Clear conversation history"""
        self.conversation_history = []

    def get_context_window(self, max_messages: int = 20) -> List[Dict]:
        """Get recent messages for context window"""
        return self.conversation_history[-max_messages:]

    def get_tools_config(self) -> Dict[str, bool]:
        """Get tool configuration from settings"""
        return {
            "websearch": "websearch" in self.tools,
            "calculator": "calculator" in self.tools,
            "database": "database" in self.tools,
            "file_read": "file_read" in self.tools,
            "file_write": "file_write" in self.tools,
            "code_execution": "code_execution" in self.tools,
        }

    def get_model_config(self) -> Dict[str, Any]:
        """Get model configuration from settings"""
        return {
            "max_tokens": self.settings.get("max_tokens", 4096),
            "temperature": self.settings.get("temperature", 0.7),
            "top_p": self.settings.get("top_p", 0.9),
        }

    def get_iteration_limit(self) -> int:
        """Get maximum iterations for agent loop"""
        return self.settings.get("max_iterations", 10)

    def should_continue(self, iteration: int) -> bool:
        """Determine if agent should continue iterating"""
        return iteration < self.get_iteration_limit()


class SalesAgent(AgentBase):
    """Specialized agent for sales tasks"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.lead_stage = "initial"
        self.qualified = False

    def qualify_lead(self, message: str) -> bool:
        """Simple lead qualification based on message content"""
        qualification_keywords = [
            "interessado", "preciso", "quero", "budget", "demanda",
            "comprar", "contratar", "implementar", "solução"
        ]
        return any(kw in message.lower() for kw in qualification_keywords)

    def get_sales_prompt_addition(self) -> str:
        """Get sales-specific prompt additions"""
        return """
Você é um especialista em vendas. Seu objetivo é:
1. Qualificar o lead fazendo perguntas estratégicas
2. Identificar dor e necessidade
3. Apresentar soluções adequadas
4. Superar objeções
5. Fechar a venda

Mantenha um tom profissional, consultivo e focado em valor.
"""


class SupportAgent(AgentBase):
    """Specialized agent for customer support"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.ticket_created = False

    def classify_issue(self, message: str) -> str:
        """Classify support issue type"""
        technical_keywords = ["bug", "erro", "não funciona", "problema", "falha"]
        billing_keywords = ["cobrar", "fatura", "pagamento", "charge"]
        general_keywords = ["como", "onde", "o que", "quando", "pergunta"]

        msg_lower = message.lower()

        if any(kw in msg_lower for kw in technical_keywords):
            return "technical"
        elif any(kw in msg_lower for kw in billing_keywords):
            return "billing"
        else:
            return "general"

    def get_support_prompt_addition(self) -> str:
        """Get support-specific prompt additions"""
        return """
Você é um especialista em suporte ao cliente. Seu objetivo é:
1. Resolver problemas de forma eficiente
2. Fornecer informações claras e precisas
3. Manter calma e profissionalismo
4. Escalar quando necessário

Para problemas técnicos, colete informações relevantes.
Para billing, verifique histórico e políticas.
"""


class GeneralAgent(AgentBase):
    """General purpose agent"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def get_general_prompt_addition(self) -> str:
        """Get general-purpose prompt additions"""
        return """
Você é um assistente virtual prestativo e amigável.
Forneça respostas úteis, precisas e relevantes.
"""


# Agent factory
def create_agent(agent_type: str, **kwargs) -> AgentBase:
    """Factory function to create agents by type"""

    agents = {
        "vendas": SalesAgent,
        "suporte": SupportAgent,
        "atendimento": SupportAgent,  # Reuse support agent
        "customizado": GeneralAgent,
    }

    agent_class = agents.get(agent_type, GeneralAgent)
    return agent_class(**kwargs)
