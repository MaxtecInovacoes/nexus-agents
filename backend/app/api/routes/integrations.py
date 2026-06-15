from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List
from uuid import UUID
import logging

from app.models.database import get_db
from app.models.entities import Integration
from app.models.schemas import IntegrationCreate, IntegrationResponse

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/", response_model=IntegrationResponse, status_code=201)
async def create_integration(
    integration_data: IntegrationCreate,
    db: AsyncSession = Depends(get_db)
):
    integration = Integration(
        type=integration_data.type,
        name=f"{integration_data.type} Integration",
        config=integration_data.config.model_dump(),
    )
    db.add(integration)
    await db.commit()
    await db.refresh(integration)
    return integration


@router.get("/", response_model=List[IntegrationResponse])
async def list_integrations(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Integration)
        .offset(skip)
        .limit(limit)
        .order_by(Integration.created_at.desc())
    )
    return result.scalars().all()


@router.get("/{integration_id}", response_model=IntegrationResponse)
async def get_integration(
    integration_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Integration).where(Integration.id == integration_id)
    )
    integration = result.scalar_one_or_none()

    if not integration:
        raise HTTPException(status_code=404, detail="Integration not found")

    return integration


@router.delete("/{integration_id}", status_code=204)
async def delete_integration(
    integration_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Integration).where(Integration.id == integration_id)
    )
    integration = result.scalar_one_or_none()

    if not integration:
        raise HTTPException(status_code=404, detail="Integration not found")

    await db.delete(integration)
    await db.commit()


@router.post("/{integration_id}/test")
async def test_integration(
    integration_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Integration).where(Integration.id == integration_id)
    )
    integration = result.scalar_one_or_none()

    if not integration:
        raise HTTPException(status_code=404, detail="Integration not found")

    # Test based on type
    if integration.type == "slack":
        from app.integrations.slack import SlackIntegration
        slack = SlackIntegration(integration.config)
        success = await slack.test_connection()
    elif integration.type == "whatsapp":
        from app.integrations.whatsapp import WhatsAppIntegration
        whatsapp = WhatsAppIntegration(integration.config)
        success = await whatsapp.test_connection()
    else:
        success = True  # Generic test

    return {"success": success}


@router.post("/slack/connect")
async def connect_slack(
    code: str,
    db: AsyncSession = Depends(get_db)
):
    from app.integrations.slack import SlackIntegration
    config = await SlackIntegration.get_oauth_config(code)
    integration = Integration(
        type="slack",
        name="Slack Workspace",
        config=config,
        status="connected",
    )
    db.add(integration)
    await db.commit()
    await db.refresh(integration)
    return integration


@router.post("/whatsapp/configure")
async def configure_whatsapp(
    phone_number_id: str,
    verify_token: str,
    webhook_url: str,
    db: AsyncSession = Depends(get_db)
):
    integration = Integration(
        type="whatsapp",
        name="WhatsApp Business",
        config={
            "phone_number_id": phone_number_id,
            "webhook_url": webhook_url,
        },
        credentials={"verify_token": verify_token},
        status="connected",
    )
    db.add(integration)
    await db.commit()
    await db.refresh(integration)
    return integration
