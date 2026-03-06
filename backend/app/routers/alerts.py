"""
Alerts Router  –  Create + broadcast emergency alerts.
Free notification channels: Email (Gmail SMTP) + ntfy.sh push.
"""
from __future__ import annotations
from typing import List, Optional
from datetime import datetime, date
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app import models, schemas
from app.services.notification_service import broadcast_alert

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
async def create_alert(payload: schemas.AlertCreate, db: Session = Depends(get_db)):
    emails = payload.emails or []

    # Broadcast via all configured free channels (email + ntfy.sh)
    result = await broadcast_alert(
        title=payload.title,
        message=payload.message,
        severity=payload.severity,
        recipients=emails,
    )

    alert = models.Alert(
        title=payload.title,
        message=payload.message,
        severity=payload.severity,
        area_description=payload.area_description,
        incident_id=payload.incident_id,
        sms_sent=(result["total_notified"] > 0),   # reusing field: means "notified"
        sms_recipients=result["total_notified"],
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


@router.post("/test-notification", tags=["Alerts"], summary="Test free notification channels")
async def test_notification():
    """
    Test endpoint — sends a test notification through all configured channels.
    Useful to verify Email SMTP and ntfy.sh are working.
    """
    result = await broadcast_alert(
        title="Test Alert – DisasterResponse AI",
        message="This is a test notification from your DisasterResponse AI system. All channels working!",
        severity="info",
        recipients=[],
    )
    return {
        "message": "Test notification sent",
        "channels": result,
        "ntfy_url": f"https://ntfy.sh/{__import__('app.config', fromlist=['get_settings']).get_settings().ntfy_topic}",
    }
