"""
Disasters Router  –  GDACS feed sync, dashboard stats, geocoding.
"""
from __future__ import annotations
from datetime import datetime, date, timedelta
from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app import models, schemas
from app.services.gdacs_service import fetch_gdacs_events
from app.services.osm_service import geocode, reverse_geocode

router = APIRouter(prefix="/api", tags=["Disasters & Dashboard"])


# ─────────────────────────────────────────────────────────
# Dashboard Stats
# ─────────────────────────────────────────────────────────
@router.get("/dashboard", response_model=schemas.DashboardStats)
def dashboard_stats(db: Session = Depends(get_db)):
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)

    total_incidents     = db.query(func.count(models.Incident.id)).scalar() or 0
    active_incidents    = db.query(func.count(models.Incident.id))\
                           .filter(models.Incident.status == "active").scalar() or 0
    total_resources     = db.query(func.count(models.Resource.id)).scalar() or 0
    available_resources = db.query(func.count(models.Resource.id))\
                           .filter(models.Resource.status == "available").scalar() or 0
    open_routes         = db.query(func.count(models.EvacuationRoute.id))\
                           .filter(models.EvacuationRoute.status == "open").scalar() or 0
    alerts_today        = db.query(func.count(models.Alert.id))\
                           .filter(models.Alert.created_at >= today_start).scalar() or 0
    disaster_events     = db.query(func.count(models.DisasterEvent.id)).scalar() or 0

    return schemas.DashboardStats(
        total_incidents=total_incidents,
        active_incidents=active_incidents,
        total_resources=total_resources,
        available_resources=available_resources,
        open_routes=open_routes,
        alerts_today=alerts_today,
        disaster_events=disaster_events,
    )


# ─────────────────────────────────────────────────────────
# GDACS Disaster Events
# ─────────────────────────────────────────────────────────
@router.get("/disasters", response_model=List[schemas.DisasterEventOut])
def list_disaster_events(
    limit: int = Query(50, le=200),
    db: Session = Depends(get_db),
):
    return (
        db.query(models.DisasterEvent)
        .order_by(models.DisasterEvent.fetched_at.desc())
        .limit(limit)
        .all()
    )


@router.post("/disasters/sync", status_code=status.HTTP_200_OK)
async def sync_gdacs(db: Session = Depends(get_db)):
    """Fetch latest events from GDACS and upsert them into the database."""
    events = await fetch_gdacs_events()
    inserted = 0
    for ev in events:
        if not ev.get("external_id"):
            continue
        existing = (
            db.query(models.DisasterEvent)
            .filter(
                models.DisasterEvent.source == ev["source"],
                models.DisasterEvent.external_id == ev["external_id"],
            )
            .first()
        )
        if existing:
            continue                        # skip already-known event
        record = models.DisasterEvent(**ev)
        db.add(record)
        inserted += 1

    db.commit()
    return {"message": f"Synced {len(events)} events from GDACS, {inserted} new records inserted."}


# ─────────────────────────────────────────────────────────
# Geocoding helpers
# ─────────────────────────────────────────────────────────
@router.get("/geocode")
async def geocode_address(address: str = Query(..., min_length=3)):
    """Forward geocode: address → coordinates."""
    result = await geocode(address)
    if not result:
        return {"error": "Address not found"}
    return result


@router.get("/reverse-geocode")
async def reverse_geocode_endpoint(lat: float, lon: float):
    """Reverse geocode: coordinates → address."""
    result = await reverse_geocode(lat, lon)
    if not result:
        return {"error": "Location not found"}
    return result


# ─────────────────────────────────────────────────────────
# Map data (all markers in a single call)
# ─────────────────────────────────────────────────────────
@router.get("/map-data")
def map_data(db: Session = Depends(get_db)):
    """Return all incidents, resources, and evacuation routes for the map layer."""
    incidents = db.query(models.Incident).all()
    resources = db.query(models.Resource).all()
    routes    = db.query(models.EvacuationRoute).all()

    return {
        "incidents": [
            {
                "id": i.id, "title": i.title, "type": i.incident_type,
                "severity": i.severity, "status": i.status,
                "lat": float(i.latitude), "lng": float(i.longitude),
                "location_name": i.location_name,
            }
            for i in incidents
        ],
        "resources": [
            {
                "id": r.id, "name": r.name, "type": r.resource_type,
                "avail": r.avail_quantity, "total": r.total_quantity,
                "status": r.status,
                "lat": float(r.latitude), "lng": float(r.longitude),
                "location_name": r.location_name,
            }
            for r in resources
        ],
        "evacuation_routes": [
            {
                "id":   rt.id, "name": rt.name,
                "origin_lat": float(rt.origin_lat), "origin_lng": float(rt.origin_lng),
                "dest_lat":   float(rt.dest_lat),   "dest_lng":   float(rt.dest_lng),
                "status":    rt.status,
                "distance_km":  float(rt.distance_km or 0),
                "est_time_min": rt.est_time_min,
                "route_geojson": rt.route_geojson,
            }
            for rt in routes
        ],
    }
