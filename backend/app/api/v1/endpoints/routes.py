# Routes Endpoints
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from app.db.prisma import db
from app.api.v1.endpoints.auth import get_current_user, get_current_tenant, require_dispatcher
import structlog
import httpx

logger = structlog.get_logger()

router = APIRouter()


# Schemas
class RouteCalculateRequest(BaseModel):
    pickup_lat: float
    pickup_lng: float
    delivery_lat: float
    delivery_lng: float
    waypoints: list[dict] = []
    vehicle_type: str = "truck"


class RouteResponse(BaseModel):
    id: str
    tenant_id: str
    order_id: str
    geometry: dict
    distance_km: float
    duration_min: int
    fuel_cost: Optional[float]
    toll_cost: Optional[float]
    waypoints: list
    created_at: str

    class Config:
        from_attributes = True


@router.post("/calculate")
async def calculate_route(
    data: RouteCalculateRequest,
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """Calculate route using OSRM."""
    # Build coordinates array
    coords = [[data.pickup_lng, data.pickup_lat]]
    for wp in data.waypoints:
        if wp.get("lng") and wp.get("lat"):
            coords.append([wp["lng"], wp["lat"]])
    coords.append([data.delivery_lng, data.delivery_lat])

    coord_str = ";".join([f"{c[0]},{c[1]}" for c in coords])

    # Call OSRM
    osrm_url = f"http://router.project-osrm.org/route/v1/driving/{coord_str}"
    params = {
        "overview": "full",
        "geometries": "geojson",
        "steps": "true",
        "annotations": "duration,distance",
    }

    async with httpx.AsyncClient(timeout=30) as client:
        try:
            response = await client.get(osrm_url, params=params)
            response.raise_for_status()
            osrm_data = response.json()
        except Exception as e:
            logger.error("osrm_error", error=str(e))
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Routing service unavailable",
            )

    if not osrm_data.get("routes"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Could not calculate route",
        )

    route = osrm_data["routes"][0]
    distance_km = route["distance"] / 1000
    duration_min = int(route["duration"] / 60)

    # Estimate costs (simplified)
    fuel_cost = distance_km * 28 / 100 * 7.5  # 28 l/100km, 7.5 PLN/l
    toll_cost = distance_km * 0.15  # Mock toll rate

    return {
        "geometry": route["geometry"],
        "distance_km": distance_km,
        "duration_min": duration_min,
        "fuel_cost": fuel_cost,
        "toll_cost": toll_cost,
        "waypoints": [
            {"address": "Pickup", "lat": data.pickup_lat, "lng": data.pickup_lng, "type": "pickup"},
            *[{"address": wp.get("address", ""), "lat": wp.get("lat"), "lng": wp.get("lng"), "type": "waypoint"} for wp in data.waypoints],
            {"address": "Delivery", "lat": data.delivery_lat, "lng": data.delivery_lng, "type": "delivery"},
        ],
    }


@router.post("/estimate")
async def estimate_route(
    data: RouteCalculateRequest,
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """Quick route estimate without saving."""
    return await calculate_route(data, user, tenant)


@router.get("/{route_id}", response_model=RouteResponse)
async def get_route(
    route_id: str,
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """Get saved route."""
    route = await db.route.find_first(
        where={"id": route_id, "tenantId": tenant.id}
    )

    if not route:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Route not found",
        )

    return RouteResponse.model_validate(route)


@router.get("/{route_id}/geojson")
async def get_route_geojson(
    route_id: str,
    user=Depends(get_current_user),
    tenant=Depends(get_current_tenant),
):
    """Get route as GeoJSON for map display."""
    route = await db.route.find_first(
        where={"id": route_id, "tenantId": tenant.id}
    )

    if not route:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Route not found",
        )

    return route.geometry