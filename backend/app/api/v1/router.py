# API Router
from fastapi import APIRouter

from app.api.v1.endpoints import (
    auth_endpoints as auth,
    tenants,
    clients,
    carriers,
    vehicles,
    drivers,
    orders,
    routes,
    documents,
    invoices,
    dashboard,
    ai,
    contacts,
    activities,
    deals,
    tasks,
    assignments,
)

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(tenants.router, prefix="/tenants", tags=["tenants"])
api_router.include_router(clients.router, prefix="/clients", tags=["clients"])
api_router.include_router(carriers.router, prefix="/carriers", tags=["carriers"])
api_router.include_router(vehicles.router, prefix="/vehicles", tags=["vehicles"])
api_router.include_router(drivers.router, prefix="/drivers", tags=["drivers"])
api_router.include_router(orders.router, prefix="/orders", tags=["orders"])
api_router.include_router(routes.router, prefix="/routes", tags=["routes"])
api_router.include_router(documents.router, prefix="/documents", tags=["documents"])
api_router.include_router(invoices.router, prefix="/invoices", tags=["invoices"])
api_router.include_router(dashboard.router, prefix="/dashboard", tags=["dashboard"])
api_router.include_router(ai.router, prefix="/ai", tags=["ai"])
api_router.include_router(contacts.router, prefix="/contacts", tags=["contacts"])
api_router.include_router(activities.router, prefix="/activities", tags=["activities"])
api_router.include_router(deals.router, prefix="/deals", tags=["deals"])
api_router.include_router(tasks.router, prefix="/tasks", tags=["tasks"])
api_router.include_router(assignments.router, prefix="/assignments", tags=["assignments"])