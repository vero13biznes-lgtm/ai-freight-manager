# Orders Endpoints - Core Module
from typing import Optional, List
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, Query
from pydantic import BaseModel, Field, EmailStr
from app.db.prisma import db
from app.api.v1.endpoints.auth import get_current_user, get_current_tenant, require_dispatcher
import structlog

logger = structlog.get_logger()

router = APIRouter()


# Enums (matching Prisma)
class OrderStatus(str):
    NEW = "NEW"
    QUOTING = "QUOTING"
    OFFERED = "OFFERED"
    ACCEPTED = "ACCEPTED"
    ASSIGNED = "ASSIGNED"
    LOADING = "LOADING"
    IN_TRANSIT = "IN_TRANSIT"
    UNLOADING = "UNLOADING"
    DELIVERED = "DELIVERED"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
    DISPUTED = "DISPUTED"


class OrderSource(str):
    MANUAL = "MANUAL"
    EMAIL_PARSED = "EMAIL_PARSED"
    FREIGHT_EXCHANGE = "FREIGHT_EXCHANGE"
    CLIENT_PORTAL = "CLIENT_PORTAL"
    AI_FOUND = "AI_FOUND"
    RETURN_LOAD = "RETURN_LOAD"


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
class OrderBase(BaseModel):
    client_id: str
    source: OrderSource = OrderSource.MANUAL

    # Load
    load_type: LoadType = LoadType.PALLETS
    load_description: Optional[str] = None
    weight_kg: Optional[int] = None
    volume_m3: Optional[float] = None
    ldm: Optional[int] = None
    pallets_count: Optional[int] = None
    temp_min: Optional[int] = None
    temp_max: Optional[int] = None
    adr_class: Optional[str] = None
    hazardous: bool = False

    # Pickup
    pickup_address: str
    pickup_city: str
    pickup_country: str = "PL"
    pickup_lat: Optional[float] = None
    pickup_lng: Optional[float] = None
    pickup_date: datetime
    pickup_time_from: Optional[str] = None
    pickup_time_to: Optional[str] = None
    pickup_contact: Optional[str] = None
    pickup_phone: Optional[str] = None

    # Delivery
    delivery_address: str
    delivery_city: str
    delivery_country: str = "PL"
    delivery_lat: Optional[float] = None
    delivery_lng: Optional[float] = None
    delivery_date: datetime
    delivery_time_from: Optional[str] = None
    delivery_time_to: Optional[str] = None
    delivery_contact: Optional[str] = None
    delivery_phone: Optional[str] = None

    # Waypoints
    waypoints: List[dict] = []

    # Financial
    client_rate: float
    client_currency: Currency = Currency.PLN
    carrier_rate: Optional[float] = None
    carrier_currency: Currency = Currency.PLN


class OrderCreate(OrderBase):
    carrier_id: Optional[str] = None
    vehicle_id: Optional[str] = None
    driver_id: Optional[str] = None


class OrderUpdate(BaseModel):
    status: Optional[OrderStatus] = None
    carrier_id: Optional[str] = None
    vehicle_id: Optional[str] = None
    driver_id: Optional[str] = None
    dispatcher_id: Optional[str] = None
    carrier_rate: Optional[float] = None
    client_rate: Optional[float] = None
    fuel_cost: Optional[float] = None
    toll_cost: Optional[float] = None
    empty_km: Optional[int] = None
    total_distance_km: Optional[int] = None
    estimated_duration: Optional[int] = None
    cancel_reason: Optional[str] = None


class OrderResponse(BaseModel):
    id: str
    tenant_id: str
    order_number: str
    status: str
    source: str

    client_id: str
    carrier_id: Optional[str]
    vehicle_id: Optional[str]
    driver_id: Optional[str]
    dispatcher_id: Optional[str]

    load_type: str
    load_description: Optional[str]
    weight_kg: Optional[int]
    volume_m3: Optional[float]
    ldm: Optional[int]
    pallets_count: Optional[int]
    temp_min: Optional[int]
    temp_max: Optional[int]
    adr_class: Optional[str]
    hazardous: bool

    pickup_address: str
    pickup_city: str
    pickup_country: str
    pickup_lat: Optional[float]
    pickup_lng: Optional[float]
    pickup_date: datetime
    pickup_time_from: Optional[str]
    pickup_time_to: Optional[str]
    pickup_contact: Optional[str]
    pickup_phone: Optional[str]

    delivery_address: str
    delivery_city: str
    delivery_country: str
    delivery_lat: Optional[float]
    delivery_lng: Optional[float]
    delivery_date: datetime
    delivery_time_from: Optional[str]
    delivery_time_to: Optional[str]
    delivery_contact: Optional[str]
    delivery_phone: Optional[str]

    waypoints: List[dict]

    client_rate: float
    client_currency: str
    carrier_rate: Optional[float]
    carrier_currency: str
    fuel_cost: Optional[float]
    toll_cost: Optional[float]
    empty_km: Optional[int]
    total_distance_km: Optional[int]
    estimated_duration: Optional[int]
    margin_amount: Optional[float]
    margin_percent: Optional[float]

    ai_recommended: bool
    ai_reasoning: Optional[str]
    ai_model: Optional[str]
    ai_tokens_used: Optional[int]

    confirmed_at: Optional[datetime]
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    cancelled_at: Optional[datetime]
    cancel_reason: Optional[str]

    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class OrderListResponse(BaseModel):
    items: list[OrderResponse]
    total: int
    page: int
    page_size: int


@router.get("", response_model=OrderListResponse)
async def list_orders(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[OrderStatus] = None,
    client_id: Optional[str] = None,
    carrier_id: Optional[str] = None,
    dispatcher_id: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    search: Optional[str] = None,
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """List orders with pagination and filters."""
    where = {"tenantId": tenant.id}

    if status:
        where["status"] = status

    if client_id:
        where["clientId"] = client_id

    if carrier_id:
        where["carrierId"] = carrier_id

    if dispatcher_id:
        where["dispatcherId"] = dispatcher_id

    if date_from or date_to:
        pickup_filter = {}
        if date_from:
            pickup_filter["gte"] = datetime.fromisoformat(date_from)
        if date_to:
            pickup_filter["lte"] = datetime.fromisoformat(date_to)
        where["pickupDate"] = pickup_filter

    if search:
        where["OR"] = [
            {"orderNumber": {"contains": search, "mode": "insensitive"}},
            {"client": {"name": {"contains": search, "mode": "insensitive"}}},
            {"carrier": {"name": {"contains": search, "mode": "insensitive"}}},
            {"pickupCity": {"contains": search, "mode": "insensitive"}},
            {"deliveryCity": {"contains": search, "mode": "insensitive"}},
        ]

    total = await db.order.count(where=where)
    orders = await db.order.find_many(
        where=where,
        skip=(page - 1) * page_size,
        take=page_size,
        order={"createdAt": "desc"},
        include={
            "client": True,
            "carrier": True,
            "vehicle": True,
            "driver": True,
            "dispatcher": True,
            "route": True,
        },
    )

    return OrderListResponse(
        items=[OrderResponse.model_validate(o) for o in orders],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
async def create_order(
    data: OrderCreate,
    user=Depends(require_dispatcher),
    tenant=Depends(get_current_tenant),
):
    """Create new order with auto-generated order number."""
    # Generate order number: ZLE/YYYY/NNNNN
    year = datetime.now().year
    count = await db.order.count(
        where={"tenantId": tenant.id, "createdAt": {"gte": datetime(year, 1, 1)}}
    )
    order_number = f"ZLE/{year}/{count + 1:05d}"

    # Verify client exists
    client = await db.client.find_first(
        where={"id": data.client_id, "tenantId": tenant.id}
    )
    if not client:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Client not found",
        )

    # Verify carrier if provided
    if data.carrier_id:
        carrier = await db.carrier.find_first(
            where={"id": data.carrier_id, "tenantId": tenant.id}
        )
        if not carrier:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Carrier not found",
            )

    # Verify vehicle if provided
    if data.vehicle_id:
        vehicle = await db.vehicle.find_first(
            where={"id": data.vehicle_id, "tenantId": tenant.id}
        )
        if not vehicle:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Vehicle not found",
            )

    # Verify driver if provided
    if data.driver_id:
        driver = await db.driver.find_first(
            where={"id": data.driver_id, "tenantId": tenant.id}
        )
        if not driver:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Driver not found",
            )

    order_data = data.model_dump()
    carrier_id = order_data.pop("carrier_id", None)
    vehicle_id = order_data.pop("vehicle_id", None)
    driver_id = order_data.pop("driver_id", None)

    order = await db.order.create(
        data={
            **order_data,
            "tenantId": tenant.id,
            "orderNumber": order_number,
            "carrierId": carrier_id,
            "vehicleId": vehicle_id,
            "driverId": driver_id,
            "dispatcherId": user.id,
            "status": OrderStatus.NEW,
        }
    )

    # Create event
    await db.orderevent.create(
        data={
            "tenantId": tenant.id,
            "orderId": order.id,
            "type": "CREATED",
            "description": f"Order created: {order_number}",
            "userId": user.id,
        }
    )

    logger.info("order_created", order_id=order.id, order_number=order_number, tenant_id=tenant.id)
    return OrderResponse.model_validate(order)


@router.get("/{order_id}", response_model=OrderResponse)
async def get_order(
    order_id: str,
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """Get order by ID with all relations."""
    order = await db.order.find_first(
        where={"id": order_id, "tenantId": tenant.id},
        include={
            "client": True,
            "carrier": True,
            "vehicle": True,
            "driver": True,
            "dispatcher": True,
            "route": True,
            "documents": True,
            "events": {"orderBy": {"createdAt": "desc"}, "take": 50},
        },
    )

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found",
        )

    return OrderResponse.model_validate(order)


@router.patch("/{order_id}", response_model=OrderResponse)
async def update_order(
    order_id: str,
    data: OrderUpdate,
    user=Depends(require_dispatcher),
    tenant=Depends(get_current_tenant),
):
    """Update order."""
    order = await db.order.find_first(
        where={"id": order_id, "tenantId": tenant.id}
    )

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found",
        )

    update_data = data.model_dump(exclude_unset=True)

    # Handle status transitions
    if "status" in update_data:
        new_status = update_data["status"]
        old_status = order.status

        # Set timestamps based on status
        if new_status == OrderStatus.ACCEPTED and old_status != OrderStatus.ACCEPTED:
            update_data["confirmedAt"] = datetime.now()
        elif new_status == OrderStatus.LOADING and old_status != OrderStatus.LOADING:
            update_data["startedAt"] = datetime.now()
        elif new_status == OrderStatus.DELIVERED and old_status != OrderStatus.DELIVERED:
            update_data["completedAt"] = datetime.now()
        elif new_status == OrderStatus.CANCELLED:
            update_data["cancelledAt"] = datetime.now()

        # Create event
        await db.orderevent.create(
            data={
                "tenantId": tenant.id,
                "orderId": order_id,
                "type": "STATUS_CHANGED",
                "description": f"Status changed: {old_status} -> {new_status}",
                "data": {"old_status": old_status, "new_status": new_status},
                "userId": user.id,
            }
        )

    # Handle assignments
    for field, event_type in [
        ("carrierId", "CARRIER_ASSIGNED"),
        ("vehicleId", "VEHICLE_ASSIGNED"),
        ("driverId", "DRIVER_ASSIGNED"),
    ]:
        if field in update_data and update_data[field] != getattr(order, field.replace("Id", "")):
            await db.orderevent.create(
                data={
                    "tenantId": tenant.id,
                    "orderId": order_id,
                    "type": event_type,
                    "description": f"{field} assigned",
                    "data": {"old": getattr(order, field.replace("Id", "")), "new": update_data[field]},
                    "userId": user.id,
                }
            )

    updated = await db.order.update(
        where={"id": order_id},
        data=update_data,
    )

    logger.info("order_updated", order_id=order_id, tenant_id=tenant.id)
    return OrderResponse.model_validate(updated)


@router.post("/{order_id}/calculate-margin")
async def calculate_margin(
    order_id: str,
    user=Depends(require_dispatcher),
    tenant=Depends(get_current_tenant),
):
    """Calculate margin for order using OSRM for distance/fuel/toll."""
    order = await db.order.find_first(
        where={"id": order_id, "tenantId": tenant.id},
        include={"vehicle": True, "carrier": True},
    )

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found",
        )

    # TODO: Call OSRM API to get distance, duration, tolls
    # For now, return mock calculation
    distance_km = 350  # Mock
    duration_min = 300  # Mock
    fuel_cost = distance_km * (order.vehicle.avgConsumption if order.vehicle else 28) / 100 * 7.5  # 7.5 PLN/l
    toll_cost = distance_km * 0.15  # Mock toll rate
    empty_km = 50  # Mock

    carrier_cost = order.carrier_rate or 0
    total_cost = carrier_cost + fuel_cost + toll_cost
    margin_amount = order.client_rate - total_cost
    margin_percent = (margin_amount / order.client_rate * 100) if order.client_rate > 0 else 0

    # Update order with calculated values
    await db.order.update(
        where={"id": order_id},
        data={
            "totalDistanceKm": distance_km,
            "estimatedDuration": duration_min,
            "fuelCost": fuel_cost,
            "tollCost": toll_cost,
            "emptyKm": empty_km,
            "marginAmount": margin_amount,
            "marginPercent": margin_percent,
        }
    )

    # Create event
    await db.orderevent.create(
        data={
            "tenantId": tenant.id,
            "orderId": order_id,
            "type": "MARGIN_CALCULATED",
            "description": f"Margin calculated: {margin_amount:.2f} {order.client_currency} ({margin_percent:.1f}%)",
            "data": {
                "distance_km": distance_km,
                "fuel_cost": fuel_cost,
                "toll_cost": toll_cost,
                "carrier_cost": carrier_cost,
                "margin_amount": margin_amount,
                "margin_percent": margin_percent,
            },
            "userId": user.id,
            "aiGenerated": True,
        }
    )

    return {
        "distance_km": distance_km,
        "duration_min": duration_min,
        "fuel_cost": fuel_cost,
        "toll_cost": toll_cost,
        "empty_km": empty_km,
        "carrier_cost": carrier_cost,
        "total_cost": total_cost,
        "client_revenue": order.client_rate,
        "margin_amount": margin_amount,
        "margin_percent": margin_percent,
        "recommendation": "TAKE" if margin_percent > 15 else "NEGOTIATE" if margin_percent > 5 else "REJECT",
    }


@router.post("/{order_id}/find-carriers")
async def find_carriers(
    order_id: str,
    user=Depends(require_dispatcher),
    tenant=Depends(get_current_tenant),
):
    """AI Carrier Matcher - find best carriers for order."""
    order = await db.order.find_first(
        where={"id": order_id, "tenantId": tenant.id},
        include={"vehicle": True},
    )

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found",
        )

    # Get available carriers with vehicles
    carriers = await db.carrier.find_many(
        where={
            "tenantId": tenant.id,
            "isActive": True,
            "isVerified": True,
        },
        include={"vehicles": {"where": {"isActive": True}}},
    )

    # Score carriers (simplified - in production use AI)
    scored = []
    for c in carriers:
        for v in c.vehicles:
            if v.type == order.load_type or order.load_type == LoadType.FTL:
                score = c.rating * 10  # Base score from rating
                # Add distance bonus if vehicle has GPS
                scored.append({
                    "carrier": {"id": c.id, "name": c.name, "rating": c.rating},
                    "vehicle": {"id": v.id, "reg_number": v.regNumber, "type": v.type},
                    "score": score,
                    "estimated_rate": order.client_rate * 0.8,  # Mock
                })

    # Sort by score desc
    scored.sort(key=lambda x: x["score"], reverse=True)

    # Create event
    await db.orderevent.create(
        data={
            "tenantId": tenant.id,
            "orderId": order_id,
            "type": "AI_RECOMMENDATION",
            "description": f"AI Carrier Matcher found {len(scored)} options",
            "data": {"top_3": scored[:3]},
            "userId": user.id,
            "aiGenerated": True,
        }
    )

    return {"recommendations": scored[:10]}


@router.post("/{order_id}/plan-route")
async def plan_route(
    order_id: str,
    user=Depends(require_dispatcher),
    tenant=Depends(get_current_tenant),
):
    """Plan route using OSRM."""
    order = await db.order.find_first(
        where={"id": order_id, "tenantId": tenant.id},
    )

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found",
        )

    # TODO: Call OSRM API
    # For now, create mock route
    route = await db.route.create(
        data={
            "tenantId": tenant.id,
            "orderId": order_id,
            "geometry": {
                "type": "LineString",
                "coordinates": [
                    [order.pickupLng or 22.5, order.pickupLat or 51.2],
                    [order.deliveryLng or 16.9, order.deliveryLat or 52.4],
                ],
            },
            "distanceKm": 350,
            "durationMin": 300,
            "fuelCost": 735,
            "tollCost": 52,
            "waypoints": [
                {"address": order.pickup_address, "city": order.pickup_city, "type": "pickup"},
                {"address": order.delivery_address, "city": order.delivery_city, "type": "delivery"},
            ],
        }
    )

    # Update order with route data
    await db.order.update(
        where={"id": order_id},
        data={
            "totalDistanceKm": 350,
            "estimatedDuration": 300,
            "fuelCost": 735,
            "tollCost": 52,
        }
    )

    # Create event
    await db.orderevent.create(
        data={
            "tenantId": tenant.id,
            "orderId": order_id,
            "type": "ROUTE_CALCULATED",
            "description": "Route planned via OSRM",
            "data": {"distance_km": 350, "duration_min": 300},
            "userId": user.id,
            "aiGenerated": True,
        }
    )

    return {"route_id": route.id, "distance_km": 350, "duration_min": 300}


@router.get("/{order_id}/events")
async def get_order_events(
    order_id: str,
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """Get order event history."""
    order = await db.order.find_first(
        where={"id": order_id, "tenantId": tenant.id}
    )

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found",
        )

    events = await db.orderevent.find_many(
        where={"tenantId": tenant.id, "orderId": order_id},
        order={"createdAt": "desc"},
        take=100,
    )

    return {"items": events}


@router.get("/{order_id}/margin-breakdown")
async def get_margin_breakdown(
    order_id: str,
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """Get detailed margin breakdown."""
    order = await db.order.find_first(
        where={"id": order_id, "tenantId": tenant.id},
        include={"client": True, "carrier": True, "vehicle": True, "route": True},
    )

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found",
        )

    revenue = order.client_rate
    carrier_cost = order.carrier_rate or 0
    fuel_cost = order.fuelCost or 0
    toll_cost = order.tollCost or 0
    other_costs = 0  # TODO: additional costs

    total_cost = carrier_cost + fuel_cost + toll_cost + other_costs
    margin = revenue - total_cost
    margin_pct = (margin / revenue * 100) if revenue > 0 else 0

    return {
        "revenue": revenue,
        "currency": order.client_currency,
        "costs": {
            "carrier": carrier_cost,
            "fuel": fuel_cost,
            "tolls": toll_cost,
            "other": other_costs,
            "total": total_cost,
        },
        "margin_amount": margin,
        "margin_percent": margin_pct,
        "distance_km": order.totalDistanceKm,
        "empty_km": order.emptyKm,
    }