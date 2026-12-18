# Invoices Endpoints
from typing import Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, Query
from pydantic import BaseModel, Field
from app.db.prisma import db
from app.api.v1.endpoints.auth import get_current_user, get_current_tenant, require_accountant
import structlog

logger = structlog.get_logger()

router = APIRouter()


# Schemas
class InvoiceType(str):
    SALES = "SALES"
    PURCHASE = "PURCHASE"
    CORRECTION = "CORRECTION"


class InvoiceStatus(str):
    DRAFT = "DRAFT"
    ISSUED = "ISSUED"
    SENT = "SENT"
    PAID = "PAID"
    OVERDUE = "OVERDUE"
    CANCELLED = "CANCELLED"


class InvoiceCreate(BaseModel):
    order_id: str
    type: InvoiceType = InvoiceType.SALES
    amount_net: float = Field(..., gt=0)
    amount_vat: float = Field(..., ge=0)
    currency: str = "PLN"
    issue_date: datetime
    due_date: datetime


class InvoiceUpdate(BaseModel):
    status: Optional[InvoiceStatus] = None
    paid_date: Optional[datetime] = None
    ksef_number: Optional[str] = None
    ksef_status: Optional[str] = None
    pdf_url: Optional[str] = None


class InvoiceResponse(BaseModel):
    id: str
    tenant_id: str
    order_id: str
    number: str
    type: str
    status: str
    amount_net: float
    amount_vat: float
    amount_gross: float
    currency: str
    issue_date: datetime
    due_date: datetime
    paid_date: Optional[datetime]
    ksef_number: Optional[str]
    ksef_status: Optional[str]
    pdf_url: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class InvoiceListResponse(BaseModel):
    items: list[InvoiceResponse]
    total: int
    page: int
    page_size: int


@router.get("", response_model=InvoiceListResponse)
async def list_invoices(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[InvoiceStatus] = None,
    type: Optional[InvoiceType] = None,
    order_id: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """List invoices with filters."""
    where = {"tenantId": tenant.id}

    if status:
        where["status"] = status

    if type:
        where["type"] = type

    if order_id:
        where["orderId"] = order_id

    if date_from or date_to:
        date_filter = {}
        if date_from:
            date_filter["gte"] = datetime.fromisoformat(date_from)
        if date_to:
            date_filter["lte"] = datetime.fromisoformat(date_to)
        where["issueDate"] = date_filter

    total = await db.invoice.count(where=where)
    invoices = await db.invoice.find_many(
        where=where,
        skip=(page - 1) * page_size,
        take=page_size,
        order={"issueDate": "desc"},
        include={"order": {"include": {"client": True, "carrier": True}}},
    )

    return InvoiceListResponse(
        items=[InvoiceResponse.model_validate(i) for i in invoices],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=InvoiceResponse, status_code=status.HTTP_201_CREATED)
async def create_invoice(
    data: InvoiceCreate,
    user=Depends(require_accountant),
    tenant=Depends(get_current_tenant),
):
    """Create invoice from order."""
    order = await db.order.find_first(
        where={"id": data.order_id, "tenantId": tenant.id},
        include={"client": True, "carrier": True},
    )

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found",
        )

    # Generate invoice number
    year = datetime.now().year
    count = await db.invoice.count(
        where={"tenantId": tenant.id, "issueDate": {"gte": datetime(year, 1, 1)}}
    )
    prefix = "FV" if data.type == InvoiceType.SALES else "ZAK"
    number = f"{prefix}/{year}/{count + 1:05d}"

    amount_gross = data.amount_net + data.amount_vat

    invoice = await db.invoice.create(
        data={
            "tenantId": tenant.id,
            "orderId": data.order_id,
            "number": number,
            "type": data.type,
            "status": InvoiceStatus.DRAFT,
            "amountNet": data.amount_net,
            "amountVat": data.amount_vat,
            "amountGross": amount_gross,
            "currency": data.currency,
            "issueDate": data.issue_date,
            "dueDate": data.due_date,
        }
    )

    # Update order status if completed
    if order.status == "DELIVERED":
        await db.order.update(
            where={"id": order.id},
            data={"status": "COMPLETED"},
        )

    logger.info("invoice_created", invoice_id=invoice.id, number=number, tenant_id=tenant.id)
    return InvoiceResponse.model_validate(invoice)


@router.get("/{invoice_id}", response_model=InvoiceResponse)
async def get_invoice(
    invoice_id: str,
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """Get invoice by ID."""
    invoice = await db.invoice.find_first(
        where={"id": invoice_id, "tenantId": tenant.id},
        include={"order": {"include": {"client": True, "carrier": True}}},
    )

    if not invoice:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invoice not found",
        )

    return InvoiceResponse.model_validate(invoice)


@router.patch("/{invoice_id}", response_model=InvoiceResponse)
async def update_invoice(
    invoice_id: str,
    data: InvoiceUpdate,
    user=Depends(require_accountant),
    tenant=Depends(get_current_tenant),
):
    """Update invoice."""
    invoice = await db.invoice.find_first(
        where={"id": invoice_id, "tenantId": tenant.id}
    )

    if not invoice:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invoice not found",
        )

    update_data = data.model_dump(exclude_unset=True)
    updated = await db.invoice.update(
        where={"id": invoice_id},
        data=update_data,
    )

    logger.info("invoice_updated", invoice_id=invoice_id, tenant_id=tenant.id)
    return InvoiceResponse.model_validate(updated)