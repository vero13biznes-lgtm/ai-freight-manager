# Tasks Endpoints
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
class TaskType(str):
    CALL = "CALL"
    EMAIL = "EMAIL"
    MEETING = "MEETING"
    FOLLOW_UP = "FOLLOW_UP"
    DOCUMENT = "DOCUMENT"
    QUOTE = "QUOTE"
    OTHER = "OTHER"


class TaskStatus(str):
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
    OVERDUE = "OVERDUE"


class Priority(str):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    URGENT = "URGENT"


# Schemas
class TaskBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    type: TaskType = TaskType.CALL
    status: TaskStatus = TaskStatus.PENDING
    priority: Priority = Priority.MEDIUM
    due_date: Optional[datetime] = None


class TaskCreate(TaskBase):
    client_id: Optional[str] = None
    carrier_id: Optional[str] = None
    contact_id: Optional[str] = None
    deal_id: Optional[str] = None
    assignee_id: str


class TaskUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None
    type: Optional[TaskType] = None
    status: Optional[TaskStatus] = None
    priority: Optional[Priority] = None
    due_date: Optional[datetime] = None


class TaskResponse(TaskBase):
    id: str
    tenant_id: str
    client_id: Optional[str]
    carrier_id: Optional[str]
    contact_id: Optional[str]
    deal_id: Optional[str]
    assignee_id: str
    creator_id: str
    completed_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class TaskListResponse(BaseModel):
    items: list[TaskResponse]
    total: int
    page: int
    page_size: int


@router.get("", response_model=TaskListResponse)
async def list_tasks(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[TaskStatus] = None,
    assignee_id: Optional[str] = None,
    client_id: Optional[str] = None,
    carrier_id: Optional[str] = None,
    deal_id: Optional[str] = None,
    priority: Optional[Priority] = None,
    overdue: Optional[bool] = None,
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """List tasks with filters."""
    where = {"tenantId": tenant.id}

    if status:
        where["status"] = status

    if assignee_id:
        where["assigneeId"] = assignee_id

    if client_id:
        where["clientId"] = client_id

    if carrier_id:
        where["carrierId"] = carrier_id

    if deal_id:
        where["dealId"] = deal_id

    if priority:
        where["priority"] = priority

    if overdue:
        where["dueDate"] = {"lt": datetime.now()}
        where["status"] = {"in": ["PENDING", "IN_PROGRESS"]}

    total = await db.task.count(where=where)
    tasks = await db.task.find_many(
        where=where,
        skip=(page - 1) * page_size,
        take=page_size,
        order={"createdAt": "desc"},
        include={
            "client": True,
            "carrier": True,
            "contact": True,
            "deal": True,
            "assignee": True,
            "creator": True,
        },
    )

    return TaskListResponse(
        items=[TaskResponse.model_validate(t) for t in tasks],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/my", response_model=TaskListResponse)
async def get_my_tasks(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[TaskStatus] = None,
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """Get tasks assigned to current user."""
    where = {"tenantId": tenant.id, "assigneeId": user.id}

    if status:
        where["status"] = status

    total = await db.task.count(where=where)
    tasks = await db.task.find_many(
        where=where,
        skip=(page - 1) * page_size,
        take=page_size,
        order={"dueDate": "asc"},
        include={"client": True, "carrier": True, "deal": True},
    )

    return TaskListResponse(
        items=[TaskResponse.model_validate(t) for t in tasks],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(
    data: TaskCreate,
    user=Depends(require_dispatcher),
    tenant=Depends(get_current_tenant),
):
    """Create new task."""
    # Validate assignee
    assignee = await db.user.find_first(where={"id": data.assignee_id, "tenantId": tenant.id})
    if not assignee:
        raise HTTPException(status_code=400, detail="Assignee not found")

    # Validate entities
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

    task_data = data.model_dump()
    client_id = task_data.pop("client_id", None)
    carrier_id = task_data.pop("carrier_id", None)
    contact_id = task_data.pop("contact_id", None)
    deal_id = task_data.pop("deal_id", None)
    assignee_id = task_data.pop("assignee_id")

    task = await db.task.create(
        data={
            **task_data,
            "tenantId": tenant.id,
            "clientId": client_id,
            "carrierId": carrier_id,
            "contactId": contact_id,
            "dealId": deal_id,
            "assigneeId": assignee_id,
            "creatorId": user.id,
        }
    )

    # Create activity
    await db.activity.create(
        data={
            "tenantId": tenant.id,
            "type": "TASK",
            "subject": f"Utworzono zadanie: {task.title}",
            "description": task.description,
            "taskId": task.id,
            "clientId": client_id,
            "carrierId": carrier_id,
            "dealId": deal_id,
            "userId": user.id,
        }
    )

    logger.info("task_created", task_id=task.id, tenant_id=tenant.id)
    return TaskResponse.model_validate(task)


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(
    task_id: str,
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """Get task by ID."""
    task = await db.task.find_first(
        where={"id": task_id, "tenantId": tenant.id},
        include={
            "client": True,
            "carrier": True,
            "contact": True,
            "deal": True,
            "assignee": True,
            "creator": True,
            "activities": {"orderBy": {"date": "desc"}},
        },
    )

    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    return TaskResponse.model_validate(task)


@router.patch("/{task_id}", response_model=TaskResponse)
async def update_task(
    task_id: str,
    data: TaskUpdate,
    user=Depends(require_dispatcher),
    tenant=Depends(get_current_tenant),
):
    """Update task."""
    task = await db.task.find_first(where={"id": task_id, "tenantId": tenant.id})

    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    update_data = data.model_dump(exclude_unset=True)

    # Handle completion
    if "status" in update_data and update_data["status"] == "COMPLETED" and task.status != "COMPLETED":
        update_data["completedAt"] = datetime.now()

    updated = await db.task.update(
        where={"id": task_id},
        data=update_data,
    )

    logger.info("task_updated", task_id=task_id, tenant_id=tenant.id)
    return TaskResponse.model_validate(updated)


@router.post("/{task_id}/complete")
async def complete_task(
    task_id: str,
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """Mark task as completed."""
    task = await db.task.find_first(where={"id": task_id, "tenantId": tenant.id})

    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    if task.status == "COMPLETED":
        raise HTTPException(status_code=400, detail="Task already completed")

    updated = await db.task.update(
        where={"id": task_id},
        data={"status": "COMPLETED", "completedAt": datetime.now()},
    )

    # Create activity
    await db.activity.create(
        data={
            "tenantId": tenant.id,
            "type": "TASK",
            "subject": f"Zadanie ukończone: {task.title}",
            "taskId": task_id,
            "clientId": task.clientId,
            "carrierId": task.carrierId,
            "dealId": task.dealId,
            "userId": user.id,
        }
    )

    return TaskResponse.model_validate(updated)