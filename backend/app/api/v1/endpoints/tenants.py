# Tenants Endpoints
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from app.db.prisma import db
from app.api.v1.endpoints.auth import get_current_user, get_current_tenant, require_owner
import structlog

logger = structlog.get_logger()

router = APIRouter()


class TenantSettings(BaseModel):
    ai_can_commit_financial: bool = False
    ai_max_rate_deviation_pct: int = 5
    ai_require_approval_for: list[str] = [
        "new_carrier",
        "rate_above_limit",
        "contract_change",
        "cancellation",
    ]


class TenantResponse(BaseModel):
    id: str
    name: str
    slug: str
    settings: dict
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True


@router.get("/me", response_model=TenantResponse)
async def get_my_tenant(
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """Get current tenant info."""
    return TenantResponse.model_validate(tenant)


@router.patch("/me", response_model=TenantResponse)
async def update_tenant(
    data: TenantSettings,
    user=Depends(require_owner),
    tenant=Depends(get_current_tenant),
):
    """Update tenant settings (owner only)."""
    updated = await db.tenant.update(
        where={"id": tenant.id},
        data={"settings": data.model_dump()},
    )

    logger.info("tenant_updated", tenant_id=tenant.id)
    return TenantResponse.model_validate(updated)


@router.get("/me/users")
async def get_tenant_users(
    user=Depends(require_owner),
    tenant=Depends(get_current_tenant),
):
    """List all users in tenant."""
    users = await db.user.find_many(
        where={"tenantId": tenant.id},
        order={"createdAt": "desc"},
    )

    return {
        "items": [
            {
                "id": u.id,
                "email": u.email,
                "name": u.name,
                "role": u.role,
                "created_at": u.createdAt.isoformat(),
                "last_login_at": u.lastLoginAt.isoformat() if u.lastLoginAt else None,
            }
            for u in users
        ]
    }