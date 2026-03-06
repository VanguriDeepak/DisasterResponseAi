"""
Resources Router  –  CRUD for emergency resources.
"""
from __future__ import annotations
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app import models, schemas

router = APIRouter(prefix="/api/resources", tags=["Resources"])


@router.get("/", response_model=List[schemas.ResourceOut])
def list_resources(
    resource_type: Optional[str] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    db: Session = Depends(get_db),
):
    q = db.query(models.Resource)
    if resource_type:
        q = q.filter(models.Resource.resource_type == resource_type)
    if status_filter:
        q = q.filter(models.Resource.status == status_filter)
    return q.order_by(models.Resource.name).all()


@router.post("/", response_model=schemas.ResourceOut, status_code=status.HTTP_201_CREATED)
def create_resource(payload: schemas.ResourceCreate, db: Session = Depends(get_db)):
    resource = models.Resource(**payload.model_dump())
    db.add(resource)
    db.commit()
    db.refresh(resource)
    return resource


@router.get("/{resource_id}", response_model=schemas.ResourceOut)
def get_resource(resource_id: int, db: Session = Depends(get_db)):
    resource = db.get(models.Resource, resource_id)
    if not resource:
        raise HTTPException(status_code=404, detail="Resource not found")
    return resource


@router.put("/{resource_id}", response_model=schemas.ResourceOut)
def update_resource(resource_id: int, payload: schemas.ResourceUpdate, db: Session = Depends(get_db)):
    resource = db.get(models.Resource, resource_id)
    if not resource:
        raise HTTPException(status_code=404, detail="Resource not found")
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(resource, field, value)
    db.commit()
    db.refresh(resource)
    return resource


@router.delete("/{resource_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_resource(resource_id: int, db: Session = Depends(get_db)):
    resource = db.get(models.Resource, resource_id)
    if not resource:
        raise HTTPException(status_code=404, detail="Resource not found")
    db.delete(resource)
    db.commit()


@router.get("/summary/by-type")
def resources_by_type(db: Session = Depends(get_db)):
    """Return total and available quantity grouped by resource type."""
    resources = db.query(models.Resource).all()
    summary: dict = {}
    for r in resources:
        t = r.resource_type
        if t not in summary:
            summary[t] = {"total": 0, "available": 0, "count": 0}
        summary[t]["total"]     += r.total_quantity
        summary[t]["available"] += r.avail_quantity
        summary[t]["count"]     += 1
    return summary
