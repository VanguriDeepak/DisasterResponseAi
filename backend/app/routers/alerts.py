"""
Alerts Router  –  Create + broadcast emergency alerts.
"""
from __future__ import annotations
from typing import List, Optional
from datetime import datetime, date
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app import models, schemas
from app.services.sms_service import send_sms_alerts

router = APIRouter(prefix="/api/alerts", tags=["Alerts"])


@router.get("/", response_model=List[schemas.AlertOut])
def list_alerts(
    severity: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    q = db.query(models.Alert)
    if severity:
        q = q.filter(models.Alert.severity == severity)
    return q.order_by(models.Alert.created_at.desc()).limit(100).all()


@router.post("/", response_model=schemas.AlertOut, status_code=status.HTTP_201_CREATED)
def create_alert(payload: schemas.AlertCreate, db: Session = Depends(get_db)):
    phone_numbers = payload.phone_numbers or []
    sms_count, _ = send_sms_alerts(
        message=f"[DISASTER ALERT – {payload.severity.upper()}] {payload.title}\n{payload.message}",
        phone_numbers=phone_numbers,
    )

    alert = models.Alert(
        title=payload.title,
        message=payload.message,
        severity=payload.severity,
        area_description=payload.area_description,
        incident_id=payload.incident_id,
        sms_sent=(sms_count > 0),
        sms_recipients=sms_count,
    )
    db.add(alert)
    db.commit()
    db.refresh(alert)
    return alert


@router.get("/{alert_id}", response_model=schemas.AlertOut)
def get_alert(alert_id: int, db: Session = Depends(get_db)):
    alert = db.get(models.Alert, alert_id)
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    return alert


@router.delete("/{alert_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_alert(alert_id: int, db: Session = Depends(get_db)):
    alert = db.get(models.Alert, alert_id)
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    db.delete(alert)
    db.commit()
