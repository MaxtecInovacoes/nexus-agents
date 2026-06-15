from fastapi import APIRouter, Request, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
from typing import Dict, Any
import logging
import hmac
import hashlib

from app.core.config import get_settings

router = APIRouter()
logger = logging.getLogger(__name__)
settings = get_settings()


# ==========================================
# WPP Bridge endpoints (local WhatsApp Web) - ANTES das rotas genéricas!
# ==========================================

@router.post("/whatsapp-bridge")
async def receive_wpp_bridge_message(request: Request):
    """Receive message from local WhatsApp bridge (real-time)"""
    try:
        data = await request.json()
        from_number = data.get("from", "")
        from_name = data.get("fromName", "Desconhecido")
        body = data.get("body", "")
        timestamp = data.get("timestamp")
        chat_id = data.get("chatId", "")
        chat_name = data.get("chatName", "")
        has_media = data.get("hasMedia", False)
        bot_number = data.get("botNumber", "")  # Our WhatsApp number

        if not body:
            return JSONResponse(content={"status": "skipped", "reason": "empty_body"})

        # Check if message should be processed (loop prevention)
        from app.services.wpp_dump_service import MessageLoopPrevention
        if not MessageLoopPrevention.should_process(from_number, body, bot_number):
            logger.info(f"WPP Bridge: Mensagem ignorada (duplicado ou própria) de {from_name}")
            return JSONResponse(content={"status": "ignored", "reason": "duplicate_or_bot_message"})

        logger.info(f"WPP Bridge: Mensagem de {from_name} ({from_number})")

        # Processar mensagem
        await process_whatsapp_message(
            from_number=from_number,
            text=body,
            msg_id=f"wpp_{timestamp}",
        )

        return JSONResponse(content={"status": "ok"})
    except Exception as e:
        logger.error(f"Erro no webhook WPP Bridge: {e}")
        return JSONResponse(status_code=500, content={"error": str(e)})


@router.post("/whatsapp-bridge/dump")
async def dump_wpp_bridge_message(request: Request, background_tasks: BackgroundTasks):
    """Receive messages from dump (batch import with deduplication)"""
    try:
        data = await request.json()
        messages = data.get("messages", [data])  # Aceita array ou objeto único

        from app.services.wpp_dump_service import WPPDumpService
        from app.models.database import get_db

        async def process_batch():
            async for db in get_db():
                service = WPPDumpService(db)
                for msg in messages:
                    from_number = msg.get("from", "")
                    from_name = msg.get("fromName", "Desconhecido")
                    body = msg.get("body", "")
                    timestamp = msg.get("timestamp", 0)
                    chat_id = msg.get("chatId", from_number)
                    chat_name = msg.get("chatName", "")
                    is_group = msg.get("isGroup", False)

                    if body:
                        await service.save_message(
                            from_number=from_number,
                            from_name=from_name,
                            body=body,
                            timestamp=timestamp,
                            chat_id=chat_id,
                            chat_name=chat_name,
                            is_group=is_group,
                        )
                break

        background_tasks.add_task(process_batch)
        return JSONResponse(content={"status": "ok", "queued": len(messages)})
    except Exception as e:
        logger.error(f"Erro no dump WPP Bridge: {e}")
        return JSONResponse(status_code=500, content={"error": str(e)})


# ==========================================
# Webhooks genéricos (WhatsApp Business API, Slack, etc)
# ==========================================

@router.post("/{integration_type}")
async def receive_webhook(
    integration_type: str,
    request: Request,
    background_tasks: BackgroundTasks,
):
    body = await request.body()
    headers = dict(request.headers)

    logger.info(f"Received webhook from {integration_type}")

    try:
        if integration_type == "slack":
            return await handle_slack_webhook(body, headers, background_tasks)
        elif integration_type == "whatsapp":
            return await handle_whatsapp_webhook(body, headers, background_tasks)
        elif integration_type == "discord":
            return await handle_discord_webhook(body, headers, background_tasks)
        elif integration_type == "telegram":
            return await handle_telegram_webhook(body, headers, background_tasks)
        else:
            raise HTTPException(status_code=404, detail="Integration type not found")
    except Exception as e:
        logger.error(f"Webhook error: {e}")
        return JSONResponse(status_code=400, content={"error": str(e)})


async def handle_slack_webhook(
    body: bytes,
    headers: Dict[str, str],
    background_tasks: BackgroundTasks,
):
    import json
    data = json.loads(body)

    if data.get("type") == "url_verification":
        return JSONResponse(content={"challenge": data.get("challenge")})

    if "event" in data:
        event = data["event"]
        if event.get("type") == "message" and not event.get("subtype"):
            background_tasks.add_task(
                process_slack_message,
                channel=event.get("channel"),
                user=event.get("user"),
                text=event.get("text"),
                ts=event.get("ts"),
            )

    return JSONResponse(content={"status": "ok"})


async def handle_whatsapp_webhook(
    body: bytes,
    headers: Dict[str, str],
    background_tasks: BackgroundTasks,
):
    import json
    data = json.loads(body)

    if data.get("object") == "whatsapp_business_account":
        for entry in data.get("entry", []):
            for change in entry.get("changes", []):
                value = change.get("value", {})
                if value.get("messages"):
                    for message in value["messages"]:
                        background_tasks.add_task(
                            process_whatsapp_message,
                            from_number=message.get("from"),
                            text=message.get("text", {}).get("body", ""),
                            msg_id=message.get("id"),
                        )

    return JSONResponse(content={"status": "ok"})


async def handle_discord_webhook(
    body: bytes,
    headers: Dict[str, str],
    background_tasks: BackgroundTasks,
):
    import json
    data = json.loads(body)

    if data.get("content") or data.get("embeds"):
        background_tasks.add_task(
            process_discord_message,
            channel_id=data.get("channel_id"),
            user=data.get("author", {}).get("username"),
            content=data.get("content", ""),
        )

    return JSONResponse(content={"status": "ok"})


async def handle_telegram_webhook(
    body: bytes,
    headers: Dict[str, str],
    background_tasks: BackgroundTasks,
):
    import json
    data = json.loads(body)

    if "message" in data:
        msg = data["message"]
        background_tasks.add_task(
            process_telegram_message,
            chat_id=msg.get("chat", {}).get("id"),
            user=msg.get("from", {}).get("username"),
            text=msg.get("text", ""),
        )

    return JSONResponse(content={"status": "ok"})


async def process_slack_message(channel: str, user: str, text: str, ts: str):
    try:
        from app.services.webhook_service import WebhookService
        service = WebhookService()
        await service.route_message(
            integration="slack",
            channel=channel,
            user=user,
            text=text,
            metadata={"ts": ts},
        )
    except Exception as e:
        logger.error(f"Error processing Slack message: {e}")


async def process_whatsapp_message(from_number: str, text: str, msg_id: str):
    try:
        from app.services.webhook_service import WebhookService
        service = WebhookService()
        await service.route_message(
            integration="whatsapp",
            channel=from_number,
            user=from_number,
            text=text,
            metadata={"msg_id": msg_id},
        )
    except Exception as e:
        logger.error(f"Error processing WhatsApp message: {e}")


async def process_discord_message(channel_id: str, user: str, content: str):
    try:
        from app.services.webhook_service import WebhookService
        service = WebhookService()
        await service.route_message(
            integration="discord",
            channel=channel_id,
            user=user,
            text=content,
        )
    except Exception as e:
        logger.error(f"Error processing Discord message: {e}")


async def process_telegram_message(chat_id: int, user: str, text: str):
    try:
        from app.services.webhook_service import WebhookService
        service = WebhookService()
        await service.route_message(
            integration="telegram",
            channel=str(chat_id),
            user=user,
            text=text,
        )
    except Exception as e:
        logger.error(f"Error processing Telegram message: {e}")


@router.get("/{integration_type}")
async def verify_webhook(
    integration_type: str,
    hub_mode: str = None,
    hub_verify_token: str = None,
    hub_challenge: str = None,
):
    if integration_type == "whatsapp":
        if hub_verify_token == "your-verify-token":
            return JSONResponse(content=hub_challenge)
        raise HTTPException(status_code=403, detail="Invalid verification token")

    return JSONResponse(content={"status": "ok"})
