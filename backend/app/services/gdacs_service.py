"""
GDACS (Global Disaster Alert and Coordination System) Feed Service
Fetches and parses the public GDACS RSS/GeoRSS feed.
Free - no API key required.
"""
from __future__ import annotations
import logging
import re
from datetime import datetime
from typing import List, Dict, Any

import httpx
import feedparser                          # type: ignore

from app.config import get_settings

logger   = logging.getLogger(__name__)
settings = get_settings()


def _parse_coordinates(entry: Any) -> tuple[float | None, float | None]:
    """Extract lat/lon from GeoRSS or title/summary fields."""
    # feedparser exposes geo namespace
    lat = getattr(entry, "geo_lat", None) or getattr(entry, "latitude", None)
    lon = getattr(entry, "geo_long", None) or getattr(entry, "longitude", None)

    if lat and lon:
        try:
            return float(lat), float(lon)
        except (TypeError, ValueError):
            pass

    # Try parsing from 'where' tag or summary
    summary = getattr(entry, "summary", "") or ""
    match = re.search(
        r"lat[itude]*[=:]\s*([-\d.]+).*?lo[ng][itude]*[=:]\s*([-\d.]+)",
        summary,
        re.IGNORECASE,
    )
    if match:
        try:
            return float(match.group(1)), float(match.group(2))
        except ValueError:
            pass
    return None, None


def _parse_severity(entry: Any) -> str:
    """Return a human-readable severity string."""
    # GDACS uses gdacs:alertlevel (Green / Orange / Red)
    level = (
        getattr(entry, "gdacs_alertlevel", None)
        or getattr(entry, "alertlevel", None)
        or ""
    )
    return str(level).strip() or "Unknown"


def _parse_event_type(entry: Any) -> str:
    """Extract the GDACS event type (EQ=Earthquake, FL=Flood, TC=Tropical Cyclone …)."""
    etype = (
        getattr(entry, "gdacs_eventtype", None)
        or getattr(entry, "eventtype", None)
        or ""
    )
    mapping = {
        "EQ": "Earthquake",
        "FL": "Flood",
        "TC": "Tropical Cyclone",
        "VO": "Volcano",
        "DR": "Drought",
        "WF": "Wild Fire",
    }
    code = str(etype).strip().upper()
    return mapping.get(code, code or "Unknown")


def _parse_occurred_at(entry: Any) -> datetime | None:
    pub = getattr(entry, "published_parsed", None)
    if pub:
        try:
            return datetime(*pub[:6])
        except Exception:
            pass
    return None


async def fetch_gdacs_events() -> List[Dict[str, Any]]:
    """
    Fetch the latest GDACS feed and return a list of parsed events.
    """
    feed_url = settings.gdacs_feed_url
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(feed_url, headers={"User-Agent": "DisasterResponseAI/1.0"})
            resp.raise_for_status()
            raw_xml = resp.text
    except Exception as exc:
        logger.error("Failed to fetch GDACS feed: %s", exc)
        return []

    feed    = feedparser.parse(raw_xml)
    entries = feed.get("entries", [])
    logger.info("GDACS feed: fetched %d entries", len(entries))

    events: List[Dict[str, Any]] = []
    for entry in entries:
        lat, lon = _parse_coordinates(entry)
        event_id  = entry.get("id") or entry.get("link") or entry.get("title", "")
        if not event_id:
            continue

        # Try to extract country
        country_raw = (
            getattr(entry, "gdacs_country", None)
            or getattr(entry, "country", None)
            or ""
        )

        events.append(
            {
                "title":       entry.get("title", "Unknown event"),
                "event_type":  _parse_event_type(entry),
                "severity_lvl": _parse_severity(entry),
                "latitude":    lat,
                "longitude":   lon,
                "country":     str(country_raw).strip() or None,
                "source":      "GDACS",
                "external_id": event_id[:100],
                "event_url":   entry.get("link"),
                "occurred_at": _parse_occurred_at(entry),
            }
        )

    return events
