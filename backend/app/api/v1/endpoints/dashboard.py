# Dashboard Endpoints
from typing import Optional
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from app.db.prisma import db
from app.api.v1.endpoints.auth import get_current_user, get_current_tenant, require_owner
import structlog

logger = structlog.get_logger()

router = APIRouter()


@router.get("/kpis")
async def get_kpis(
    days: int = Query(30, ge=1, le=365),
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """Get main KPIs for dashboard."""
    since = datetime.now() - timedelta(days=days)

    # Orders stats
    total_orders = await db.order.count(
        where={"tenantId": tenant.id, "createdAt": {"gte": since}}
    )

    completed_orders = await db.order.count(
        where={
            "tenantId": tenant.id,
            "status": "COMPLETED",
            "completedAt": {"gte": since},
        }
    )

    active_orders = await db.order.count(
        where={
            "tenantId": tenant.id,
            "status": {"in": ["ASSIGNED", "LOADING", "IN_TRANSIT", "UNLOADING"]},
        }
    )

    at_risk_orders = await db.order.count(
        where={
            "tenantId": tenant.id,
            "status": {"in": ["ASSIGNED", "LOADING", "IN_TRANSIT", "UNLOADING"]},
            "deliveryDate": {"lt": datetime.now()},
        }
    )

    # Financial
    orders_with_margin = await db.order.find_many(
        where={
            "tenantId": tenant.id,
            "status": "COMPLETED",
            "completedAt": {"gte": since},
            "marginAmount": {"not": None},
        }
    )

    total_revenue = sum(o.client_rate for o in orders_with_margin)
    total_margin = sum(o.marginAmount or 0 for o in orders_with_margin)
    avg_margin_pct = (total_margin / total_revenue * 100) if total_revenue > 0 else 0

    # Vehicles
    total_vehicles = await db.vehicle.count(
        where={"tenantId": tenant.id, "isActive": True}
    )

    # Drivers
    total_drivers = await db.driver.count(
        where={"tenantId": tenant.id, "isAvailable": True}
    )

    # AI usage
    ai_actions = await db.aiusage.count(
        where={"tenantId": tenant.id, "createdAt": {"gte": since}}
    )

    return {
        "period_days": days,
        "orders": {
            "total": total_orders,
            "completed": completed_orders,
            "active": active_orders,
            "at_risk": at_risk_orders,
        },
        "financial": {
            "revenue": total_revenue,
            "margin": total_margin,
            "avg_margin_pct": round(avg_margin_pct, 1),
        },
        "fleet": {
            "vehicles": total_vehicles,
            "available_drivers": total_drivers,
        },
        "ai": {
            "actions_count": ai_actions,
        },
    }


@router.get("/orders-at-risk")
async def get_orders_at_risk(
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """Get orders at risk of delay."""
    now = datetime.now()

    orders = await db.order.find_many(
        where={
            "tenantId": tenant.id,
            "status": {"in": ["ASSIGNED", "LOADING", "IN_TRANSIT", "UNLOADING"]},
            "deliveryDate": {"lt": now},
        },
        include={"client": True, "carrier": True, "vehicle": True, "driver": True, "route": True},
        take=20,
    )

    return {"items": orders}


@router.get("/top-clients")
async def get_top_clients(
    limit: int = Query(10, ge=1, le=50),
    days: int = Query(30, ge=1, le=365),
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """Get top clients by margin."""
    since = datetime.now() - timedelta(days=days)

    # Get completed orders with margin
    orders = await db.order.find_many(
        where={
            "tenantId": tenant.id,
            "status": "COMPLETED",
            "completedAt": {"gte": since},
            "marginAmount": {"not": None},
        },
        include={"client": True},
    )

    # Aggregate by client
    client_stats = {}
    for o in orders:
        cid = o.clientId
        if cid not in client_stats:
            client_stats[cid] = {
                "client": o.client,
                "orders": 0,
                "revenue": 0,
                "margin": 0,
            }
        client_stats[cid]["orders"] += 1
        client_stats[cid]["revenue"] += o.client_rate
        client_stats[cid]["margin"] += o.marginAmount or 0

    # Sort by margin
    sorted_clients = sorted(
        client_stats.values(),
        key=lambda x: x["margin"],
        reverse=True,
    )

    return {"items": sorted_clients[:limit]}


@router.get("/top-routes")
async def get_top_routes(
    limit: int = Query(10, ge=1, le=50),
    days: int = Query(30, ge=1, le=365),
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """Get most profitable routes."""
    since = datetime.now() - timedelta(days=days)

    orders = await db.order.find_many(
        where={
            "tenantId": tenant.id,
            "status": "COMPLETED",
            "completedAt": {"gte": since},
            "marginAmount": {"not": None},
        },
    )

    route_stats = {}
    for o in orders:
        key = f"{o.pickup_city} -> {o.delivery_city}"
        if key not in route_stats:
            route_stats[key] = {
                "route": key,
                "orders": 0,
                "revenue": 0,
                "margin": 0,
                "total_km": 0,
            }
        route_stats[key]["orders"] += 1
        route_stats[key]["revenue"] += o.client_rate
        route_stats[key]["margin"] += o.marginAmount or 0
        route_stats[key]["total_km"] += o.totalDistanceKm or 0

    sorted_routes = sorted(
        route_stats.values(),
        key=lambda x: x["margin"],
        reverse=True,
    )

    return {"items": sorted_routes[:limit]}


@router.get("/ai-performance")
async def get_ai_performance(
    days: int = Query(30, ge=1, le=365),
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """Get AI usage statistics."""
    since = datetime.now() - timedelta(days=days)

    usage = await db.aiusage.find_many(
        where={"tenantId": tenant.id, "createdAt": {"gte": since}},
    )

    by_feature = {}
    total_tokens = 0
    total_cost = 0

    for u in usage:
        if u.feature not in by_feature:
            by_feature[u.feature] = {"count": 0, "tokens": 0, "cost": 0}
        by_feature[u.feature]["count"] += 1
        by_feature[u.feature]["tokens"] += u.tokensIn + u.tokensOut
        by_feature[u.feature]["cost"] += u.costUsd
        total_tokens += u.tokensIn + u.tokensOut
        total_cost += u.costUsd

    return {
        "total_actions": len(usage),
        "total_tokens": total_tokens,
        "total_cost_usd": total_cost,
        "by_feature": by_feature,
    }


@router.get("/alerts")
async def get_alerts(
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """Get system alerts."""
    alerts = []

    # Upcoming vehicle inspections
    soon = datetime.now() + timedelta(days=30)
    vehicles_due = await db.vehicle.find_many(
        where={
            "tenantId": tenant.id,
            "isActive": True,
            "nextInspection": {"lte": soon},
        },
        take=10,
    )
    for v in vehicles_due:
        alerts.append({
            "type": "inspection_due",
            "severity": "warning",
            "message": f"Vehicle {v.regNumber} inspection due",
            "entity_id": v.id,
            "due_date": v.nextInspection.isoformat() if v.nextInspection else None,
        })

    # Driver licence expiring
    drivers_due = await db.driver.find_many(
        where={
            "tenantId": tenant.id,
            "licenceExp": {"lte": soon},
        },
        take=10,
    )
    for d in drivers_due:
        alerts.append({
            "type": "licence_expiring",
            "severity": "warning",
            "message": f"Driver {d.firstName} {d.lastName} licence expiring",
            "entity_id": d.id,
            "due_date": d.licenceExp.isoformat() if d.licenceExp else None,
        })

    # Overdue invoices
    overdue_invoices = await db.invoice.find_many(
        where={
            "tenantId": tenant.id,
            "status": {"in": ["ISSUED", "SENT"]},
            "dueDate": {"lt": datetime.now()},
        },
        take=10,
    )
    for inv in overdue_invoices:
        alerts.append({
            "type": "invoice_overdue",
            "severity": "error",
            "message": f"Invoice {inv.number} overdue",
            "entity_id": inv.id,
            "due_date": inv.dueDate.isoformat(),
        })

    return {"items": alerts}