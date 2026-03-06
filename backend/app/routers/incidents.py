"""
Incidents Router  –  CRUD + allocation suggestions.
"""
from __future__ import annotations
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app import models, schemas
from app.services import allocation as alloc_svc
from app.services.osm_service import reverse_geocode

router = APIRouter(prefix="/api/incidents", tags=["Incidents"])


@router.get("/", response_model=List[schemas.IncidentOut])
def list_incidents(
    status_filter: Optional[str] = Query(None, alias="status"),
    incident_type: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    q = db.query(models.Incident)
    if status_filter:
        q = q.filter(models.Incident.status == status_filter)
    if incident_type:
        q = q.filter(models.Incident.incident_type == incident_type)
    return q.order_by(models.Incident.created_at.desc()).all()


@router.post("/", response_model=schemas.IncidentOut, status_code=status.HTTP_201_CREATED)
async def create_incident(payload: schemas.IncidentCreate, db: Session = Depends(get_db)):
    data = payload.model_dump()
    # Auto-fill location name if not provided
    if not data.get("location_name"):
        geo = await reverse_geocode(data["latitude"], data["longitude"])
        if geo:
            data["location_name"] = geo.get("display_name", "")[:255]
    incident = models.Incident(**data)
    db.add(incident)
    db.commit()
    db.refresh(incident)
    return incident


@router.get("/{incident_id}", response_model=schemas.IncidentOut)
def get_incident(incident_id: int, db: Session = Depends(get_db)):
    incident = db.get(models.Incident, incident_id)
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    return incident


@router.put("/{incident_id}", response_model=schemas.IncidentOut)
def update_incident(incident_id: int, payload: schemas.IncidentUpdate, db: Session = Depends(get_db)):
    incident = db.get(models.Incident, incident_id)
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(incident, field, value)
    db.commit()
    db.refresh(incident)
    return incident


@router.delete("/{incident_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_incident(incident_id: int, db: Session = Depends(get_db)):
    incident = db.get(models.Incident, incident_id)
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    db.delete(incident)
    db.commit()


@router.get("/{incident_id}/allocate", summary="Get resource allocation suggestions")
def suggest_resources(incident_id: int, db: Session = Depends(get_db)):
    incident = db.get(models.Incident, incident_id)
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")

    resources = db.query(models.Resource).all()
    resource_dicts = [
        {
            "id":             r.id,
            "name":           r.name,
            "resource_type":  r.resource_type,
            "total_quantity": r.total_quantity,
            "avail_quantity": r.avail_quantity,
            "status":         r.status,
            "latitude":       float(r.latitude),
            "longitude":      float(r.longitude),
            "location_name":  r.location_name,
            "contact_name":   r.contact_name,
            "contact_phone":  r.contact_phone,
        }
        for r in resources
    ]
    incident_dict = {
        "latitude":  float(incident.latitude),
        "longitude": float(incident.longitude),
        "severity":  incident.severity,
    }
    plan = alloc_svc.suggest_allocation_plan(incident_dict, resource_dicts)
    return {"incident_id": incident_id, "allocation_plan": plan}


@router.post("/{incident_id}/allocate", response_model=schemas.AllocationOut, status_code=201)
def allocate_resource(
    incident_id: int,
    payload: schemas.AllocationCreate,
    db: Session = Depends(get_db),
):
    incident = db.get(models.Incident, incident_id)
    resource = db.get(models.Resource, payload.resource_id)
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    if not resource:
        raise HTTPException(status_code=404, detail="Resource not found")
    if resource.avail_quantity < payload.quantity:
        raise HTTPException(
            status_code=400,
            detail=f"Not enough available quantity. Available: {resource.avail_quantity}",
        )

    # Deduct availability
    resource.avail_quantity -= payload.quantity
    if resource.avail_quantity == 0:
        resource.status = "exhausted"
    elif resource.status == "available":
        resource.status = "deployed"

    alloc = models.ResourceAllocation(
        incident_id=incident_id,
        resource_id=payload.resource_id,
        quantity=payload.quantity,
        notes=payload.notes,
    )
    db.add(alloc)
    db.commit()
    db.refresh(alloc)
    return alloc
