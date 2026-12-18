# Drivers Endpoints
from typing import Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, Query
from pydantic import BaseModel, EmailStr, Field
from app.db.prisma import db
from app.api.v1.endpoints.auth import get_current_user, get_current_tenant, require_dispatcher
import structlog

logger = structlog.get_logger()

router = APIRouter()


# Schemas
class DriverBase(BaseModel):
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    phone: Optional[str] = None
    email: Optional[EmailStr] = None
    licence_num: Optional[str] = None
    licence_exp: Optional[datetime] = None
    card_num: Optional[str] = None
    card_exp: Optional[datetime] = None
    adr_cert: bool = False
    adr_exp: Optional[datetime] = None
    notes: Optional[str] = None


class DriverCreate(DriverBase):
    carrier_id: Optional[str] = None
    vehicle_id: Optional[str] = None


class DriverUpdate(BaseModel):
    first_name: Optional[str] = Field(None, min_length=1, max_length=100)
    last_name: Optional[str] = Field(None, min_length=1, max_length=100)
    phone: Optional[str] = None
    email: Optional[EmailStr] = None
    licence_num: Optional[str] = None
    licence_exp: Optional[datetime] = None
    card_num: Optional[str] = None
    card_exp: Optional[datetime] = None
    adr_cert: Optional[bool] = None
    adr_exp: Optional[datetime] = None
    carrier_id: Optional[str] = None
    vehicle_id: Optional[str] = None
    is_available: Optional[bool] = None
    available_from: Optional[datetime] = None
    available_to: Optional[datetime] = None
    notes: Optional[str] = None


class DriverResponse(DriverBase):
    id: str
    tenant_id: str
    carrier_id: Optional[str]
    vehicle_id: Optional[str]
    is_available: bool
    available_from: Optional[datetime]
    available_to: Optional[datetime]
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True


class DriverListResponse(BaseModel):
    items: list[DriverResponse]
    total: int
    page: int
    page_size: int


@router.get("", response_model=DriverListResponse)
async def list_drivers(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    is_available: Optional[bool] = None,
    carrier_id: Optional[str] = None,
    vehicle_id: Optional[str] = None,
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """List drivers with pagination and filters."""
    where = {"tenantId": tenant.id}

    if is_available is not None:
        where["isAvailable"] = is_available

    if carrier_id:
        where["carrierId"] = carrier_id

    if vehicle_id:
        where["vehicleId"] = vehicle_id

    if search:
        where["OR"] = [
            {"firstName": {"contains": search, "mode": "insensitive"}},
            {"lastName": {"contains": search, "mode": "insensitive"}},
            {"phone": {"contains": search}},
            {"email": {"contains": search, "mode": "insensitive"}},
            {"licenceNum": {"contains": search}},
        ]

    total = await db.driver.count(where=where)
    drivers = await db.driver.find_many(
        where=where,
        skip=(page - 1) * page_size,
        take=page_size,
        order={"createdAt": "desc"},
        include={"carrier": True, "vehicle": True},
    )

    return DriverListResponse(
        items=[DriverResponse.model_validate(d) for d in drivers],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/available")
async def get_available_drivers(
    date_from: str,
    date_to: str,
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """Get drivers available for given date range."""
    where = {
        "tenantId": tenant.id,
        "isActive": True,
        "isAvailable": True,
    }

    drivers = await db.driver.find_many(
        where=where,
        include={"vehicle": True, "carrier": True},
    )

    # Filter out drivers with conflicting orders
    available = []
    for d in drivers:
        conflicting = await db.order.find_first(
            where={
                "driverId": d.id,
                "status": {"in": ["ASSIGNED", "LOADING", "IN_TRANSIT", "UNLOADING"]},
                "OR": [
                    {"pickupDate": {"lte": date_to}, "deliveryDate": {"gte": date_from}},
                ],
            }
        )
        if not conflicting:
            available.append(d)

    return {"items": available, "total": len(available)}


@router.post("", response_model=DriverResponse, status_code=status.HTTP_201_CREATED)
async def create_driver(
    data: DriverCreate,
    user=Depends(require_dispatcher),
    tenant=Depends(get_current_tenant),
):
    """Create new driver."""
    driver_data = data.model_dump()
    carrier_id = driver_data.pop("carrier_id", None)
    vehicle_id = driver_data.pop("vehicle_id", None)

    driver = await db.driver.create(
        data={
            **driver_data,
            "tenantId": tenant.id,
            "carrierId": carrier_id,
            "vehicleId": vehicle_id,
        }
    )

    # If assigned to vehicle, update vehicle's driver
    if vehicle_id:
        await db.vehicle.update(
            where={"id": vehicle_id},
            data={"driverId": driver.id},
        )

    logger.info("driver_created", driver_id=driver.id, tenant_id=tenant.id)
    return DriverResponse.model_validate(driver)


@router.get("/{driver_id}", response_model=DriverResponse)
async def get_driver(
    driver_id: str,
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """Get driver by ID."""
    driver = await db.driver.find_first(
        where={"id": driver_id, "tenantId": tenant.id},
        include={"carrier": True, "vehicle": True},
    )

    if not driver:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Driver not found",
        )

    return DriverResponse.model_validate(driver)


@router.patch("/{driver_id}", response_model=DriverResponse)
async def update_driver(
    driver_id: str,
    data: DriverUpdate,
    user=Depends(require_dispatcher),
    tenant=Depends(get_current_tenant),
):
    """Update driver."""
    driver = await db.driver.find_first(
        where={"id": driver_id, "tenantId": tenant.id}
    )

    if not driver:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Driver not found",
        )

    update_data = data.model_dump(exclude_unset=True)
    vehicle_id = update_data.pop("vehicle_id", None)

    updated = await db.driver.update(
        where={"id": driver_id},
        data=update_data,
    )

    # Update vehicle assignment if changed
    if vehicle_id is not None and vehicle_id != driver.vehicleId:
        # Remove from old vehicle
        if driver.vehicleId:
            await db.vehicle.update(
                where={"id": driver.vehicleId},
                data={"driverId": None},
            )
        # Assign to new vehicle
        if vehicle_id:
            await db.vehicle.update(
                where={"id": vehicle_id},
                data={"driverId": driver_id},
            )

    logger.info("driver_updated", driver_id=driver_id, tenant_id=tenant.id)
    return DriverResponse.model_validate(updated)