"""
SQLAlchemy ORM models for DisasterResponse AI.
"""
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Text, Enum, DECIMAL,
    DateTime, ForeignKey, SmallInteger, Boolean
)
from sqlalchemy.orm import relationship
from app.database import Base


class Incident(Base):
    __tablename__ = "incidents"

    id            = Column(Integer, primary_key=True, index=True)
    title         = Column(String(255), nullable=False)
    description   = Column(Text)
    incident_type = Column(
        Enum("flood","earthquake","fire","hurricane","landslide","tsunami","other"),
        nullable=False, default="other"
    )
    severity      = Column(SmallInteger, nullable=False)
    latitude      = Column(DECIMAL(10, 7), nullable=False)
    longitude     = Column(DECIMAL(10, 7), nullable=False)
    location_name = Column(String(255))
    status        = Column(
        Enum("active","monitoring","resolved"),
        nullable=False, default="active"
    )
    reported_by   = Column(String(100))
    created_at    = Column(DateTime, default=datetime.utcnow)
    updated_at    = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # relationships
    alerts         = relationship("Alert",            back_populates="incident")
    routes         = relationship("EvacuationRoute",  back_populates="incident")
    allocations    = relationship("ResourceAllocation", back_populates="incident")


class Resource(Base):
    __tablename__ = "resources"

    id              = Column(Integer, primary_key=True, index=True)
    name            = Column(String(255), nullable=False)
    resource_type   = Column(
        Enum("medical","food","shelter","rescue","vehicle","personnel","water","other"),
        nullable=False, default="other"
    )
    total_quantity  = Column(Integer, nullable=False, default=0)
    avail_quantity  = Column(Integer, nullable=False, default=0)
    latitude        = Column(DECIMAL(10, 7), nullable=False)
    longitude       = Column(DECIMAL(10, 7), nullable=False)
    location_name   = Column(String(255))
    contact_name    = Column(String(100))
    contact_phone   = Column(String(30))
    status          = Column(
        Enum("available","deployed","exhausted"),
        nullable=False, default="available"
    )
    created_at      = Column(DateTime, default=datetime.utcnow)
    updated_at      = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    allocations     = relationship("ResourceAllocation", back_populates="resource")


class EvacuationRoute(Base):
    __tablename__ = "evacuation_routes"

    id            = Column(Integer, primary_key=True, index=True)
    name          = Column(String(255), nullable=False)
    origin_name   = Column(String(255))
    dest_name     = Column(String(255))
    origin_lat    = Column(DECIMAL(10, 7), nullable=False)
    origin_lng    = Column(DECIMAL(10, 7), nullable=False)
    dest_lat      = Column(DECIMAL(10, 7), nullable=False)
    dest_lng      = Column(DECIMAL(10, 7), nullable=False)
    distance_km   = Column(DECIMAL(8, 2))
    est_time_min  = Column(Integer)
    status        = Column(
        Enum("open","congested","closed"),
        nullable=False, default="open"
    )
    route_geojson = Column(Text)
    incident_id   = Column(Integer, ForeignKey("incidents.id", ondelete="SET NULL"))
    created_at    = Column(DateTime, default=datetime.utcnow)
    updated_at    = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    incident      = relationship("Incident", back_populates="routes")


class Alert(Base):
    __tablename__ = "alerts"

    id               = Column(Integer, primary_key=True, index=True)
    title            = Column(String(255), nullable=False)
    message          = Column(Text, nullable=False)
    severity         = Column(
        Enum("info","warning","critical"),
        nullable=False, default="info"
    )
    area_description = Column(String(255))
    sms_sent         = Column(Boolean, nullable=False, default=False)
    sms_recipients   = Column(Integer, nullable=False, default=0)
    incident_id      = Column(Integer, ForeignKey("incidents.id", ondelete="SET NULL"))
    created_at       = Column(DateTime, default=datetime.utcnow)

    incident         = relationship("Incident", back_populates="alerts")


class DisasterEvent(Base):
    __tablename__ = "disaster_events"

    id           = Column(Integer, primary_key=True, index=True)
    title        = Column(String(255), nullable=False)
    event_type   = Column(String(100))
    severity_lvl = Column(String(50))
    latitude     = Column(DECIMAL(10, 7))
    longitude    = Column(DECIMAL(10, 7))
    country      = Column(String(100))
    source       = Column(String(100), default="GDACS")
    external_id  = Column(String(100))
    event_url    = Column(Text)
    occurred_at  = Column(DateTime)
    fetched_at   = Column(DateTime, default=datetime.utcnow)


class ResourceAllocation(Base):
    __tablename__ = "resource_allocations"

    id           = Column(Integer, primary_key=True, index=True)
    incident_id  = Column(Integer, ForeignKey("incidents.id",  ondelete="CASCADE"), nullable=False)
    resource_id  = Column(Integer, ForeignKey("resources.id",  ondelete="CASCADE"), nullable=False)
    quantity     = Column(Integer, nullable=False, default=1)
    allocated_at = Column(DateTime, default=datetime.utcnow)
    notes        = Column(Text)

    incident     = relationship("Incident",  back_populates="allocations")
    resource     = relationship("Resource",  back_populates="allocations")
