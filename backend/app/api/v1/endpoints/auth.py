# Auth Dependencies
from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.core.security import decode_token
from app.db.prisma import db
import structlog

logger = structlog.get_logger()

security = HTTPBearer(auto_error=False)


async def get_current_user(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)):
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = decode_token(credentials.credentials)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id = payload.get("sub")
    tenant_id = payload.get("tenant_id")

    if not user_id or not tenant_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
        )

    user = await db.user.find_unique(
        where={"id": user_id},
        include={"tenant": True},
    )

    if not user or user.tenantId != tenant_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )

    return user


async def get_current_tenant(user=Depends(get_current_user)):
    return user.tenant


def require_role(*allowed_roles: str):
    async def role_checker(user=Depends(get_current_user)):
        if user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )
        return user
    return role_checker


# Common role dependencies
require_owner = require_role("OWNER")
require_manager = require_role("OWNER", "MANAGER")
require_dispatcher = require_role("OWNER", "MANAGER", "DISPATCHER")
require_accountant = require_role("OWNER", "MANAGER", "ACCOUNTANT")
require_driver = require_role("OWNER", "MANAGER", "DISPATCHER", "DRIVER")