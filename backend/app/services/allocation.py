"""
Resource Allocation Service
Uses scikit-learn KD-Tree / distance metrics to find the nearest
available resources for a given incident location, then returns
a prioritized allocation plan.
"""
from __future__ import annotations
import numpy as np
from typing import List, Dict, Any
from sklearn.neighbors import BallTree


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Return great-circle distance in km between two lat/lon points."""
    R = 6371.0
    rlat1, rlon1 = np.radians(lat1), np.radians(lon1)
    rlat2, rlon2 = np.radians(lat2), np.radians(lon2)
    dlat = rlat2 - rlat1
    dlon = rlon2 - rlon1
    a = np.sin(dlat / 2) ** 2 + np.cos(rlat1) * np.cos(rlat2) * np.sin(dlon / 2) ** 2
    return R * 2 * np.arcsin(np.sqrt(a))


def allocate_resources(
    incident: Dict[str, Any],
    resources: List[Dict[str, Any]],
    required_types: List[str] | None = None,
    top_k: int = 5,
) -> List[Dict[str, Any]]:
    """
    Given an incident and a list of available resources, return the top-k
    nearest resources, optionally filtered by type.

    Parameters
    ----------
    incident        : dict with keys  'latitude', 'longitude', 'severity'
    resources       : list of dicts with keys 'id','name','resource_type',
                      'avail_quantity','status','latitude','longitude'
    required_types  : optional filter list e.g. ['medical','rescue']
    top_k           : how many resources to return per type (or overall)

    Returns
    -------
    Sorted list of resource dicts with added 'distance_km' and 'priority_score'.
    """
    if not resources:
        return []

    # Filter to only available resources (with stock left)
    available = [
        r for r in resources
        if r.get("status") in ("available", "deployed")
        and r.get("avail_quantity", 0) > 0
    ]

    if required_types:
        available = [r for r in available if r.get("resource_type") in required_types]

    if not available:
        return []

    # Build coordinate array (radians for BallTree haversine metric)
    coords = np.radians([[r["latitude"], r["longitude"]] for r in available])
    query  = np.radians([[incident["latitude"], incident["longitude"]]])

    tree = BallTree(coords, metric="haversine")
    k    = min(top_k, len(available))
    distances, indices = tree.query(query, k=k)

    # distances are in radians → convert to km
    results = []
    for dist_rad, idx in zip(distances[0], indices[0]):
        res = dict(available[idx])
        dist_km = float(dist_rad) * 6371.0
        res["distance_km"] = round(dist_km, 2)

        # Priority score: closer + higher severity weight + more stock
        severity   = incident.get("severity", 5)
        stock_norm = min(res["avail_quantity"] / max(res["total_quantity"], 1), 1.0)
        # Lower distance → lower penalty; higher stock → better score
        res["priority_score"] = round(
            (severity / 10.0) * 0.4
            + stock_norm * 0.3
            + max(0, 1 - dist_km / 100.0) * 0.3,
            4,
        )
        results.append(res)

    # Sort by priority score descending
    results.sort(key=lambda x: x["priority_score"], reverse=True)
    return results


def suggest_allocation_plan(
    incident: Dict[str, Any],
    resources: List[Dict[str, Any]],
) -> Dict[str, List[Dict[str, Any]]]:
    """
    Returns a full allocation plan broken down by resource type.
    """
    resource_types = ["medical", "food", "shelter", "rescue", "water", "vehicle", "personnel"]
    plan: Dict[str, List[Dict[str, Any]]] = {}
    for rtype in resource_types:
        suggestions = allocate_resources(incident, resources, required_types=[rtype], top_k=3)
        if suggestions:
            plan[rtype] = suggestions
    return plan
