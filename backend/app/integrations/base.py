from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)


class BaseIntegration(ABC):
    """Base class for all integrations"""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.connected = False

    @abstractmethod
    async def test_connection(self) -> bool:
        """Test if the integration is working"""
        pass

    @abstractmethod
    async def send_message(self, channel: str, text: str) -> bool:
        """Send a message through the integration"""
        pass

    async def receive_webhook(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Process incoming webhook data"""
        return {
            "user": None,
            "text": None,
            "channel": None,
            "metadata": {}
        }

    def format_message(self, text: str, **kwargs) -> str:
        """Format message for the integration platform"""
        return text

    async def disconnect(self):
        """Disconnect the integration"""
        self.connected = False


class IntegrationFactory:
    """Factory for creating integration instances"""

    @staticmethod
    def create(integration_type: str, config: Dict[str, Any]):
        """Create an integration by type"""
        integrations = {
            "slack": SlackIntegration,
            "whatsapp": WhatsAppIntegration,
            "discord": DiscordIntegration,
            "telegram": TelegramIntegration,
        }

        integration_class = integrations.get(integration_type)
        if not integration_class:
            raise ValueError(f"Unknown integration type: {integration_type}")

        return integration_class(config)


# Import for factory
from app.integrations.slack import SlackIntegration
from app.integrations.whatsapp import WhatsAppIntegration
from app.integrations.discord import DiscordIntegration
from app.integrations.telegram import TelegramIntegration
