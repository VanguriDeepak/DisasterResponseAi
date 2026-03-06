"""
Pydantic schemas (request/response models) for DisasterResponse AI.
"""
from __future__ import annotations
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, ConfigDict


# ─────────────────────────────────────────────────────────
# INCIDENT
# ─────────────────────────────────────────────────────────
class IncidentBase(BaseModel):
    title:         str        = Field(..., max_length=255)
    description:   Optional[str] = None
    incident_type: str        = Field("other")
    severity:      int        = Field(..., ge=1, le=10)
    latitude:      float      = Field(..., ge=-90,  le=90)
    longitude:     float      = Field(..., ge=-180, le=180)
    location_name: Optional[str] = None
    status:        str        = Field("active")
    reported_by:   Optional[str] = None


class IncidentCreate(IncidentBase):
    pass


class IncidentUpdate(BaseModel):
    title:         Optional[str] = None
    description:   Optional[str] = None
    incident_type: Optional[str] = None
    severity:      Optional[int] = Field(None, ge=1, le=10)
    latitude:      Optional[float] = None
    longitude:     Optional[float] = None
    location_name: Optional[str] = None
    status:        Optional[str] = None
    reported_by:   Optional[str] = None


class IncidentOut(IncidentBase):
    model_config = ConfigDict(from_attributes=True)
    id:         int
    created_at: datetime
    updated_at: datetime


# ─────────────────────────────────────────────────────────
# RESOURCE
# ─────────────────────────────────────────────────────────
class ResourceBase(BaseModel):
    name:           str   = Field(..., max_length=255)
    resource_type:  str   = Field("other")
    total_quantity: int   = Field(0, ge=0)
    avail_quantity: int   = Field(0, ge=0)
    latitude:       float = Field(..., ge=-90,  le=90)
    longitude:      float = Field(..., ge=-180, le=180)
    location_name:  Optional[str] = None
    contact_name:   Optional[str] = None
    contact_phone:  Optional[str] = None
    status:         str   = Field("available")


class ResourceCreate(ResourceBase):
    pass


class ResourceUpdate(BaseModel):
    name:           Optional[str]   = None
    resource_type:  Optional[str]   = None
    total_quantity: Optional[int]   = None
    avail_quantity: Optional[int]   = None
    latitude:       Optional[float] = None
    longitude:      Optional[float] = None
    location_name:  Optional[str]   = None
    contact_name:   Optional[str]   = None
    contact_phone:  Optional[str]   = None
    status:         Optional[str]   = None


class ResourceOut(ResourceBase):
    model_config = ConfigDict(from_attributes=True)
    id:         int
    created_at: datetime
    updated_at: datetime


# ─────────────────────────────────────────────────────────
# EVACUATION ROUTE
# ─────────────────────────────────────────────────────────
class EvacuationRouteBase(BaseModel):
    name:          str   = Field(..., max_length=255)
    origin_name:   Optional[str] = None
    dest_name:     Optional[str] = None
    origin_lat:    float = Field(..., ge=-90,  le=90)
    origin_lng:    float = Field(..., ge=-180, le=180)
    dest_lat:      float = Field(..., ge=-90,  le=90)
    dest_lng:      float = Field(..., ge=-180, le=180)
    distance_km:   Optional[float] = None
    est_time_min:  Optional[int]   = None
    status:        str   = Field("open")
    route_geojson: Optional[str]   = None
    incident_id:   Optional[int]   = None


class EvacuationRouteCreate(EvacuationRouteBase):
    pass


class EvacuationRouteUpdate(BaseModel):
    name:          Optional[str]   = None
    origin_name:   Optional[str]   = None
    dest_name:     Optional[str]   = None
    origin_lat:    Optional[float] = None
    origin_lng:    Optional[float] = None
    dest_lat:      Optional[float] = None
    dest_lng:      Optional[float] = None
    distance_km:   Optional[float] = None
    est_time_min:  Optional[int]   = None
    status:        Optional[str]   = None
    route_geojson: Optional[str]   = None
    incident_id:   Optional[int]   = None


class EvacuationRouteOut(EvacuationRouteBase):
    model_config = ConfigDict(from_attributes=True)
    id:         int
    created_at: datetime
    updated_at: datetime


# ─────────────────────────────────────────────────────────
# ALERT
# ─────────────────────────────────────────────────────────
class AlertBase(BaseModel):
    title:            str  = Field(..., max_length=255)
    message:          str
    severity:         str  = Field("info")
    area_description: Optional[str] = None
    incident_id:      Optional[int] = None


class AlertCreate(AlertBase):
    emails: Optional[List[str]] = Field(default_factory=list,
        description="Email addresses to send alert to (e.g. ['admin@example.com'])")


class AlertOut(AlertBase):
    model_config = ConfigDict(from_attributes=True)
    id:              int
    sms_sent:        bool     # kept for DB compat – now means "notification sent"
    sms_recipients:  int      # kept for DB compat – now means "recipients notified"
    created_at:      datetime


# ─────────────────────────────────────────────────────────
# DISASTER EVENT
# ─────────────────────────────────────────────────────────
class DisasterEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id:          int
    title:       str
    event_type:  Optional[str]
    severity_lvl: Optional[str]
    latitude:    Optional[float]
    longitude:   Optional[float]
    country:     Optional[str]
    source:      Optional[str]
    event_url:   Optional[str]
    occurred_at: Optional[datetime]
    fetched_at:  datetime


# ─────────────────────────────────────────────────────────
# RESOURCE ALLOCATION
# ─────────────────────────────────────────────────────────
class AllocationCreate(BaseModel):
    incident_id: int
    resource_id: int
    quantity:    int = Field(1, ge=1)
    notes:       Optional[str] = None


class AllocationOut(AllocationCreate):
    model_config = ConfigDict(from_attributes=True)
    id:           int
    allocated_at: datetime


# ─────────────────────────────────────────────────────────
# DASHBOARD STATS
# ─────────────────────────────────────────────────────────
class DashboardStats(BaseModel):
    total_incidents:     int
    active_incidents:    int
    total_resources:     int
    available_resources: int
    open_routes:         int
    alerts_today:        int
    disaster_events:     int
