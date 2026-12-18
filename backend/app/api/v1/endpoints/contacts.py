# Contacts Endpoints
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from pydantic import BaseModel, EmailStr, Field
from app.db.prisma import db
from app.api.v1.endpoints.auth import get_current_user, get_current_tenant, require_dispatcher
import structlog

logger = structlog.get_logger()

router = APIRouter()


# Schemas
class ContactBase(BaseModel):
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    position: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    mobile: Optional[str] = None
    is_primary: bool = False
    department: Optional[str] = None
    notes: Optional[str] = None


class ContactCreate(ContactBase):
    client_id: Optional[str] = None
    carrier_id: Optional[str] = None


class ContactUpdate(BaseModel):
    first_name: Optional[str] = Field(None, min_length=1, max_length=100)
    last_name: Optional[str] = Field(None, min_length=1, max_length=100)
    position: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    mobile: Optional[str] = None
    is_primary: Optional[bool] = None
    department: Optional[str] = None
    notes: Optional[str] = None


class ContactResponse(ContactBase):
    id: str
    tenant_id: str
    client_id: Optional[str]
    carrier_id: Optional[str]
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True


class ContactListResponse(BaseModel):
    items: list[ContactResponse]
    total: int
    page: int
    page_size: int


@router.get("", response_model=ContactListResponse)
async def list_contacts(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    client_id: Optional[str] = None,
    carrier_id: Optional[str] = None,
    search: Optional[str] = None,
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """List contacts with filters."""
    where = {"tenantId": tenant.id}

    if client_id:
        where["clientId"] = client_id

    if carrier_id:
        where["carrierId"] = carrier_id

    if search:
        where["OR"] = [
            {"firstName": {"contains": search, "mode": "insensitive"}},
            {"lastName": {"contains": search, "mode": "insensitive"}},
            {"email": {"contains": search, "mode": "insensitive"}},
            {"phone": {"contains": search}},
            {"position": {"contains": search, "mode": "insensitive"}},
        ]

    total = await db.contact.count(where=where)
    contacts = await db.contact.find_many(
        where=where,
        skip=(page - 1) * page_size,
        take=page_size,
        order={"createdAt": "desc"},
        include={"client": True, "carrier": True},
    )

    return ContactListResponse(
        items=[ContactResponse.model_validate(c) for c in contacts],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=ContactResponse, status_code=status.HTTP_201_CREATED)
async def create_contact(
    data: ContactCreate,
    user=Depends(require_dispatcher),
    tenant=Depends(get_current_tenant),
):
    """Create new contact."""
    if not data.client_id and not data.carrier_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Contact must belong to a client or carrier",
        )

    if data.client_id:
        client = await db.client.find_first(
            where={"id": data.client_id, "tenantId": tenant.id}
        )
        if not client:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Client not found",
            )

    if data.carrier_id:
        carrier = await db.carrier.find_first(
            where={"id": data.carrier_id, "tenantId": tenant.id}
        )
        if not carrier:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Carrier not found",
            )

    # If this is primary, unset other primary contacts for same client/carrier
    if data.is_primary:
        if data.client_id:
            await db.contact.update_many(
                where={"tenantId": tenant.id, "clientId": data.client_id, "isPrimary": True},
                data={"isPrimary": False},
            )
        if data.carrier_id:
            await db.contact.update_many(
                where={"tenantId": tenant.id, "carrierId": data.carrier_id, "isPrimary": True},
                data={"isPrimary": False},
            )

    contact_data = data.model_dump()
    client_id = contact_data.pop("client_id", None)
    carrier_id = contact_data.pop("carrier_id", None)

    contact = await db.contact.create(
        data={
            **contact_data,
            "tenantId": tenant.id,
            "clientId": client_id,
            "carrierId": carrier_id,
        }
    )

    logger.info("contact_created", contact_id=contact.id, tenant_id=tenant.id)
    return ContactResponse.model_validate(contact)


@router.get("/{contact_id}", response_model=ContactResponse)
async def get_contact(
    contact_id: str,
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """Get contact by ID."""
    contact = await db.contact.find_first(
        where={"id": contact_id, "tenantId": tenant.id},
        include={"client": True, "carrier": True, "activities": {"take": 10, "orderBy": {"date": "desc"}}},
    )

    if not contact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contact not found",
        )

    return ContactResponse.model_validate(contact)


@router.patch("/{contact_id}", response_model=ContactResponse)
async def update_contact(
    contact_id: str,
    data: ContactUpdate,
    user=Depends(require_dispatcher),
    tenant=Depends(get_current_tenant),
):
    """Update contact."""
    contact = await db.contact.find_first(
        where={"id": contact_id, "tenantId": tenant.id}
    )

    if not contact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contact not found",
        )

    # Handle primary contact change
    if data.is_primary and not contact.isPrimary:
        if contact.clientId:
            await db.contact.update_many(
                where={"tenantId": tenant.id, "clientId": contact.clientId, "isPrimary": True},
                data={"isPrimary": False},
            )
        if contact.carrierId:
            await db.contact.update_many(
                where={"tenantId": tenant.id, "carrierId": contact.carrierId, "isPrimary": True},
                data={"isPrimary": False},
            )

    update_data = data.model_dump(exclude_unset=True)
    updated = await db.contact.update(
        where={"id": contact_id},
        data=update_data,
    )

    logger.info("contact_updated", contact_id=contact_id, tenant_id=tenant.id)
    return ContactResponse.model_validate(updated)


@router.delete("/{contact_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_contact(
    contact_id: str,
    user=Depends(require_dispatcher),
    tenant=Depends(get_current_tenant),
):
    """Delete contact."""
    contact = await db.contact.find_first(
        where={"id": contact_id, "tenantId": tenant.id}
    )

    if not contact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contact not found",
        )

    await db.contact.delete(where={"id": contact_id})
    logger.info("contact_deleted", contact_id=contact_id, tenant_id=tenant.id)