# Assignments Endpoints - Przydziały pojazdów/kierowców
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
class AssignmentStatus(str):
    PLANNED = "PLANNED"
    ACTIVE = "ACTIVE"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


# Schemas
class AssignmentBase(BaseModel):
    vehicle_id: str
    driver_id: Optional[str] = None
    order_id: Optional[str] = None
    start_date: datetime
    end_date: Optional[datetime] = None
    status: AssignmentStatus = AssignmentStatus.PLANNED
    notes: Optional[str] = None


class AssignmentCreate(AssignmentBase):
    pass


class AssignmentUpdate(BaseModel):
    driver_id: Optional[str] = None
    order_id: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    status: Optional[AssignmentStatus] = None
    notes: Optional[str] = None


class AssignmentResponse(AssignmentBase):
    id: str
    tenant_id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class AssignmentListResponse(BaseModel):
    items: list[AssignmentResponse]
    total: int
    page: int
    page_size: int


@router.get("", response_model=AssignmentListResponse)
async def list_assignments(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    vehicle_id: Optional[str] = None,
    driver_id: Optional[str] = None,
    order_id: Optional[str] = None,
    status: Optional[AssignmentStatus] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """List assignments with filters."""
    where = {"tenantId": tenant.id}

    if vehicle_id:
        where["vehicleId"] = vehicle_id

    if driver_id:
        where["driverId"] = driver_id

    if order_id:
        where["orderId"] = order_id

    if status:
        where["status"] = status

    if date_from or date_to:
        date_filter = {}
        if date_from:
            date_filter["gte"] = datetime.fromisoformat(date_from)
        if date_to:
            date_filter["lte"] = datetime.fromisoformat(date_to)
        where["startDate"] = date_filter

    total = await db.assignment.count(where=where)
    assignments = await db.assignment.find_many(
        where=where,
        skip=(page - 1) * page_size,
        take=page_size,
        order={"startDate": "desc"},
        include={"vehicle": True, "driver": True, "order": True},
    )

    return AssignmentListResponse(
        items=[AssignmentResponse.model_validate(a) for a in assignments],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/calendar")
async def get_assignments_calendar(
    date_from: str,
    date_to: str,
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """Get assignments for calendar view."""
    assignments = await db.assignment.find_many(
        where={
            "tenantId": tenant.id,
            "startDate": {"lte": datetime.fromisoformat(date_to)},
            "OR": [
                {"endDate": None},
                {"endDate": {"gte": datetime.fromisoformat(date_from)}},
            ],
        },
        include={"vehicle": True, "driver": True, "order": {"include": {"client": True}}},
    )

    # Format for calendar
    events = []
    for a in assignments:
        events.append({
            "id": a.id,
            "title": f"{a.vehicle.regNumber}" + (f" - {a.driver.firstName} {a.driver.lastName}" if a.driver else ""),
            "start": a.startDate.isoformat(),
            "end": a.endDate.isoformat() if a.endDate else None,
            "vehicle_id": a.vehicleId,
            "driver_id": a.driverId,
            "order_id": a.orderId,
            "order_number": a.order.orderNumber if a.order else None,
            "client_name": a.order.client.name if a.order else None,
            "status": a.status,
        })

    return {"events": events}


@router.post("", response_model=AssignmentResponse, status_code=status.HTTP_201_CREATED)
async def create_assignment(
    data: AssignmentCreate,
    user=Depends(require_dispatcher),
    tenant=Depends(get_current_tenant),
):
    """Create new assignment."""
    # Verify vehicle
    vehicle = await db.vehicle.find_first(where={"id": data.vehicle_id, "tenantId": tenant.id})
    if not vehicle:
        raise HTTPException(status_code=400, detail="Vehicle not found")

    # Verify driver if provided
    if data.driver_id:
        driver = await db.driver.find_first(where={"id": data.driver_id, "tenantId": tenant.id})
        if not driver:
            raise HTTPException(status_code=400, detail="Driver not found")

        # Check if driver already has active assignment overlapping
        overlapping = await db.assignment.find_first(
            where={
                "tenantId": tenant.id,
                "driverId": data.driver_id,
                "status": {"in": ["PLANNED", "ACTIVE"]},
                "startDate": {"lte": data.end_date or datetime.max},
                "OR": [
                    {"endDate": None},
                    {"endDate": {"gte": data.start_date}},
                ],
            }
        )
        if overlapping:
            raise HTTPException(
                status_code=400,
                detail=f"Driver already assigned to vehicle {overlapping.vehicleId} in overlapping period",
            )

    # Check if vehicle already has active assignment overlapping
    overlapping_vehicle = await db.assignment.find_first(
        where={
            "tenantId": tenant.id,
            "vehicleId": data.vehicle_id,
            "status": {"in": ["PLANNED", "ACTIVE"]},
            "startDate": {"lte": data.end_date or datetime.max},
            "OR": [
                {"endDate": None},
                {"endDate": {"gte": data.start_date}},
            ],
        }
    )
    if overlapping_vehicle:
        raise HTTPException(
            status_code=400,
            detail=f"Vehicle already assigned to driver {overlapping_vehicle.driverId} in overlapping period",
        )

    # Verify order if provided
    if data.order_id:
        order = await db.order.find_first(where={"id": data.order_id, "tenantId": tenant.id})
        if not order:
            raise HTTPException(status_code=400, detail="Order not found")

    assignment = await db.assignment.create(
        data={
            **data.model_dump(),
            "tenantId": tenant.id,
        }
    )

    # Update vehicle driver if active
    if data.driver_id and data.status == "ACTIVE":
        await db.vehicle.update(
            where={"id": data.vehicle_id},
            data={"driverId": data.driver_id},
        )
        await db.driver.update(
            where={"id": data.driver_id},
            data={"vehicleId": data.vehicle_id},
        )

    logger.info("assignment_created", assignment_id=assignment.id, tenant_id=tenant.id)
    return AssignmentResponse.model_validate(assignment)


@router.get("/{assignment_id}", response_model=AssignmentResponse)
async def get_assignment(
    assignment_id: str,
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """Get assignment by ID."""
    assignment = await db.assignment.find_first(
        where={"id": assignment_id, "tenantId": tenant.id},
        include={"vehicle": True, "driver": True, "order": True},
    )

    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")

    return AssignmentResponse.model_validate(assignment)


@router.patch("/{assignment_id}", response_model=AssignmentResponse)
async def update_assignment(
    assignment_id: str,
    data: AssignmentUpdate,
    user=Depends(require_dispatcher),
    tenant=Depends(get_current_tenant),
):
    """Update assignment."""
    assignment = await db.assignment.find_first(where={"id": assignment_id, "tenantId": tenant.id})

    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")

    update_data = data.model_dump(exclude_unset=True)

    # Handle driver change
    if "driver_id" in update_data and update_data["driver_id"] != assignment.driverId:
        # Remove old driver from vehicle
        if assignment.driverId:
            await db.vehicle.update(
                where={"id": assignment.vehicleId},
                data={"driverId": None},
            )
            await db.driver.update(
                where={"id": assignment.driverId},
                data={"vehicleId": None},
            )

        # Assign new driver if active
        if update_data["driver_id"] and assignment.status == "ACTIVE":
            await db.vehicle.update(
                where={"id": assignment.vehicleId},
                data={"driverId": update_data["driver_id"]},
            )
            await db.driver.update(
                where={"id": update_data["driver_id"]},
                data={"vehicleId": assignment.vehicleId},
            )

    # Handle status change to COMPLETED
    if "status" in update_data and update_data["status"] == "COMPLETED":
        update_data["endDate"] = datetime.now()

    updated = await db.assignment.update(
        where={"id": assignment_id},
        data=update_data,
    )

    logger.info("assignment_updated", assignment_id=assignment_id, tenant_id=tenant.id)
    return AssignmentResponse.model_validate(updated)


@router.delete("/{assignment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_assignment(
    assignment_id: str,
    user=Depends(require_dispatcher),
    tenant=Depends(get_current_tenant),
):
    """Delete assignment."""
    assignment = await db.assignment.find_first(where={"id": assignment_id, "tenantId": tenant.id})

    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")

    # Clear driver from vehicle if this was the active assignment
    if assignment.status == "ACTIVE" and assignment.driverId:
        await db.vehicle.update(
            where={"id": assignment.vehicleId},
            data={"driverId": None},
        )
        await db.driver.update(
            where={"id": assignment.driverId},
            data={"vehicleId": None},
        )

    await db.assignment.delete(where={"id": assignment_id})
    logger.info("assignment_deleted", assignment_id=assignment_id, tenant_id=tenant.id)