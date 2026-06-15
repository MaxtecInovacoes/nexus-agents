from typing import Dict, Any, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
import logging

from app.models.entities import Agent, Integration
from app.services.chat_service import ChatService
from app.integrations.slack import SlackIntegration
from app.integrations.whatsapp import WhatsAppIntegration
from app.integrations.telegram import TelegramIntegration

logger = logging.getLogger(__name__)


class WebhookService:
    def __init__(self, db: AsyncSession = None):
        self.db = db

    async def route_message(
        self,
        integration: str,
        channel: str,
        user: str,
        text: str,
        metadata: Dict[str, Any] = None,
    ):
        """Route incoming message to the appropriate agent"""

        try:
            # Find agent for this integration
            if self.db:
                result = await self.db.execute(
                    select(Agent).where(Agent.integrations.contains([integration]))
                )
                agents = result.scalars().all()

                if not agents:
                    logger.warning(f"No agent found for integration: {integration}")
                    return

                agent = agents[0]  # Use first matching agent
            else:
                # Without DB, would need to get agent from config
                logger.warning("No DB connection for webhook service")
                return

            # Create conversation
            from app.models.entities import Conversation, Message
            from datetime import datetime

            conversation = Conversation(
                agent_id=agent.id,
                channel=integration,
                user_id=user,
                metadata=metadata or {},
            )
            self.db.add(conversation)
            await self.db.flush()

            # Save user message
            user_message = Message(
                conversation_id=conversation.id,
                role="user",
                content=text,
                metadata={"source": integration},
            )
            self.db.add(user_message)
            await self.db.commit()

            # Process message
            chat_service = ChatService(self.db)
            response = await chat_service.process_message(
                agent=agent,
                conversation=conversation,
                user_message=text,
            )

            # Save response
            assistant_message = Message(
                conversation_id=conversation.id,
                role="assistant",
                content=response,
            )
            self.db.add(assistant_message)
            await self.db.commit()

            # Send response back to integration
            await self._send_integration_response(
                integration=integration,
                channel=channel,
                text=response,
                metadata=metadata,
            )

        except Exception as e:
            logger.error(f"Error routing message: {e}")

    async def _send_integration_response(
        self,
        integration: str,
        channel: str,
        text: str,
        metadata: Dict[str, Any] = None,
    ):
        """Send response back to the integration platform"""
        try:
            if integration == "slack":
                slack = SlackIntegration({})
                await slack.send_message(channel, text)
            elif integration == "whatsapp":
                whatsapp = WhatsAppIntegration({})
                await whatsapp.send_message(channel, text)
            elif integration == "telegram":
                telegram = TelegramIntegration({})
                await telegram.send_message(int(channel), text)
        except Exception as e:
            logger.error(f"Error sending integration response: {e}")
