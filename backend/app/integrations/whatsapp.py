from typing import Dict, Any, Optional
import httpx
import logging
import hashlib
import time

from app.integrations.base import BaseIntegration
from app.core.config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)


class WhatsAppIntegration(BaseIntegration):
    """
    WhatsApp integration using WhatsApp Business API / Twilio / Evolution API.
    """

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.phone_number_id = config.get("phone_number_id")
        self.access_token = config.get("access_token")
        self.verify_token = config.get("verify_token")
        self.api_version = config.get("api_version", "v18.0")
        self.api_base = "https://graph.facebook.com"

    async def test_connection(self) -> bool:
        """Test WhatsApp API connection"""
        if not self.access_token or not self.phone_number_id:
            return False

        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.api_base}/{self.api_version}/{self.phone_number_id}",
                    headers={
                        "Authorization": f"Bearer {self.access_token}"
                    }
                )
                return response.status_code == 200
        except Exception as e:
            logger.error(f"WhatsApp API test failed: {e}")
            return False

    async def send_message(
        self,
        phone_number: str,
        text: str,
        reply_to: Optional[str] = None,
    ) -> bool:
        """Send a WhatsApp message"""
        if not self.access_token or not self.phone_number_id:
            logger.error("WhatsApp credentials not configured")
            return False

        try:
            async with httpx.AsyncClient() as client:
                payload = {
                    "messaging_product": "whatsapp",
                    "to": phone_number,
                    "type": "text",
                    "text": {
                        "body": text
                    }
                }

                if reply_to:
                    payload["context"] = {"message_id": reply_to}

                response = await client.post(
                    f"{self.api_base}/{self.api_version}/{self.phone_number_id}/messages",
                    headers={
                        "Authorization": f"Bearer {self.access_token}",
                        "Content-Type": "application/json"
                    },
                    json=payload
                )

                data = response.json()
                return data.get("messages") is not None

        except Exception as e:
            logger.error(f"Error sending WhatsApp message: {e}")
            return False

    async def send_template(
        self,
        phone_number: str,
        template_name: str,
        components: list = None,
    ) -> bool:
        """Send a WhatsApp template message"""
        if not self.access_token or not self.phone_number_id:
            return False

        try:
            async with httpx.AsyncClient() as client:
                payload = {
                    "messaging_product": "whatsapp",
                    "to": phone_number,
                    "type": "template",
                    "template": {
                        "name": template_name,
                        "language": {"code": "pt_BR"}
                    }
                }

                if components:
                    payload["template"]["components"] = components

                response = await client.post(
                    f"{self.api_base}/{self.api_version}/{self.phone_number_id}/messages",
                    headers={
                        "Authorization": f"Bearer {self.access_token}",
                        "Content-Type": "application/json"
                    },
                    json=payload
                )

                return response.status_code == 200

        except Exception as e:
            logger.error(f"Error sending WhatsApp template: {e}")
            return False

    async def receive_webhook(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Process incoming WhatsApp webhook"""
        entry = payload.get("entry", [])
        if not entry:
            return {"skip": True}

        changes = entry[0].get("changes", [])
        if not changes:
            return {"skip": True}

        value = changes[0].get("value", {})
        messages = value.get("messages", [])

        if not messages:
            return {"skip": True}

        message = messages[0]
        return {
            "from": message.get("from"),
            "text": message.get("text", {}).get("body", ""),
            "msg_id": message.get("id"),
            "timestamp": message.get("timestamp"),
            "type": message.get("type"),
            "metadata": {
                "wa_id": value.get("metadata", {}).get("phone_number_id"),
            }
        }

    def format_message(self, text: str, **kwargs) -> str:
        """Format message for WhatsApp"""
        # WhatsApp supports limited formatting
        formatted = text
        formatted = formatted.replace("*", "•")  # Bold
        return formatted

    @staticmethod
    def verify_webhook(
        mode: str,
        token: str,
        verify_token: str,
        challenge: str
    ) -> str:
        """Verify WhatsApp webhook"""
        if mode == "subscribe" and token == verify_token:
            return challenge
        return ""

    async def mark_as_read(self, message_id: str) -> bool:
        """Mark a message as read"""
        if not self.access_token or not self.phone_number_id:
            return False

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.api_base}/{self.api_version}/{self.phone_number_id}/messages",
                    headers={
                        "Authorization": f"Bearer {self.access_token}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "messaging_product": "whatsapp",
                        "status": "read",
                        "message_id": message_id
                    }
                )
                return response.status_code == 200
        except Exception as e:
            logger.error(f"Error marking message as read: {e}")
            return False
