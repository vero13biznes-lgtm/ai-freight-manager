# Documents Endpoints
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from pydantic import BaseModel
from app.db.prisma import db
from app.api.v1.endpoints.auth import get_current_user, get_current_tenant, require_dispatcher
import structlog

logger = structlog.get_logger()

router = APIRouter()


# Schemas
class DocumentType(str):
    CMR = "CMR"
    ORDER_CONFIRMATION = "ORDER_CONFIRMATION"
    DELIVERY_NOTE = "DELIVERY_NOTE"
    INVOICE = "INVOICE"
    CARRIER_CONTRACT = "CARRIER_CONTRACT"
    INSURANCE = "INSURANCE"
    LICENCE = "LICENCE"
    DRIVER_LICENCE = "DRIVER_LICENCE"
    VEHICLE_REG = "VEHICLE_REG"
    TACHOGRAM = "TACHOGRAM"
    PHOTO_LOADING = "PHOTO_LOADING"
    PHOTO_UNLOADING = "PHOTO_UNLOADING"
    PHOTO_DAMAGE = "PHOTO_DAMAGE"
    OTHER = "OTHER"


class DocStatus(str):
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    REJECTED = "REJECTED"
    ARCHIVED = "ARCHIVED"


class DocumentResponse(BaseModel):
    id: str
    tenant_id: str
    order_id: Optional[str]
    type: str
    file_name: str
    file_url: str
    file_size: Optional[int]
    mime_type: Optional[str]
    status: str
    extracted_data: Optional[dict]
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True


class DocumentListResponse(BaseModel):
    items: list[DocumentResponse]
    total: int
    page: int
    page_size: int


@router.get("", response_model=DocumentListResponse)
async def list_documents(
    page: int = 1,
    page_size: int = 20,
    type: Optional[str] = None,
    status: Optional[str] = None,
    order_id: Optional[str] = None,
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """List documents with filters."""
    where = {"tenantId": tenant.id}

    if type:
        where["type"] = type

    if status:
        where["status"] = status

    if order_id:
        where["orderId"] = order_id

    total = await db.document.count(where=where)
    documents = await db.document.find_many(
        where=where,
        skip=(page - 1) * page_size,
        take=page_size,
        order={"createdAt": "desc"},
    )

    return DocumentListResponse(
        items=[DocumentResponse.model_validate(d) for d in documents],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("/upload", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    type: str = Form(...),
    order_id: Optional[str] = Form(None),
    user=Depends(require_dispatcher),
    tenant=Depends(get_current_tenant),
):
    """Upload document file."""
    # TODO: Save file to storage (S3, local, etc.)
    # For now, mock the file URL
    file_url = f"/uploads/{tenant.id}/{file.filename}"

    # Verify order if provided
    if order_id:
        order = await db.order.find_first(
            where={"id": order_id, "tenantId": tenant.id}
        )
        if not order:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Order not found",
            )

    document = await db.document.create(
        data={
            "tenantId": tenant.id,
            "orderId": order_id,
            "type": type,
            "fileName": file.filename,
            "fileUrl": file_url,
            "fileSize": file.size,
            "mimeType": file.content_type,
            "status": DocStatus.PENDING,
            "uploadedById": user.id,
        }
    )

    # TODO: Trigger OCR processing in background
    # await process_document_ocr(document.id)

    logger.info("document_uploaded", document_id=document.id, tenant_id=tenant.id)
    return DocumentResponse.model_validate(document)


@router.post("/{document_id}/process-ocr")
async def process_ocr(
    document_id: str,
    user=Depends(require_dispatcher),
    tenant=Depends(get_current_tenant),
):
    """Trigger OCR processing for document."""
    document = await db.document.find_first(
        where={"id": document_id, "tenantId": tenant.id}
    )

    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    # Update status
    await db.document.update(
        where={"id": document_id},
        data={"status": DocStatus.PROCESSING},
    )

    # TODO: Call AI OCR service
    # For now, mock extracted data
    extracted = {
        "cmr_number": "CMR-2026-001234",
        "date": "2026-12-18",
        "sender": "Firma Nadawca Sp. z o.o.",
        "receiver": "Firma Odbiorca Sp. z o.o.",
        "goods": "Palety z towarem",
        "weight_kg": 1200,
        "pieces": 12,
    }

    await db.document.update(
        where={"id": document_id},
        data={
            "status": DocStatus.COMPLETED,
            "extractedData": extracted,
        }
    )

    return {"document_id": document_id, "extracted_data": extracted, "status": "completed"}


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: str,
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """Get document by ID."""
    document = await db.document.find_first(
        where={"id": document_id, "tenantId": tenant.id}
    )

    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    return DocumentResponse.model_validate(document)