# Activities Endpoints
from typing import Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, Query
from pydantic import BaseModel, Field
from app.db.prisma import db
from app.api.v1.endpoints.auth import get_current_user, get_current_tenant, require_dispatcher
import structlog

logger = structlog.get_logger()

router = APIRouter()


# Schemas
class ActivityType(str):
    CALL = "CALL"
    EMAIL = "EMAIL"
    MEETING = "MEETING"
    NOTE = "NOTE"
    TASK = "TASK"
    OFFER_SENT = "OFFER_SENT"
    OFFER_VIEWED = "OFFER_VIEWED"
    NEGOTIATION = "NEGOTIATION"
    COMPLAINT = "COMPLAINT"
    OTHER = "OTHER"


class ActivityBase(BaseModel):
    type: ActivityType
    subject: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    duration_min: Optional[int] = None
    outcome: Optional[str] = None
    next_action: Optional[str] = None
    next_action_date: Optional[datetime] = None


class ActivityCreate(ActivityBase):
    client_id: Optional[str] = None
    carrier_id: Optional[str] = None
    contact_id: Optional[str] = None
    deal_id: Optional[str] = None
    task_id: Optional[str] = None


class ActivityUpdate(BaseModel):
    type: Optional[ActivityType] = None
    subject: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None
    duration_min: Optional[int] = None
    outcome: Optional[str] = None
    next_action: Optional[str] = None
    next_action_date: Optional[datetime] = None


class ActivityResponse(ActivityBase):
    id: str
    tenant_id: str
    client_id: Optional[str]
    carrier_id: Optional[str]
    contact_id: Optional[str]
    deal_id: Optional[str]
    task_id: Optional[str]
    user_id: str
    date: datetime
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True


class ActivityListResponse(BaseModel):
    items: list[ActivityResponse]
    total: int
    page: int
    page_size: int


@router.get("", response_model=ActivityListResponse)
async def list_activities(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    client_id: Optional[str] = None,
    carrier_id: Optional[str] = None,
    contact_id: Optional[str] = None,
    deal_id: Optional[str] = None,
    user_id: Optional[str] = None,
    type: Optional[ActivityType] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """List activities with filters."""
    where = {"tenantId": tenant.id}

    if client_id:
        where["clientId"] = client_id

    if carrier_id:
        where["carrierId"] = carrier_id

    if contact_id:
        where["contactId"] = contact_id

    if deal_id:
        where["dealId"] = deal_id

    if user_id:
        where["userId"] = user_id

    if type:
        where["type"] = type

    if date_from or date_to:
        date_filter = {}
        if date_from:
            date_filter["gte"] = datetime.fromisoformat(date_from)
        if date_to:
            date_filter["lte"] = datetime.fromisoformat(date_to)
        where["date"] = date_filter

    total = await db.activity.count(where=where)
    activities = await db.activity.find_many(
        where=where,
        skip=(page - 1) * page_size,
        take=page_size,
        order={"date": "desc"},
        include={"client": True, "carrier": True, "contact": True, "deal": True, "user": True},
    )

    return ActivityListResponse(
        items=[ActivityResponse.model_validate(a) for a in activities],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=ActivityResponse, status_code=status.HTTP_201_CREATED)
async def create_activity(
    data: ActivityCreate,
    user=Depends(require_dispatcher),
    tenant=Depends(get_current_tenant),
):
    """Create new activity."""
    # Validate at least one entity
    if not any([data.client_id, data.carrier_id, data.contact_id, data.deal_id]):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Activity must be linked to at least one entity (client, carrier, contact, or deal)",
        )

    # Validate entities exist
    if data.client_id:
        client = await db.client.find_first(where={"id": data.client_id, "tenantId": tenant.id})
        if not client:
            raise HTTPException(status_code=400, detail="Client not found")

    if data.carrier_id:
        carrier = await db.carrier.find_first(where={"id": data.carrier_id, "tenantId": tenant.id})
        if not carrier:
            raise HTTPException(status_code=400, detail="Carrier not found")

    if data.contact_id:
        contact = await db.contact.find_first(where={"id": data.contact_id, "tenantId": tenant.id})
        if not contact:
            raise HTTPException(status_code=400, detail="Contact not found")

    if data.deal_id:
        deal = await db.deal.find_first(where={"id": data.deal_id, "tenantId": tenant.id})
        if not deal:
            raise HTTPException(status_code=400, detail="Deal not found")

    if data.task_id:
        task = await db.task.find_first(where={"id": data.task_id, "tenantId": tenant.id})
        if not task:
            raise HTTPException(status_code=400, detail="Task not found")

    activity_data = data.model_dump()
    client_id = activity_data.pop("client_id", None)
    carrier_id = activity_data.pop("carrier_id", None)
    contact_id = activity_data.pop("contact_id", None)
    deal_id = activity_data.pop("deal_id", None)
    task_id = activity_data.pop("task_id", None)

    activity = await db.activity.create(
        data={
            **activity_data,
            "tenantId": tenant.id,
            "clientId": client_id,
            "carrierId": carrier_id,
            "contactId": contact_id,
            "dealId": deal_id,
            "taskId": task_id,
            "userId": user.id,
        }
    )

    logger.info("activity_created", activity_id=activity.id, tenant_id=tenant.id)
    return ActivityResponse.model_validate(activity)


@router.get("/{activity_id}", response_model=ActivityResponse)
async def get_activity(
    activity_id: str,
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """Get activity by ID."""
    activity = await db.activity.find_first(
        where={"id": activity_id, "tenantId": tenant.id},
        include={"client": True, "carrier": True, "contact": True, "deal": True, "user": True},
    )

    if not activity:
        raise HTTPException(status_code=404, detail="Activity not found")

    return ActivityResponse.model_validate(activity)


@router.patch("/{activity_id}", response_model=ActivityResponse)
async def update_activity(
    activity_id: str,
    data: ActivityUpdate,
    user=Depends(require_dispatcher),
    tenant=Depends(get_current_tenant),
):
    """Update activity."""
    activity = await db.activity.find_first(
        where={"id": activity_id, "tenantId": tenant.id}
    )

    if not activity:
        raise HTTPException(status_code=404, detail="Activity not found")

    update_data = data.model_dump(exclude_unset=True)
    updated = await db.activity.update(
        where={"id": activity_id},
        data=update_data,
    )

    logger.info("activity_updated", activity_id=activity_id, tenant_id=tenant.id)
    return ActivityResponse.model_validate(updated)