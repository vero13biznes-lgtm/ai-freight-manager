# Clients Endpoints
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from pydantic import BaseModel, EmailStr, Field
from app.db.prisma import db
from app.api.v1.endpoints.auth import get_current_user, get_current_tenant, require_dispatcher
import structlog

logger = structlog.get_logger()

router = APIRouter()


# Schemas
class ClientBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    nip: Optional[str] = Field(None, max_length=20)
    address: Optional[str] = None
    city: Optional[str] = None
    country: str = "PL"
    contact_person: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    payment_terms: int = 30
    credit_limit: float = 0
    notes: Optional[str] = None


class ClientCreate(ClientBase):
    pass


class ClientUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    nip: Optional[str] = Field(None, max_length=20)
    address: Optional[str] = None
    city: Optional[str] = None
    country: Optional[str] = None
    contact_person: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    payment_terms: Optional[int] = None
    credit_limit: Optional[float] = None
    is_active: Optional[bool] = None
    notes: Optional[str] = None


class ClientResponse(ClientBase):
    id: str
    tenant_id: str
    is_active: bool
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True


class ClientListResponse(BaseModel):
    items: list[ClientResponse]
    total: int
    page: int
    page_size: int


@router.get("", response_model=ClientListResponse)
async def list_clients(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    is_active: Optional[bool] = None,
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """List clients with pagination and filters."""
    where = {"tenantId": tenant.id}

    if is_active is not None:
        where["isActive"] = is_active

    if search:
        where["OR"] = [
            {"name": {"contains": search, "mode": "insensitive"}},
            {"nip": {"contains": search}},
            {"email": {"contains": search, "mode": "insensitive"}},
            {"city": {"contains": search, "mode": "insensitive"}},
        ]

    total = await db.client.count(where=where)
    clients = await db.client.find_many(
        where=where,
        skip=(page - 1) * page_size,
        take=page_size,
        order={"createdAt": "desc"},
    )

    return ClientListResponse(
        items=[ClientResponse.model_validate(c) for c in clients],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=ClientResponse, status_code=status.HTTP_201_CREATED)
async def create_client(
    data: ClientCreate,
    user=Depends(require_dispatcher),
    tenant=Depends(get_current_tenant),
):
    """Create new client."""
    # Check NIP uniqueness within tenant
    if data.nip:
        existing = await db.client.find_first(
            where={"tenantId": tenant.id, "nip": data.nip}
        )
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Client with this NIP already exists",
            )

    client = await db.client.create(
        data={**data.model_dump(), "tenantId": tenant.id}
    )

    # Log event
    await db.orderevent.create(
        data={
            "tenantId": tenant.id,
            "orderId": "system",
            "type": "NOTE_ADDED",
            "description": f"Created client: {client.name}",
            "userId": user.id,
        }
    )

    logger.info("client_created", client_id=client.id, tenant_id=tenant.id)
    return ClientResponse.model_validate(client)


@router.get("/{client_id}", response_model=ClientResponse)
async def get_client(
    client_id: str,
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """Get client by ID."""
    client = await db.client.find_first(
        where={"id": client_id, "tenantId": tenant.id}
    )

    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Client not found",
        )

    return ClientResponse.model_validate(client)


@router.patch("/{client_id}", response_model=ClientResponse)
async def update_client(
    client_id: str,
    data: ClientUpdate,
    user=Depends(require_dispatcher),
    tenant=Depends(get_current_tenant),
):
    """Update client."""
    client = await db.client.find_first(
        where={"id": client_id, "tenantId": tenant.id}
    )

    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Client not found",
        )

    # Check NIP uniqueness if changed
    if data.nip and data.nip != client.nip:
        existing = await db.client.find_first(
            where={"tenantId": tenant.id, "nip": data.nip, "NOT": {"id": client_id}}
        )
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Client with this NIP already exists",
            )

    update_data = data.model_dump(exclude_unset=True)
    updated = await db.client.update(
        where={"id": client_id},
        data=update_data,
    )

    logger.info("client_updated", client_id=client_id, tenant_id=tenant.id)
    return ClientResponse.model_validate(updated)


@router.delete("/{client_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_client(
    client_id: str,
    user=Depends(require_dispatcher),
    tenant=Depends(get_current_tenant),
):
    """Soft delete client (deactivate)."""
    client = await db.client.find_first(
        where={"id": client_id, "tenantId": tenant.id}
    )

    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Client not found",
        )

    await db.client.update(
        where={"id": client_id},
        data={"isActive": False},
    )

    logger.info("client_deactivated", client_id=client_id, tenant_id=tenant.id)


@router.get("/{client_id}/rates")
async def get_client_rates(
    client_id: str,
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """Get rate history for client."""
    client = await db.client.find_first(
        where={"id": client_id, "tenantId": tenant.id}
    )

    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Client not found",
        )

    rates = await db.ratehistory.find_many(
        where={"tenantId": tenant.id, "clientId": client_id},
        order={"date": "desc"},
        take=50,
    )

    return {"items": rates, "total": len(rates)}