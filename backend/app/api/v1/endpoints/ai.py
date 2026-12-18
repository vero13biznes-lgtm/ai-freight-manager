# AI Endpoints
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from app.db.prisma import db
from app.api.v1.endpoints.auth import get_current_user, get_current_tenant, require_dispatcher
import structlog

logger = structlog.get_logger()

router = APIRouter()


# Schemas
class AnalyzeEmailRequest(BaseModel):
    email_content: str
    subject: str = ""
    sender: str = ""


class HuntLoadsRequest(BaseModel):
    vehicle_id: Optional[str] = None
    date_from: str
    date_to: str
    radius_km: int = 100


class MatchCarrierRequest(BaseModel):
    order_id: str
    max_results: int = 5


class NegotiateRateRequest(BaseModel):
    order_id: str
    carrier_id: str
    target_rate: float
    max_rate: float


class MonitorOrdersRequest(BaseModel):
    pass  # Uses current orders


class ExceptionManagerRequest(BaseModel):
    order_id: str
    issue_type: str  # delay, breakdown, client_change, missing_doc, carrier_unreachable, margin_drop, payment_overdue
    description: str


class FinancialControllerRequest(BaseModel):
    order_id: str


class AskAIRequest(BaseModel):
    question: str
    context: Optional[dict] = None


@router.post("/analyze-incoming-email")
async def analyze_email(
    data: AnalyzeEmailRequest,
    user=Depends(require_dispatcher),
    tenant=Depends(get_current_tenant),
):
    """Parse email and create draft order."""
    # TODO: Call AI to extract order data
    # For now, mock response
    extracted = {
        "client_name": "Firma ABC Sp. z o.o.",
        "pickup_city": "Warszawa",
        "delivery_city": "Poznań",
        "pickup_date": "2026-12-20T08:00:00",
        "delivery_date": "2026-12-20T14:00:00",
        "load_type": "PALLETS",
        "weight_kg": 1200,
        "pallets_count": 12,
        "client_rate": 4800,
        "currency": "PLN",
        "confidence": 0.85,
    }

    # Log AI usage
    await db.aiusage.create(
        data={
            "tenantId": tenant.id,
            "userId": user.id,
            "feature": "email_parser",
            "model": "qwen3.5:4b",
            "provider": "ollama",
            "tokensIn": len(data.email_content) // 4,
            "tokensOut": 200,
            "costUsd": 0,
            "durationMs": 500,
            "success": True,
        }
    )

    return {
        "extracted_data": extracted,
        "confidence": 0.85,
        "suggested_action": "create_draft_order",
    }


@router.post("/hunt-loads")
async def hunt_loads(
    data: HuntLoadsRequest,
    user=Depends(require_dispatcher),
    tenant=Depends(get_current_tenant),
):
    """Find return loads for vehicles."""
    # TODO: Search freight exchanges, own client base
    # For now, mock response
    return {
        "found_loads": [
            {
                "source": "own_client",
                "client": "Firma XYZ",
                "pickup_city": "Poznań",
                "delivery_city": "Wrocław",
                "date": "2026-12-21",
                "rate": 3200,
                "distance_km": 180,
            },
            {
                "source": "freight_exchange",
                "exchange": "Trans.eu",
                "pickup_city": "Poznań",
                "delivery_city": "Łódź",
                "date": "2026-12-21",
                "rate": 2800,
                "distance_km": 160,
            },
        ],
        "empty_km_saved": 180,
    }


@router.post("/match-carrier")
async def match_carrier(
    data: MatchCarrierRequest,
    user=Depends(require_dispatcher),
    tenant=Depends(get_current_tenant),
):
    """AI Carrier Matcher - find best carrier for order."""
    order = await db.order.find_first(
        where={"id": data.order_id, "tenantId": tenant.id},
    )

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found",
        )

    carriers = await db.carrier.find_many(
        where={
            "tenantId": tenant.id,
            "isActive": True,
            "isVerified": True,
        },
        include={"vehicles": {"where": {"isActive": True}}},
    )

    # Score and rank
    matches = []
    for c in carriers:
        for v in c.vehicles:
            score = c.rating * 10
            matches.append({
                "carrier_id": c.id,
                "carrier_name": c.name,
                "carrier_rating": c.rating,
                "vehicle_id": v.id,
                "vehicle_reg": v.regNumber,
                "vehicle_type": v.type,
                "score": score,
                "estimated_rate": order.client_rate * 0.8,
            })

    matches.sort(key=lambda x: x["score"], reverse=True)

    # Log AI usage
    await db.aiusage.create(
        data={
            "tenantId": tenant.id,
            "userId": user.id,
            "feature": "carrier_matcher",
            "model": "qwen3.5:4b",
            "provider": "ollama",
            "tokensIn": 500,
            "tokensOut": 300,
            "costUsd": 0,
            "durationMs": 800,
            "success": True,
        }
    )

    return {"recommendations": matches[:data.max_results]}


@router.post("/negotiate-rate")
async def negotiate_rate(
    data: NegotiateRateRequest,
    user=Depends(require_dispatcher),
    tenant=Depends(get_current_tenant),
):
    """AI Negotiator - negotiate rate with carrier."""
    # TODO: Send message to carrier via email/WhatsApp/API
    # For now, mock
    return {
        "carrier_id": data.carrier_id,
        "initial_offer": data.target_rate + 200,
        "counter_offer": data.target_rate,
        "agreed_rate": data.target_rate,
        "status": "agreed",
        "messages": [
            {"from": "ai", "to": "carrier", "text": f"Oferujemy {data.target_rate} PLN za ten transport."},
            {"from": "carrier", "to": "ai", "text": "Zgadza się, bierzemy."},
        ],
    }


@router.post("/monitor-orders")
async def monitor_orders(
    data: MonitorOrdersRequest,
    user=Depends(require_dispatcher),
    tenant=Depends(get_current_tenant),
):
    """Monitor orders for issues."""
    now = datetime.now()

    # Find orders at risk
    at_risk = await db.order.find_many(
        where={
            "tenantId": tenant.id,
            "status": {"in": ["ASSIGNED", "LOADING", "IN_TRANSIT", "UNLOADING"]},
            "deliveryDate": {"lt": now},
        },
    )

    issues = []
    for o in at_risk:
        issues.append({
            "order_id": o.id,
            "order_number": o.orderNumber,
            "issue": "delay",
            "description": f"Delivery overdue by {(now - o.deliveryDate).days} days",
            "severity": "high",
        })

    return {"issues_found": len(issues), "issues": issues}


@router.post("/exception-manager")
async def exception_manager(
    data: ExceptionManagerRequest,
    user=Depends(require_dispatcher),
    tenant=Depends(get_current_tenant),
):
    """Handle exceptions automatically."""
    order = await db.order.find_first(
        where={"id": data.order_id, "tenantId": tenant.id},
    )

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found",
        )

    # Log AI usage
    await db.aiusage.create(
        data={
            "tenantId": tenant.id,
            "userId": user.id,
            "feature": "exception_manager",
            "model": "qwen3.5:4b",
            "provider": "ollama",
            "tokensIn": 300,
            "tokensOut": 200,
            "costUsd": 0,
            "durationMs": 600,
            "success": True,
        }
    )

    # Create event
    await db.orderevent.create(
        data={
            "tenantId": tenant.id,
            "orderId": data.order_id,
            "type": "ISSUE_DETECTED",
            "description": f"Exception: {data.issue_type} - {data.description}",
            "data": data.model_dump(),
            "userId": user.id,
            "aiGenerated": True,
        }
    )

    # Suggest actions based on issue type
    actions = {
        "delay": ["Recalculate ETA", "Notify client", "Check driver status"],
        "breakdown": ["Find replacement vehicle", "Notify client", "Reschedule"],
        "client_change": ["Recalculate route", "Check carrier availability", "Update order"],
        "missing_doc": ["Request document from driver", "Set deadline", "Escalate"],
        "carrier_unreachable": ["Try alternative contacts", "Find backup carrier", "Escalate"],
        "margin_drop": ["Analyze cause", "Negotiate with carrier", "Review pricing"],
        "payment_overdue": ["Send reminder", "Escalate to collections", "Pause future orders"],
    }

    return {
        "issue_type": data.issue_type,
        "suggested_actions": actions.get(data.issue_type, ["Manual review required"]),
        "auto_executed": False,
    }


@router.post("/financial-controller")
async def financial_controller(
    data: FinancialControllerRequest,
    user=Depends(require_dispatcher),
    tenant=Depends(get_current_tenant),
):
    """Reconcile order finances."""
    order = await db.order.find_first(
        where={"id": data.order_id, "tenantId": tenant.id},
        include={"invoices": True},
    )

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found",
        )

    # Calculate actual vs planned
    planned_margin = order.marginAmount or 0

    # Sum actual costs from invoices
    actual_carrier_cost = sum(
        inv.amountNet for inv in order.invoices if inv.type == "PURCHASE"
    )

    actual_margin = order.client_rate - actual_carrier_cost - (order.fuelCost or 0) - (order.tollCost or 0)
    variance = actual_margin - planned_margin

    return {
        "order_id": order.id,
        "planned_margin": planned_margin,
        "actual_margin": actual_margin,
        "variance": variance,
        "variance_pct": (variance / planned_margin * 100) if planned_margin else 0,
        "invoices_count": len(order.invoices),
        "discrepancies": [] if abs(variance) < 100 else ["Margin variance > 100 PLN"],
    }


@router.post("/ask")
async def ask_ai(
    data: AskAIRequest,
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """Chat with AI about business data."""
    # TODO: Query relevant data and send to LLM
    # For now, mock response
    return {
        "answer": "To jest przykładowa odpowiedź AI. W pełnej wersji system pobierze dane z bazy i wygeneruje odpowiedź opartą na rzeczywistych wynikach Twojej firmy.",
        "data_used": [],
        "confidence": 0.7,
    }


@router.get("/owner-dashboard")
async def owner_dashboard(
    user=Depends(require_owner),
    tenant=Depends(get_current_tenant),
):
    """Get data for owner dashboard - AI insights."""
    # This aggregates data from multiple endpoints
    # For now, return mock structure
    return {
        "kpis": await get_kpis_internal(tenant.id),
        "alerts": await get_alerts_internal(tenant.id),
        "ai_insights": [
            "Ten miesiąc marża na trasie Warszawa-Poznań spadła o 12% - sprawdź stawki przewoźników",
            "Masz 3 wolne auta w piątek w regionie mazowieckim - AI znalazło 2 ładunki powrotne",
            "Średni czas reakcji na ofertę skrócił się z 45 na 12 minut dzięki AI",
        ],
    }


# Internal helpers
async def get_kpis_internal(tenant_id: str):
    from datetime import datetime, timedelta
    since = datetime.now() - timedelta(days=30)

    total_orders = await db.order.count(where={"tenantId": tenant_id, "createdAt": {"gte": since}})
    completed = await db.order.count(where={"tenantId": tenant_id, "status": "COMPLETED", "completedAt": {"gte": since}})
    active = await db.order.count(where={"tenantId": tenant_id, "status": {"in": ["ASSIGNED", "LOADING", "IN_TRANSIT", "UNLOADING"]}})

    orders = await db.order.find_many(where={"tenantId": tenant_id, "status": "COMPLETED", "completedAt": {"gte": since}, "marginAmount": {"not": None}})
    revenue = sum(o.client_rate for o in orders)
    margin = sum(o.marginAmount or 0 for o in orders)

    return {
        "orders_total": total_orders,
        "orders_completed": completed,
        "orders_active": active,
        "revenue": revenue,
        "margin": margin,
        "avg_margin_pct": round(margin / revenue * 100, 1) if revenue else 0,
    }


async def get_alerts_internal(tenant_id: str):
    from datetime import datetime, timedelta
    soon = datetime.now() + timedelta(days=7)

    alerts = []

    vehicles = await db.vehicle.find_many(where={"tenantId": tenant_id, "isActive": True, "nextInspection": {"lte": soon}}, take=5)
    for v in vehicles:
        alerts.append({"type": "inspection", "message": f"{v.regNumber} - przegląd do {v.nextInspection.strftime('%Y-%m-%d')}"})

    return alerts