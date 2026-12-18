# Auth Endpoints
from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr
from app.core.config import settings
from app.core.security import verify_password, get_password_hash, create_access_token
from app.db.prisma import db
from app.api.v1.endpoints.auth import get_current_user
import structlog

logger = structlog.get_logger()

router = APIRouter()


# Schemas
class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    name: str
    company_name: str
    company_slug: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict


class UserResponse(BaseModel):
    id: str
    email: str
    name: str | None
    role: str
    tenant_id: str
    tenant_name: str
    tenant_slug: str


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(data: RegisterRequest):
    """Register new tenant and owner user."""
    # Check if tenant slug exists
    existing_tenant = await db.tenant.find_unique(where={"slug": data.company_slug})
    if existing_tenant:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Company slug already taken",
        )

    # Check if user exists in any tenant
    existing_user = await db.user.find_first(where={"email": data.email})
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )

    # Create tenant
    tenant = await db.tenant.create(
        data={
            "name": data.company_name,
            "slug": data.company_slug,
            "settings": {
                "ai_can_commit_financial": False,
                "ai_max_rate_deviation_pct": 5,
                "ai_require_approval_for": [
                    "new_carrier",
                    "rate_above_limit",
                    "contract_change",
                    "cancellation",
                ],
            },
        }
    )

    # Create owner user
    user = await db.user.create(
        data={
            "email": data.email,
            "name": data.name,
            "passwordHash": get_password_hash(data.password),
            "role": "OWNER",
            "tenantId": tenant.id,
        }
    )

    # Create access token
    access_token = create_access_token(
        data={"sub": user.id, "tenant_id": tenant.id},
        expires_delta=timedelta(seconds=settings.JWT_EXPIRES_IN),
    )

    logger.info("user_registered", user_id=user.id, tenant_id=tenant.id)

    return TokenResponse(
        access_token=access_token,
        user={
            "id": user.id,
            "email": user.email,
            "name": user.name,
            "role": user.role,
            "tenant_id": tenant.id,
            "tenant_name": tenant.name,
            "tenant_slug": tenant.slug,
        },
    )


@router.post("/login", response_model=TokenResponse)
async def login(data: LoginRequest):
    """Login user."""
    user = await db.user.find_first(
        where={"email": data.email},
        include={"tenant": True},
    )

    if not user or not verify_password(data.password, user.passwordHash or ""):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )

    access_token = create_access_token(
        data={"sub": user.id, "tenant_id": user.tenantId},
        expires_delta=timedelta(seconds=settings.JWT_EXPIRES_IN),
    )

    logger.info("user_logged_in", user_id=user.id, tenant_id=user.tenantId)

    return TokenResponse(
        access_token=access_token,
        user={
            "id": user.id,
            "email": user.email,
            "name": user.name,
            "role": user.role,
            "tenant_id": user.tenantId,
            "tenant_name": user.tenant.name,
            "tenant_slug": user.tenant.slug,
        },
    )


@router.get("/me", response_model=UserResponse)
async def get_me(user=Depends(get_current_user)):
    """Get current user profile."""
    return UserResponse(
        id=user.id,
        email=user.email,
        name=user.name,
        role=user.role,
        tenant_id=user.tenantId,
        tenant_name=user.tenant.name,
        tenant_slug=user.tenant.slug,
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(user=Depends(get_current_user)):
    """Refresh access token."""
    access_token = create_access_token(
        data={"sub": user.id, "tenant_id": user.tenantId},
        expires_delta=timedelta(seconds=settings.JWT_EXPIRES_IN),
    )

    return TokenResponse(
        access_token=access_token,
        user={
            "id": user.id,
            "email": user.email,
            "name": user.name,
            "role": user.role,
            "tenant_id": user.tenantId,
            "tenant_name": user.tenant.name,
            "tenant_slug": user.tenant.slug,
        },
    )