# Deals Endpoints - Pipeline ofert
from typing import Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, Query
from pydantic import BaseModel, Field
from app.db.prisma import db
from app.api.v1.endpoints.auth import get_current_user, get_current_tenant, require_dispatcher
import structlog

logger = structlog.get_logger()

router = APIRouter()


# Enums
class DealStage(str):
    NEW = "NEW"
    QUALIFIED = "QUALIFIED"
    PROPOSAL = "PROPOSAL"
    NEGOTIATION = "NEGOTIATION"
    WON = "WON"
    LOST = "LOST"


class LoadType(str):
    PALLETS = "PALLETS"
    FTL = "FTL"
    LTL = "LTL"
    CONTAINER = "CONTAINER"
    BULK = "BULK"
    REEFER = "REEFER"
    ADR = "ADR"
    OTHER = "OTHER"


class Currency(str):
    PLN = "PLN"
    EUR = "EUR"
    USD = "USD"
    GBP = "GBP"


# Schemas
class DealBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    stage: DealStage = DealStage.NEW
    probability: int = Field(default=10, ge=0, le=100)
    value: float = Field(..., gt=0)
    currency: Currency = Currency.PLN
    expected_close_date: Optional[datetime] = None

    # Transport details
    load_type: Optional[LoadType] = None
    weight_kg: Optional[int] = None
    pallets_count: Optional[int] = None
    pickup_city: Optional[str] = None
    pickup_country: str = "PL"
    delivery_city: Optional[str] = None
    delivery_country: str = "PL"
    pickup_date: Optional[datetime] = None
    delivery_date: Optional[datetime] = None


class DealCreate(DealBase):
    client_id: str
    carrier_id: Optional[str] = None
    assigned_user_id: Optional[str] = None


class DealUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    stage: Optional[DealStage] = None
    probability: Optional[int] = Field(None, ge=0, le=100)
    value: Optional[float] = Field(None, gt=0)
    currency: Optional[Currency] = None
    expected_close_date: Optional[datetime] = None
    load_type: Optional[LoadType] = None
    weight_kg: Optional[int] = None
    pallets_count: Optional[int] = None
    pickup_city: Optional[str] = None
    pickup_country: Optional[str] = None
    delivery_city: Optional[str] = None
    delivery_country: Optional[str] = None
    pickup_date: Optional[datetime] = None
    delivery_date: Optional[datetime] = None
    assigned_user_id: Optional[str] = None
    lost_reason: Optional[str] = None


class DealResponse(DealBase):
    id: str
    tenant_id: str
    deal_number: str
    client_id: str
    carrier_id: Optional[str]
    assigned_user_id: Optional[str]
    converted_to_order_id: Optional[str]
    converted_at: Optional[datetime]
    lost_reason: Optional[str]
    lost_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class DealListResponse(BaseModel):
    items: list[DealResponse]
    total: int
    page: int
    page_size: int


class DealKanbanResponse(BaseModel):
    columns: dict[str, list[DealResponse]]


@router.get("", response_model=DealListResponse)
async def list_deals(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    stage: Optional[DealStage] = None,
    client_id: Optional[str] = None,
    carrier_id: Optional[str] = None,
    assigned_user_id: Optional[str] = None,
    search: Optional[str] = None,
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """List deals with pagination and filters."""
    where = {"tenantId": tenant.id}

    if stage:
        where["stage"] = stage

    if client_id:
        where["clientId"] = client_id

    if carrier_id:
        where["carrierId"] = carrier_id

    if assigned_user_id:
        where["assignedUserId"] = assigned_user_id

    if search:
        where["OR"] = [
            {"dealNumber": {"contains": search, "mode": "insensitive"}},
            {"title": {"contains": search, "mode": "insensitive"}},
            {"client": {"name": {"contains": search, "mode": "insensitive"}}},
        ]

    total = await db.deal.count(where=where)
    deals = await db.deal.find_many(
        where=where,
        skip=(page - 1) * page_size,
        take=page_size,
        order={"createdAt": "desc"},
        include={"client": True, "carrier": True, "assignedUser": True},
    )

    return DealListResponse(
        items=[DealResponse.model_validate(d) for d in deals],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/kanban", response_model=DealKanbanResponse)
async def get_deals_kanban(
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """Get deals grouped by stage for Kanban view."""
    deals = await db.deal.find_many(
        where={"tenantId": tenant.id},
        order={"createdAt": "desc"},
        include={"client": True, "carrier": True, "assignedUser": True},
    )

    # Group by stage
    columns = {
        "NEW": [],
        "QUALIFIED": [],
        "PROPOSAL": [],
        "NEGOTIATION": [],
        "WON": [],
        "LOST": [],
    }

    for deal in deals:
        columns[deal.stage].append(DealResponse.model_validate(deal))

    return DealKanbanResponse(columns=columns)


@router.post("", response_model=DealResponse, status_code=status.HTTP_201_CREATED)
async def create_deal(
    data: DealCreate,
    user=Depends(require_dispatcher),
    tenant=Depends(get_current_tenant),
):
    """Create new deal."""
    # Verify client
    client = await db.client.find_first(where={"id": data.client_id, "tenantId": tenant.id})
    if not client:
        raise HTTPException(status_code=400, detail="Client not found")

    # Verify carrier if provided
    if data.carrier_id:
        carrier = await db.carrier.find_first(where={"id": data.carrier_id, "tenantId": tenant.id})
        if not carrier:
            raise HTTPException(status_code=400, detail="Carrier not found")

    # Verify assigned user if provided
    if data.assigned_user_id:
        assigned = await db.user.find_first(where={"id": data.assigned_user_id, "tenantId": tenant.id})
        if not assigned:
            raise HTTPException(status_code=400, detail="Assigned user not found")

    # Generate deal number
    year = datetime.now().year
    count = await db.deal.count(
        where={"tenantId": tenant.id, "createdAt": {"gte": datetime(year, 1, 1)}}
    )
    deal_number = f"OFE/{year}/{count + 1:05d}"

    deal_data = data.model_dump()
    client_id = deal_data.pop("client_id")
    carrier_id = deal_data.pop("carrier_id", None)
    assigned_user_id = deal_data.pop("assigned_user_id", None)

    deal = await db.deal.create(
        data={
            **deal_data,
            "tenantId": tenant.id,
            "dealNumber": deal_number,
            "clientId": client_id,
            "carrierId": carrier_id,
            "assignedUserId": assigned_user_id,
        }
    )

    # Create activity
    await db.activity.create(
        data={
            "tenantId": tenant.id,
            "type": "NOTE",
            "subject": f"Utworzono ofertę {deal_number}",
            "description": deal.title,
            "dealId": deal.id,
            "clientId": client_id,
            "userId": user.id,
        }
    )

    logger.info("deal_created", deal_id=deal.id, deal_number=deal_number, tenant_id=tenant.id)
    return DealResponse.model_validate(deal)


@router.get("/{deal_id}", response_model=DealResponse)
async def get_deal(
    deal_id: str,
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """Get deal by ID with activities and tasks."""
    deal = await db.deal.find_first(
        where={"id": deal_id, "tenantId": tenant.id},
        include={
            "client": True,
            "carrier": True,
            "assignedUser": True,
            "activities": {"orderBy": {"date": "desc"}, "take": 20},
            "tasks": {"orderBy": {"createdAt": "desc"}},
        },
    )

    if not deal:
        raise HTTPException(status_code=404, detail="Deal not found")

    return DealResponse.model_validate(deal)


@router.patch("/{deal_id}", response_model=DealResponse)
async def update_deal(
    deal_id: str,
    data: DealUpdate,
    user=Depends(require_dispatcher),
    tenant=Depends(get_current_tenant),
):
    """Update deal."""
    deal = await db.deal.find_first(where={"id": deal_id, "tenantId": tenant.id})

    if not deal:
        raise HTTPException(status_code=404, detail="Deal not found")

    update_data = data.model_dump(exclude_unset=True)

    # Handle stage transitions
    if "stage" in update_data:
        new_stage = update_data["stage"]
        old_stage = deal.stage

        # Auto-set probability based on stage
        stage_probability = {
            "NEW": 10,
            "QUALIFIED": 25,
            "PROPOSAL": 50,
            "NEGOTIATION": 75,
            "WON": 100,
            "LOST": 0,
        }
        if new_stage in stage_probability and "probability" not in update_data:
            update_data["probability"] = stage_probability[new_stage]

        # Handle WON -> create order
        if new_stage == "WON" and old_stage != "WON":
            update_data["convertedAt"] = datetime.now()

        # Handle LOST
        if new_stage == "LOST" and old_stage != "LOST":
            update_data["lostAt"] = datetime.now()
            if data.lost_reason:
                update_data["lostReason"] = data.lost_reason

        # Create activity
        await db.activity.create(
            data={
                "tenantId": tenant.id,
                "type": "NEGOTIATION" if new_stage == "NEGOTIATION" else "NOTE",
                "subject": f"Zmiana etapu: {old_stage} -> {new_stage}",
                "dealId": deal_id,
                "clientId": deal.clientId,
                "userId": user.id,
            }
        )

    updated = await db.deal.update(
        where={"id": deal_id},
        data=update_data,
    )

    logger.info("deal_updated", deal_id=deal_id, tenant_id=tenant.id)
    return DealResponse.model_validate(updated)


@router.post("/{deal_id}/convert-to-order")
async def convert_deal_to_order(
    deal_id: str,
    user=Depends(require_dispatcher),
    tenant=Depends(get_current_tenant),
):
    """Convert won deal to order."""
    deal = await db.deal.find_first(where={"id": deal_id, "tenantId": tenant.id})

    if not deal:
        raise HTTPException(status_code=404, detail="Deal not found")

    if deal.stage != "WON":
        raise HTTPException(status_code=400, detail="Only won deals can be converted to orders")

    if deal.convertedToOrderId:
        raise HTTPException(status_code=400, detail="Deal already converted to order")

    # Generate order number
    year = datetime.now().year
    count = await db.order.count(
        where={"tenantId": tenant.id, "createdAt": {"gte": datetime(year, 1, 1)}}
    )
    order_number = f"ZLE/{year}/{count + 1:05d}"

    # Create order from deal
    order = await db.order.create(
        data={
            "tenantId": tenant.id,
            "orderNumber": order_number,
            "status": "NEW",
            "source": "MANUAL",
            "clientId": deal.clientId,
            "carrierId": deal.carrierId,
            "dispatcherId": user.id,
            "dealId": deal.id,
            "loadType": deal.loadType or "PALLETS",
            "weightKg": deal.weightKg,
            "palletsCount": deal.palletsCount,
            "pickupCity": deal.pickupCity or "",
            "pickupCountry": deal.pickupCountry,
            "deliveryCity": deal.deliveryCity or "",
            "deliveryCountry": deal.deliveryCountry,
            "pickupDate": deal.pickupDate or datetime.now(),
            "deliveryDate": deal.deliveryDate or datetime.now(),
            "clientRate": deal.value,
            "clientCurrency": deal.currency,
        }
    )

    # Update deal
    await db.deal.update(
        where={"id": deal_id},
        data={
            "convertedToOrderId": order.id,
            "convertedAt": datetime.now(),
        }
    )

    # Create activity
    await db.activity.create(
        data={
            "tenantId": tenant.id,
            "type": "NOTE",
            "subject": f"Oferta przekonwertowana na zlecenie {order_number}",
            "dealId": deal_id,
            "clientId": deal.clientId,
            "userId": user.id,
        }
    )

    return {"deal_id": deal_id, "order_id": order.id, "order_number": order_number}