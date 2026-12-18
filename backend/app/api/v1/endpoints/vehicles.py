# Vehicles Endpoints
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
class VehicleBase(BaseModel):
    reg_number: str = Field(..., min_length=1, max_length=20)
    vin: Optional[str] = None
    brand: Optional[str] = None
    model: Optional[str] = None
    year: Optional[int] = None
    type: str = "TRUCK_1360"
    capacity_kg: Optional[int] = None
    capacity_m3: Optional[int] = None
    capacity_ldm: Optional[int] = None
    fuel_type: str = "DIESEL"
    avg_consumption: float = 28.0
    gps_device_id: Optional[str] = None
    is_own: bool = False
    next_inspection: Optional[datetime] = None
    next_tacho_calib: Optional[datetime] = None


class VehicleCreate(VehicleBase):
    carrier_id: Optional[str] = None


class VehicleUpdate(BaseModel):
    reg_number: Optional[str] = Field(None, min_length=1, max_length=20)
    vin: Optional[str] = None
    brand: Optional[str] = None
    model: Optional[str] = None
    year: Optional[int] = None
    type: Optional[str] = None
    capacity_kg: Optional[int] = None
    capacity_m3: Optional[int] = None
    capacity_ldm: Optional[int] = None
    fuel_type: Optional[str] = None
    avg_consumption: Optional[float] = None
    gps_device_id: Optional[str] = None
    carrier_id: Optional[str] = None
    is_own: Optional[bool] = None
    is_active: Optional[bool] = None
    next_inspection: Optional[datetime] = None
    next_tacho_calib: Optional[datetime] = None


class VehicleResponse(VehicleBase):
    id: str
    tenant_id: str
    carrier_id: Optional[str]
    is_active: bool
    driver_id: Optional[str] = None
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True


class VehicleListResponse(BaseModel):
    items: list[VehicleResponse]
    total: int
    page: int
    page_size: int


@router.get("", response_model=VehicleListResponse)
async def list_vehicles(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    is_active: Optional[bool] = None,
    is_own: Optional[bool] = None,
    carrier_id: Optional[str] = None,
    type: Optional[str] = None,
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """List vehicles with pagination and filters."""
    where = {"tenantId": tenant.id}

    if is_active is not None:
        where["isActive"] = is_active

    if is_own is not None:
        where["isOwn"] = is_own

    if carrier_id:
        where["carrierId"] = carrier_id

    if type:
        where["type"] = type

    if search:
        where["OR"] = [
            {"regNumber": {"contains": search, "mode": "insensitive"}},
            {"brand": {"contains": search, "mode": "insensitive"}},
            {"model": {"contains": search, "mode": "insensitive"}},
            {"vin": {"contains": search}},
        ]

    total = await db.vehicle.count(where=where)
    vehicles = await db.vehicle.find_many(
        where=where,
        skip=(page - 1) * page_size,
        take=page_size,
        order={"createdAt": "desc"},
        include={"carrier": True, "driver": True},
    )

    return VehicleListResponse(
        items=[VehicleResponse.model_validate(v) for v in vehicles],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/available")
async def get_available_vehicles(
    date_from: str,
    date_to: str,
    type: Optional[str] = None,
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """Get vehicles available for given date range."""
    # Find vehicles that have no orders overlapping with the date range
    # This is a simplified version - in production you'd want more sophisticated logic
    where = {
        "tenantId": tenant.id,
        "isActive": True,
    }

    if type:
        where["type"] = type

    vehicles = await db.vehicle.find_many(
        where=where,
        include={"driver": True, "carrier": True},
    )

    # Filter out vehicles with conflicting orders
    available = []
    for v in vehicles:
        conflicting = await db.order.find_first(
            where={
                "vehicleId": v.id,
                "status": {"in": ["ASSIGNED", "LOADING", "IN_TRANSIT", "UNLOADING"]},
                "OR": [
                    {"pickupDate": {"lte": date_to}, "deliveryDate": {"gte": date_from}},
                ],
            }
        )
        if not conflicting:
            available.append(v)

    return {"items": available, "total": len(available)}


@router.post("", response_model=VehicleResponse, status_code=status.HTTP_201_CREATED)
async def create_vehicle(
    data: VehicleCreate,
    user=Depends(require_dispatcher),
    tenant=Depends(get_current_tenant),
):
    """Create new vehicle."""
    existing = await db.vehicle.find_first(
        where={"tenantId": tenant.id, "regNumber": data.reg_number}
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Vehicle with this registration number already exists",
        )

    vehicle_data = data.model_dump()
    carrier_id = vehicle_data.pop("carrier_id", None)

    vehicle = await db.vehicle.create(
        data={
            **vehicle_data,
            "tenantId": tenant.id,
            "carrierId": carrier_id,
        }
    )

    logger.info("vehicle_created", vehicle_id=vehicle.id, tenant_id=tenant.id)
    return VehicleResponse.model_validate(vehicle)


@router.get("/{vehicle_id}", response_model=VehicleResponse)
async def get_vehicle(
    vehicle_id: str,
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """Get vehicle by ID."""
    vehicle = await db.vehicle.find_first(
        where={"id": vehicle_id, "tenantId": tenant.id},
        include={"carrier": True, "driver": True},
    )

    if not vehicle:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vehicle not found",
        )

    return VehicleResponse.model_validate(vehicle)


@router.patch("/{vehicle_id}", response_model=VehicleResponse)
async def update_vehicle(
    vehicle_id: str,
    data: VehicleUpdate,
    user=Depends(require_dispatcher),
    tenant=Depends(get_current_tenant),
):
    """Update vehicle."""
    vehicle = await db.vehicle.find_first(
        where={"id": vehicle_id, "tenantId": tenant.id}
    )

    if not vehicle:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vehicle not found",
        )

    if data.reg_number and data.reg_number != vehicle.regNumber:
        existing = await db.vehicle.find_first(
            where={"tenantId": tenant.id, "regNumber": data.reg_number, "NOT": {"id": vehicle_id}}
        )
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Vehicle with this registration number already exists",
            )

    update_data = data.model_dump(exclude_unset=True)
    updated = await db.vehicle.update(
        where={"id": vehicle_id},
        data=update_data,
    )

    logger.info("vehicle_updated", vehicle_id=vehicle_id, tenant_id=tenant.id)
    return VehicleResponse.model_validate(updated)