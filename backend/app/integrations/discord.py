from typing import Dict, Any
import httpx
import logging

from app.integrations.base import BaseIntegration
from app.core.config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)


class DiscordIntegration(BaseIntegration):
    """
    Discord integration using Discord Webhooks and Bot API.
    """

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.webhook_url = config.get("webhook_url")
        self.bot_token = config.get("bot_token")
        self.application_id = config.get("application_id")
        self.api_base = "https://discord.com/api/v10"

    async def test_connection(self) -> bool:
        """Test Discord API connection"""
        if not self.bot_token:
            # Test webhook
            if self.webhook_url:
                try:
                    async with httpx.AsyncClient() as client:
                        response = await client.get(
                            self.webhook_url.rsplit("/", 2)[0],
                            headers={"Authorization": f"Bot {self.bot_token}"}
                        )
                        return response.status_code == 200
                except:
                    pass
            return False

        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.api_base}/users/@me",
                    headers={"Authorization": f"Bot {self.bot_token}"}
                )
                return response.status_code == 200
        except Exception as e:
            logger.error(f"Discord API test failed: {e}")
            return False

    async def send_message(
        self,
        channel_id: str,
        text: str,
        embed: Dict = None,
        components: list = None,
    ) -> bool:
        """Send a Discord message"""
        try:
            if self.webhook_url:
                # Use webhook
                payload = {"content": text}
                if embed:
                    payload["embeds"] = [embed]

                async with httpx.AsyncClient() as client:
                    response = await client.post(
                        self.webhook_url,
                        json=payload
                    )
                    return response.status_code in [200, 204]

            if not self.bot_token:
                logger.error("No Discord credentials configured")
                return False

            # Use bot API
            payload = {"content": text}
            if embed:
                payload["embeds"] = [embed]
            if components:
                payload["components"] = components

            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.api_base}/channels/{channel_id}/messages",
                    headers={"Authorization": f"Bot {self.bot_token}"},
                    json=payload
                )
                return response.status_code == 200

        except Exception as e:
            logger.error(f"Error sending Discord message: {e}")
            return False

    async def send_embed(
        self,
        channel_id: str,
        title: str,
        description: str,
        color: int = 0x5865F2,
        fields: list = None,
    ) -> bool:
        """Send a rich embed message"""
        embed = {
            "title": title,
            "description": description,
            "color": color,
        }

        if fields:
            embed["fields"] = [
                {"name": f["name"], "value": f["value"], "inline": f.get("inline", False)}
                for f in fields
            ]

        return await self.send_message(channel_id, "", embed=embed)

    async def receive_webhook(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Process incoming Discord webhook payload"""
        return {
            "user": payload.get("author", {}).get("username"),
            "user_id": payload.get("author", {}).get("id"),
            "text": payload.get("content"),
            "channel_id": payload.get("channel_id"),
            "guild_id": payload.get("guild_id"),
            "message_id": payload.get("id"),
            "metadata": {
                "attachments": payload.get("attachments", []),
                "embeds": payload.get("embeds", []),
            }
        }

    def format_message(self, text: str, **kwargs) -> str:
        """Format message with Discord markdown"""
        formatted = text
        formatted = formatted.replace("**", "**")  # Bold
        formatted = formatted.replace("*", "*")    # Italic
        formatted = formatted.replace("`", "`")  # Code
        formatted = formatted.replace("__", "__") # Underline
        formatted = formatted.replace("~~", "~~") # Strikethrough
        return formatted

    async def create_webhook(self, channel_id: str, name: str) -> str:
        """Create a webhook for a channel"""
        if not self.bot_token:
            return None

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.api_base}/channels/{channel_id}/webhooks",
                    headers={"Authorization": f"Bot {self.bot_token}"},
                    json={"name": name}
                )
                data = response.json()
                return data.get("token")
        except Exception as e:
            logger.error(f"Error creating Discord webhook: {e}")
            return None
