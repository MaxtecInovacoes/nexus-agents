from typing import Dict, Any, List, Optional
from uuid import UUID
import logging
import os

from app.core.config import get_settings
from app.agents.base import create_agent, AgentBase

settings = get_settings()
logger = logging.getLogger(__name__)


class AgentManager:
    """
    Central manager for all agent instances.
    Uses Claude Agent SDK for AI processing.
    """

    def __init__(self):
        self.agents: Dict[str, AgentBase] = {}
        self.sessions: Dict[str, Dict[str, Any]] = {}

    def get_or_create_agent(
        self,
        agent_id: UUID,
        name: str,
        system_prompt: str,
        agent_type: str = "customizado",
        tools: List[str] = None,
        settings: Dict[str, Any] = None,
    ) -> AgentBase:
        """Get existing agent or create new one"""
        agent_key = str(agent_id)

        if agent_key not in self.agents:
            self.agents[agent_key] = create_agent(
                agent_type=agent_type,
                agent_id=agent_id,
                name=name,
                system_prompt=system_prompt,
                tools=tools,
                settings=settings,
            )

        return self.agents[agent_key]

    async def chat(
        self,
        agent_id: UUID,
        system_prompt: str,
        message: str,
        history: List[Dict[str, str]] = None,
        tools: List[str] = None,
        settings: Dict[str, Any] = None,
        agent_type: str = "customizado",
    ) -> str:
        """
        Process a chat message through the agent.
        Uses Claude Agent SDK for AI processing.
        """
        try:
            # Try to use Claude Agent SDK
            return await self._chat_with_sdk(
                agent_id=agent_id,
                system_prompt=system_prompt,
                message=message,
                history=history,
                tools=tools,
                settings=settings,
            )
        except ImportError:
            logger.warning("Claude Agent SDK not available, using fallback")
            return await self._chat_fallback(
                system_prompt=system_prompt,
                message=message,
                history=history,
            )

    async def _chat_with_sdk(
        self,
        agent_id: UUID,
        system_prompt: str,
        message: str,
        history: List[Dict[str, str]] = None,
        tools: List[str] = None,
        settings: Dict[str, Any] = None,
    ) -> str:
        """Use Claude Agent SDK for chat"""
        try:
            from claude_agent_sdk import query, ClaudeAgentOptions

            # Build messages for SDK
            messages = []
            if history:
                messages.extend(history)
            messages.append({"role": "user", "content": message})

            # Build system prompt
            full_system = system_prompt
            if settings:
                if settings.get("memory_enabled"):
                    full_system += "\n\nImportante: Lembre-se de informações importantes durante a conversa para contexto futuro."

            # Determine allowed tools
            allowed_tools = ["Read", "Write", "Bash", "Glob", "Grep"]
            if "websearch" in (tools or []):
                allowed_tools.extend(["WebSearch", "WebFetch"])

            # Make SDK call
            options = ClaudeAgentOptions(
                allowed_tools=allowed_tools,
                max_tokens=settings.get("max_tokens", 4096) if settings else 4096,
            )

            response_text = ""
            async for msg in query(
                prompt=message,
                options=options,
            ):
                if hasattr(msg, "result"):
                    response_text += str(msg.result)

            return response_text or "Mensagem processada."

        except Exception as e:
            logger.error(f"Error in SDK chat: {e}")
            raise

    async def _chat_fallback(
        self,
        system_prompt: str,
        message: str,
        history: List[Dict[str, str]] = None,
    ) -> str:
        """Fallback chat using direct Anthropic API"""
        try:
            import anthropic

            client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

            # Build messages
            messages = []
            if history:
                for h in history:
                    messages.append({
                        "role": h["role"],
                        "content": h["content"]
                    })
            messages.append({"role": "user", "content": message})

            response = client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=1024,
                system=system_prompt,
                messages=messages,
            )

            return response.content[0].text

        except Exception as e:
            logger.error(f"Error in fallback chat: {e}")
            return f"Erro ao processar mensagem: {str(e)}"

    def create_session(
        self,
        session_id: str,
        agent_id: UUID,
        user_id: Optional[str] = None,
        metadata: Dict[str, Any] = None,
    ):
        """Create a new chat session"""
        self.sessions[session_id] = {
            "agent_id": agent_id,
            "user_id": user_id,
            "metadata": metadata or {},
            "messages": [],
            "created_at": None,  # Would use datetime
        }

    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get session by ID"""
        return self.sessions.get(session_id)

    def add_message_to_session(
        self,
        session_id: str,
        role: str,
        content: str,
    ):
        """Add message to session history"""
        if session_id in self.sessions:
            self.sessions[session_id]["messages"].append({
                "role": role,
                "content": content,
            })

    def clear_session(self, session_id: str):
        """Clear session history"""
        if session_id in self.sessions:
            self.sessions[session_id]["messages"] = []

    def remove_agent(self, agent_id: UUID):
        """Remove agent from manager"""
        agent_key = str(agent_id)
        if agent_key in self.agents:
            del self.agents[agent_key]


# Global agent manager instance
agent_manager = AgentManager()
