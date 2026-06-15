from typing import Dict, Any, Optional
import httpx
import logging

from app.integrations.base import BaseIntegration
from app.core.config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)


class SlackIntegration(BaseIntegration):
    """
    Slack integration for receiving and sending messages.
    """

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.bot_token = config.get("bot_token")
        self.webhook_url = config.get("webhook_url")
        self.workspace_id = config.get("workspace_id")
        self.api_base = "https://slack.com/api"

    async def test_connection(self) -> bool:
        """Test Slack API connection"""
        if not self.bot_token:
            # Try webhook test
            if self.webhook_url:
                try:
                    async with httpx.AsyncClient() as client:
                        response = await client.post(
                            self.webhook_url,
                            json={"text": "Test connection from Nexus Agents"}
                        )
                        return response.status_code == 200
                except Exception as e:
                    logger.error(f"Slack webhook test failed: {e}")
                    return False
            return False

        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.api_base}/auth.test",
                    headers={"Authorization": f"Bearer {self.bot_token}"}
                )
                data = response.json()
                return data.get("ok", False)
        except Exception as e:
            logger.error(f"Slack API test failed: {e}")
            return False

    async def send_message(
        self,
        channel: str,
        text: str,
        thread_ts: Optional[str] = None,
    ) -> bool:
        """Send a message to a Slack channel"""
        try:
            if self.webhook_url and not self.bot_token:
                # Use incoming webhook
                async with httpx.AsyncClient() as client:
                    payload = {"text": text}
                    if thread_ts:
                        payload["thread_ts"] = thread_ts
                    response = await client.post(self.webhook_url, json=payload)
                    return response.status_code == 200

            if not self.bot_token:
                logger.error("No Slack token configured")
                return False

            async with httpx.AsyncClient() as client:
                payload = {
                    "channel": channel,
                    "text": text,
                }
                if thread_ts:
                    payload["thread_ts"] = thread_ts

                response = await client.post(
                    f"{self.api_base}/chat.postMessage",
                    headers={"Authorization": f"Bearer {self.bot_token}"},
                    json=payload
                )
                data = response.json()
                return data.get("ok", False)

        except Exception as e:
            logger.error(f"Error sending Slack message: {e}")
            return False

    async def receive_webhook(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Process incoming Slack webhook payload"""
        event = payload.get("event", {})

        # Ignore bot messages
        if event.get("bot_id"):
            return {"skip": True}

        return {
            "user": event.get("user"),
            "text": event.get("text"),
            "channel": event.get("channel"),
            "thread_ts": event.get("thread_ts"),
            "ts": event.get("ts"),
            "metadata": payload.get("team_id", {})
        }

    def format_message(self, text: str, **kwargs) -> str:
        """Format message with Slack markdown"""
        # Convert basic markdown to Slack mrkdwn
        formatted = text
        formatted = formatted.replace("**", "*")  # Bold
        formatted = formatted.replace("__", "_")   # Italic
        return formatted

    @staticmethod
    async def get_oauth_config(code: str) -> Dict[str, Any]:
        """Exchange OAuth code for access token"""
        # Would need client_id and client_secret from config
        # This is a simplified version
        return {
            "oauth_code": code,
            "message": "OAuth config would be retrieved from Slack API"
        }

    async def list_channels(self) -> list:
        """List available Slack channels"""
        if not self.bot_token:
            return []

        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.api_base}/conversations.list",
                    headers={"Authorization": f"Bearer {self.bot_token}"}
                )
                data = response.json()
                if data.get("ok"):
                    return [
                        {"id": ch["id"], "name": ch["name"]}
                        for ch in data.get("channels", [])
                    ]
                return []
        except Exception as e:
            logger.error(f"Error listing Slack channels: {e}")
            return []
