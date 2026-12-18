# Carriers Endpoints
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from pydantic import BaseModel, EmailStr, Field
from app.db.prisma import db
from app.api.v1.endpoints.auth import get_current_user, get_current_tenant, require_dispatcher
import structlog

logger = structlog.get_logger()

router = APIRouter()


# Schemas
class CarrierBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    nip: Optional[str] = Field(None, max_length=20)
    address: Optional[str] = None
    city: Optional[str] = None
    country: str = "PL"
    contact_person: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    insurance_num: Optional[str] = None
    insurance_exp: Optional[str] = None
    licences: list[str] = []
    notes: Optional[str] = None


class CarrierCreate(CarrierBase):
    pass


class CarrierUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    nip: Optional[str] = Field(None, max_length=20)
    address: Optional[str] = None
    city: Optional[str] = None
    country: Optional[str] = None
    contact_person: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    insurance_num: Optional[str] = None
    insurance_exp: Optional[str] = None
    licences: Optional[list[str]] = None
    is_verified: Optional[bool] = None
    is_active: Optional[bool] = None
    rating: Optional[float] = Field(None, ge=0, le=5)
    notes: Optional[str] = None


class CarrierResponse(CarrierBase):
    id: str
    tenant_id: str
    is_verified: bool
    is_active: bool
    rating: float
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True


class CarrierListResponse(BaseModel):
    items: list[CarrierResponse]
    total: int
    page: int
    page_size: int


@router.get("", response_model=CarrierListResponse)
async def list_carriers(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    is_active: Optional[bool] = None,
    is_verified: Optional[bool] = None,
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """List carriers with pagination and filters."""
    where = {"tenantId": tenant.id}

    if is_active is not None:
        where["isActive"] = is_active

    if is_verified is not None:
        where["isVerified"] = is_verified

    if search:
        where["OR"] = [
            {"name": {"contains": search, "mode": "insensitive"}},
            {"nip": {"contains": search}},
            {"email": {"contains": search, "mode": "insensitive"}},
            {"city": {"contains": search, "mode": "insensitive"}},
        ]

    total = await db.carrier.count(where=where)
    carriers = await db.carrier.find_many(
        where=where,
        skip=(page - 1) * page_size,
        take=page_size,
        order={"createdAt": "desc"},
    )

    return CarrierListResponse(
        items=[CarrierResponse.model_validate(c) for c in carriers],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=CarrierResponse, status_code=status.HTTP_201_CREATED)
async def create_carrier(
    data: CarrierCreate,
    user=Depends(require_dispatcher),
    tenant=Depends(get_current_tenant),
):
    """Create new carrier."""
    if data.nip:
        existing = await db.carrier.find_first(
            where={"tenantId": tenant.id, "nip": data.nip}
        )
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Carrier with this NIP already exists",
            )

    carrier = await db.carrier.create(
        data={**data.model_dump(), "tenantId": tenant.id}
    )

    logger.info("carrier_created", carrier_id=carrier.id, tenant_id=tenant.id)
    return CarrierResponse.model_validate(carrier)


@router.get("/{carrier_id}", response_model=CarrierResponse)
async def get_carrier(
    carrier_id: str,
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """Get carrier by ID."""
    carrier = await db.carrier.find_first(
        where={"id": carrier_id, "tenantId": tenant.id}
    )

    if not carrier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Carrier not found",
        )

    return CarrierResponse.model_validate(carrier)


@router.patch("/{carrier_id}", response_model=CarrierResponse)
async def update_carrier(
    carrier_id: str,
    data: CarrierUpdate,
    user=Depends(require_dispatcher),
    tenant=Depends(get_current_tenant),
):
    """Update carrier."""
    carrier = await db.carrier.find_first(
        where={"id": carrier_id, "tenantId": tenant.id}
    )

    if not carrier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Carrier not found",
        )

    if data.nip and data.nip != carrier.nip:
        existing = await db.carrier.find_first(
            where={"tenantId": tenant.id, "nip": data.nip, "NOT": {"id": carrier_id}}
        )
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Carrier with this NIP already exists",
            )

    update_data = data.model_dump(exclude_unset=True)
    updated = await db.carrier.update(
        where={"id": carrier_id},
        data=update_data,
    )

    logger.info("carrier_updated", carrier_id=carrier_id, tenant_id=tenant.id)
    return CarrierResponse.model_validate(updated)


@router.get("/{carrier_id}/vehicles")
async def get_carrier_vehicles(
    carrier_id: str,
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """Get vehicles for carrier."""
    carrier = await db.carrier.find_first(
        where={"id": carrier_id, "tenantId": tenant.id}
    )

    if not carrier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Carrier not found",
        )

    vehicles = await db.vehicle.find_many(
        where={"tenantId": tenant.id, "carrierId": carrier_id},
        order={"createdAt": "desc"},
    )

    return {"items": vehicles, "total": len(vehicles)}


@router.get("/{carrier_id}/drivers")
async def get_carrier_drivers(
    carrier_id: str,
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """Get drivers for carrier."""
    carrier = await db.carrier.find_first(
        where={"id": carrier_id, "tenantId": tenant.id}
    )

    if not carrier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Carrier not found",
        )

    drivers = await db.driver.find_many(
        where={"tenantId": tenant.id, "carrierId": carrier_id},
        order={"createdAt": "desc"},
    )

    return {"items": drivers, "total": len(drivers)}


@router.get("/{carrier_id}/rates")
async def get_carrier_rates(
    carrier_id: str,
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """Get rate history for carrier."""
    carrier = await db.carrier.find_first(
        where={"id": carrier_id, "tenantId": tenant.id}
    )

    if not carrier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Carrier not found",
        )

    rates = await db.ratehistory.find_many(
        where={"tenantId": tenant.id, "carrierId": carrier_id},
        order={"date": "desc"},
        take=50,
    )

    return {"items": rates, "total": len(rates)}