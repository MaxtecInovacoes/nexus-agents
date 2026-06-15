from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List
from uuid import UUID
import os
import logging

from app.models.database import get_db
from app.models.entities import KnowledgeBase, Document, DocumentChunk
from app.models.schemas import (
    KnowledgeBaseCreate, KnowledgeBaseResponse, KnowledgeSearchRequest, KnowledgeSearchResult
)
from app.knowledge.rag import RAGPipeline

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/", response_model=KnowledgeBaseResponse, status_code=201)
async def create_knowledge_base(
    kb_data: KnowledgeBaseCreate,
    db: AsyncSession = Depends(get_db)
):
    kb = KnowledgeBase(
        name=kb_data.name,
        description=kb_data.description,
    )
    db.add(kb)
    await db.commit()
    await db.refresh(kb)
    return kb


@router.get("/", response_model=List[KnowledgeBaseResponse])
async def list_knowledge_bases(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(KnowledgeBase)
        .offset(skip)
        .limit(limit)
        .order_by(KnowledgeBase.created_at.desc())
    )
    return result.scalars().all()


@router.get("/{kb_id}", response_model=KnowledgeBaseResponse)
async def get_knowledge_base(
    kb_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(KnowledgeBase).where(KnowledgeBase.id == kb_id))
    kb = result.scalar_one_or_none()

    if not kb:
        raise HTTPException(status_code=404, detail="Knowledge base not found")

    return kb


@router.delete("/{kb_id}", status_code=204)
async def delete_knowledge_base(
    kb_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(KnowledgeBase).where(KnowledgeBase.id == kb_id))
    kb = result.scalar_one_or_none()

    if not kb:
        raise HTTPException(status_code=404, detail="Knowledge base not found")

    await db.delete(kb)
    await db.commit()


@router.post("/{kb_id}/upload")
async def upload_document(
    kb_id: UUID,
    file: UploadFile = File(...),
    background_tasks: BackgroundTasks = None,
    db: AsyncSession = Depends(get_db)
):
    # Check KB exists
    result = await db.execute(select(KnowledgeBase).where(KnowledgeBase.id == kb_id))
    kb = result.scalar_one_or_none()

    if not kb:
        raise HTTPException(status_code=404, detail="Knowledge base not found")

    # Validate file type
    allowed_types = ["text/plain", "text/markdown", "text/csv", "application/pdf"]
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail=f"File type not allowed. Allowed: {', '.join(allowed_types)}"
        )

    # Read file content
    content = await file.read()
    text_content = content.decode("utf-8", errors="ignore")

    # Create document
    document = Document(
        knowledge_base_id=kb_id,
        title=file.filename,
        content=text_content[:10000],  # Limit content size
        source=file.filename,
        extra_data={"content_type": file.content_type},
    )
    db.add(document)
    await db.flush()

    # Process document in background
    from app.core.config import get_settings
    settings = get_settings()

    async def process_document():
        try:
            rag = RAGPipeline(str(kb_id))
            chunks = await rag.process_document(
                document_id=str(document.id),
                content=text_content,
                metadata={"title": file.filename},
            )

            # Save chunks to database
            async with db.begin():
                for i, chunk in enumerate(chunks):
                    chunk_entity = DocumentChunk(
                        document_id=document.id,
                        content=chunk["content"],
                        chunk_index=i,
                        extra_data=chunk.get("metadata", {}),
                    )
                    db.add(chunk_entity)

                # Update document chunk count
                result = await db.execute(
                    select(Document).where(Document.id == document.id)
                )
                doc = result.scalar_one()
                doc.chunk_count = len(chunks)

            logger.info(f"Document {document.id} processed: {len(chunks)} chunks")
        except Exception as e:
            logger.error(f"Error processing document: {e}")

    # Schedule background processing
    if background_tasks:
        background_tasks.add_task(process_document)
    else:
        await process_document()

    await db.commit()
    await db.refresh(document)

    return {
        "id": str(document.id),
        "title": document.title,
        "status": "processing",
        "message": "Document uploaded. Processing in background.",
    }


@router.get("/{kb_id}/search", response_model=List[KnowledgeSearchResult])
async def search_knowledge_base(
    kb_id: UUID,
    query: str,
    top_k: int = 5,
    db: AsyncSession = Depends(get_db)
):
    rag = RAGPipeline(str(kb_id))
    results = await rag.search(query, top_k=top_k)
    return results


@router.get("/{kb_id}/documents")
async def list_documents(
    kb_id: UUID,
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Document)
        .where(Document.knowledge_base_id == kb_id)
        .offset(skip)
        .limit(limit)
        .order_by(Document.created_at.desc())
    )
    documents = result.scalars().all()

    return [
        {
            "id": str(doc.id),
            "title": doc.title,
            "source": doc.source,
            "chunk_count": doc.chunk_count,
            "created_at": doc.created_at.isoformat(),
        }
        for doc in documents
    ]


@router.delete("/{kb_id}/documents/{doc_id}", status_code=204)
async def delete_document(
    kb_id: UUID,
    doc_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Document)
        .where(Document.id == doc_id)
        .where(Document.knowledge_base_id == kb_id)
    )
    document = result.scalar_one_or_none()

    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    await db.delete(document)
    await db.commit()


@router.post("/{kb_id}/deduplicate/find")
async def find_duplicate_documents(
    kb_id: UUID,
    similarity_threshold: float = 0.8,
    db: AsyncSession = Depends(get_db)
):
    """Find duplicate documents in a knowledge base."""
    from app.services.wpp_dump_service import DocumentDeduplicationService

    service = DocumentDeduplicationService(db)
    duplicates = await service.find_duplicates(str(kb_id), similarity_threshold)

    return {
        "total_groups": len(duplicates),
        "duplicates": duplicates
    }


@router.post("/{kb_id}/deduplicate/remove")
async def remove_duplicate_documents(
    kb_id: UUID,
    keep_newest: bool = True,
    db: AsyncSession = Depends(get_db)
):
    """Remove duplicate documents from a knowledge base."""
    from app.services.wpp_dump_service import DocumentDeduplicationService

    service = DocumentDeduplicationService(db)
    result = await service.remove_duplicates(str(kb_id), keep_newest)

    return result
