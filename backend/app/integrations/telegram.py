from typing import Dict, Any
import httpx
import logging

from app.integrations.base import BaseIntegration
from app.core.config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)


class TelegramIntegration(BaseIntegration):
    """
    Telegram integration using Telegram Bot API.
    """

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.bot_token = config.get("bot_token")
        self.api_base = f"https://api.telegram.org/bot{self.bot_token}" if self.bot_token else None

    async def test_connection(self) -> bool:
        """Test Telegram Bot API connection"""
        if not self.bot_token:
            return False

        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(f"{self.api_base}/getMe")
                data = response.json()
                return data.get("ok", False)
        except Exception as e:
            logger.error(f"Telegram API test failed: {e}")
            return False

    async def send_message(
        self,
        chat_id: int,
        text: str,
        parse_mode: str = "Markdown",
        reply_to: int = None,
        keyboard: list = None,
    ) -> bool:
        """Send a Telegram message"""
        if not self.bot_token:
            logger.error("Telegram bot token not configured")
            return False

        try:
            async with httpx.AsyncClient() as client:
                payload = {
                    "chat_id": chat_id,
                    "text": text,
                    "parse_mode": parse_mode,
                }

                if reply_to:
                    payload["reply_to_message_id"] = reply_to

                if keyboard:
                    payload["reply_markup"] = {
                        "keyboard": [[{"text": btn} for btn in row] for row in keyboard],
                        "resize_keyboard": True,
                    }

                response = await client.post(
                    f"{self.api_base}/sendMessage",
                    json=payload
                )
                data = response.json()
                return data.get("ok", False)

        except Exception as e:
            logger.error(f"Error sending Telegram message: {e}")
            return False

    async def send_photo(
        self,
        chat_id: int,
        photo_url: str,
        caption: str = None,
    ) -> bool:
        """Send a photo"""
        if not self.bot_token:
            return False

        try:
            async with httpx.AsyncClient() as client:
                payload = {
                    "chat_id": chat_id,
                    "photo": photo_url,
                }
                if caption:
                    payload["caption"] = caption

                response = await client.post(
                    f"{self.api_base}/sendPhoto",
                    json=payload
                )
                data = response.json()
                return data.get("ok", False)
        except Exception as e:
            logger.error(f"Error sending Telegram photo: {e}")
            return False

    async def send_buttons(
        self,
        chat_id: int,
        text: str,
        buttons: list,
        parse_mode: str = "Markdown",
    ) -> bool:
        """Send message with inline keyboard buttons"""
        if not self.bot_token:
            return False

        try:
            async with httpx.AsyncClient() as client:
                payload = {
                    "chat_id": chat_id,
                    "text": text,
                    "parse_mode": parse_mode,
                    "reply_markup": {
                        "inline_keyboard": [[
                            {"text": btn["text"], "url": btn["url"]}
                            if "url" in btn
                            else {"text": btn["text"], "callback_data": btn.get("callback", btn["text"])}
                            for btn in row
                        ] for row in buttons]
                    }
                }

                response = await client.post(
                    f"{self.api_base}/sendMessage",
                    json=payload
                )
                data = response.json()
                return data.get("ok", False)
        except Exception as e:
            logger.error(f"Error sending Telegram buttons: {e}")
            return False

    async def receive_webhook(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Process incoming Telegram update"""
        message = payload.get("message", {})
        if not message:
            return {"skip": True}

        return {
            "user": message.get("from", {}).get("username"),
            "user_id": message.get("from", {}).get("id"),
            "text": message.get("text") or message.get("caption"),
            "chat_id": message.get("chat", {}).get("id"),
            "message_id": message.get("message_id"),
            "metadata": {
                "chat_type": message.get("chat", {}).get("type"),
                "entities": message.get("entities", []),
            }
        }

    def format_message(self, text: str, **kwargs) -> str:
        """Format message for Telegram"""
        # Telegram supports HTML or Markdown
        formatted = text
        # Convert common markdown to Telegram format
        return formatted

    async def set_webhook(self, webhook_url: str) -> bool:
        """Set webhook URL for the bot"""
        if not self.bot_token:
            return False

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.api_base}/setWebhook",
                    json={"url": webhook_url}
                )
                data = response.json()
                return data.get("ok", False)
        except Exception as e:
            logger.error(f"Error setting Telegram webhook: {e}")
            return False

    async def get_updates(self, offset: int = None, limit: int = 100) -> list:
        """Get updates (polling mode)"""
        if not self.bot_token:
            return []

        try:
            async with httpx.AsyncClient() as client:
                payload = {"limit": limit}
                if offset:
                    payload["offset"] = offset

                response = await client.get(
                    f"{self.api_base}/getUpdates",
                    params=payload
                )
                data = response.json()
                if data.get("ok"):
                    return data.get("result", [])
                return []
        except Exception as e:
            logger.error(f"Error getting Telegram updates: {e}")
            return []
