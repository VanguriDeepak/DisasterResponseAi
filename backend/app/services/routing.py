"""
Evacuation Route Optimization Service
Uses OSRM public API (free, based on OpenStreetMap) to compute
driving directions between origin and destination.
Falls back to straight-line estimate if OSRM is unavailable.
"""
from __future__ import annotations
import math
import json
import httpx
from typing import Dict, Any, Optional


OSRM_BASE = "http://router.project-osrm.org/route/v1/driving"


def _straight_line_km(lat1, lon1, lat2, lon2) -> float:
    R = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi  = math.radians(lat2 - lat1)
    dlam  = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlam / 2) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


async def get_route(
    origin_lat: float,
    origin_lng: float,
    dest_lat: float,
    dest_lng: float,
) -> Dict[str, Any]:
    """
    Fetch an optimized driving route from OSRM.
    Returns a dict with keys:
        distance_km, est_time_min, route_geojson (GeoJSON LineString string)
    """
    url = (
        f"{OSRM_BASE}"
        f"/{origin_lng},{origin_lat}"
        f";{dest_lng},{dest_lat}"
        f"?overview=full&geometries=geojson&steps=false"
    )
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            data = resp.json()

        if data.get("code") != "Ok" or not data.get("routes"):
            raise ValueError("OSRM returned no route")

        route = data["routes"][0]
        distance_km  = round(route["distance"] / 1000, 2)
        est_time_min = round(route["duration"] / 60)
        geometry     = route["geometry"]           # already a GeoJSON dict
        route_geojson = json.dumps(geometry)

        return {
            "distance_km":  distance_km,
            "est_time_min": est_time_min,
            "route_geojson": route_geojson,
            "source": "OSRM",
        }

    except Exception:
        # Fallback: straight-line distance (as-the-crow-flies)
        distance_km  = round(_straight_line_km(origin_lat, origin_lng, dest_lat, dest_lng), 2)
        avg_speed_kmh = 40
        est_time_min = round((distance_km / avg_speed_kmh) * 60)

        # Create a simple 2-point GeoJSON LineString
        geojson = {
            "type": "LineString",
            "coordinates": [
                [origin_lng, origin_lat],
                [dest_lng,   dest_lat],
            ],
        }
        return {
            "distance_km":   distance_km,
            "est_time_min":  est_time_min,
            "route_geojson": json.dumps(geojson),
            "source":        "straight-line-fallback",
        }
