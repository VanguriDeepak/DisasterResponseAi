"""
OpenStreetMap / Nominatim Geocoding Service
Free — no API key required (rate-limit: 1 req/sec, no bulk).
"""
from __future__ import annotations
import logging
from typing import Dict, Any, Optional

import httpx

from app.config import get_settings

logger   = logging.getLogger(__name__)
settings = get_settings()

_HEADERS = {
    "User-Agent": settings.nominatim_user_agent,
    "Accept-Language": "en",
}


async def geocode(address: str) -> Optional[Dict[str, Any]]:
    """
    Forward geocode: address string → {lat, lon, display_name, ...}
    Returns None if not found.
    """
    params = {
        "q":      address,
        "format": "json",
        "limit":  1,
        "addressdetails": 1,
    }
    url = f"{settings.nominatim_base_url}/search"
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(url, params=params, headers=_HEADERS)
            resp.raise_for_status()
            results = resp.json()

        if not results:
            return None

        place = results[0]
        return {
            "latitude":     float(place["lat"]),
            "longitude":    float(place["lon"]),
            "display_name": place.get("display_name", ""),
            "type":         place.get("type", ""),
            "osm_id":       place.get("osm_id"),
        }
    except Exception as exc:
        logger.error("Geocode failed for '%s': %s", address, exc)
        return None


async def reverse_geocode(lat: float, lon: float) -> Optional[Dict[str, Any]]:
    """
    Reverse geocode: lat/lon → human-readable address dict.
    Returns None if nothing found.
    """
    params = {
        "lat":    lat,
        "lon":    lon,
        "format": "json",
        "addressdetails": 1,
    }
    url = f"{settings.nominatim_base_url}/reverse"
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(url, params=params, headers=_HEADERS)
            resp.raise_for_status()
            place = resp.json()

        if "error" in place:
            return None

        addr = place.get("address", {})
        return {
            "display_name": place.get("display_name", ""),
            "city":    addr.get("city") or addr.get("town") or addr.get("village", ""),
            "state":   addr.get("state", ""),
            "country": addr.get("country", ""),
            "postcode": addr.get("postcode", ""),
        }
    except Exception as exc:
        logger.error("Reverse geocode failed for (%s,%s): %s", lat, lon, exc)
        return None
