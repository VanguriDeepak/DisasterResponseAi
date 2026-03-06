"""
Evacuation Routes Router
"""
from __future__ import annotations
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app import models, schemas
from app.services.routing import get_route

router = APIRouter(prefix="/api/evacuation", tags=["Evacuation Routes"])


@router.get("/", response_model=List[schemas.EvacuationRouteOut])
def list_routes(
    status_filter: Optional[str] = Query(None, alias="status"),
    incident_id: Optional[int]   = Query(None),
    db: Session = Depends(get_db),
):
    q = db.query(models.EvacuationRoute)
    if status_filter:
        q = q.filter(models.EvacuationRoute.status == status_filter)
    if incident_id:
        q = q.filter(models.EvacuationRoute.incident_id == incident_id)
    return q.order_by(models.EvacuationRoute.created_at.desc()).all()


@router.post("/", response_model=schemas.EvacuationRouteOut, status_code=status.HTTP_201_CREATED)
async def create_route(payload: schemas.EvacuationRouteCreate, db: Session = Depends(get_db)):
    data = payload.model_dump()

    # Auto-fetch optimized route from OSRM if not provided
    if not data.get("distance_km") or not data.get("route_geojson"):
        route_info = await get_route(
            data["origin_lat"], data["origin_lng"],
            data["dest_lat"],   data["dest_lng"],
        )
        data.setdefault("distance_km",   route_info["distance_km"])
        data.setdefault("est_time_min",  route_info["est_time_min"])
        data.setdefault("route_geojson", route_info["route_geojson"])

    route = models.EvacuationRoute(**data)
    db.add(route)
    db.commit()
    db.refresh(route)
    return route


@router.get("/optimize")
async def optimize_route_get(
    origin_lat: float = Query(...),
    origin_lng: float = Query(...),
    dest_lat:   float = Query(...),
    dest_lng:   float = Query(...),
):
    """Compute an optimized route between two coordinates (does NOT save to DB)."""
    result = await get_route(origin_lat, origin_lng, dest_lat, dest_lng)
    return result


@router.get("/{route_id}", response_model=schemas.EvacuationRouteOut)
def get_route_detail(route_id: int, db: Session = Depends(get_db)):
    route = db.get(models.EvacuationRoute, route_id)
    if not route:
        raise HTTPException(status_code=404, detail="Route not found")
    return route


@router.put("/{route_id}", response_model=schemas.EvacuationRouteOut)
def update_route(route_id: int, payload: schemas.EvacuationRouteUpdate, db: Session = Depends(get_db)):
    route = db.get(models.EvacuationRoute, route_id)
    if not route:
        raise HTTPException(status_code=404, detail="Route not found")
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(route, field, value)
    db.commit()
    db.refresh(route)
    return route


@router.delete("/{route_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_route(route_id: int, db: Session = Depends(get_db)):
    route = db.get(models.EvacuationRoute, route_id)
    if not route:
        raise HTTPException(status_code=404, detail="Route not found")
    db.delete(route)
    db.commit()


@router.post("/optimize")
async def optimize_route(
    origin_lat: float, origin_lng: float,
    dest_lat:   float, dest_lng:   float,
):
    """Compute an optimized route between two coordinates (does NOT save to DB)."""
    result = await get_route(origin_lat, origin_lng, dest_lat, dest_lng)
    return result
