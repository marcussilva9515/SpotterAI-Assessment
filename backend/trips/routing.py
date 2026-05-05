"""Routing + geocoding wrapper around OpenRouteService.

If ORS_API_KEY is not set, falls back to a deterministic mock so the API still
returns sensible results in development.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import requests
from django.conf import settings


METERS_PER_MILE = 1609.344


@dataclass
class Geocode:
    label: str
    lon: float
    lat: float


@dataclass
class Route:
    distance_mi: float
    duration_h: float
    geometry: list[list[float]]  # list of [lon, lat] pairs


class RoutingError(Exception):
    pass


def _api_key() -> str:
    return getattr(settings, "ORS_API_KEY", "") or ""


def geocode(query: str) -> Geocode:
    """Resolve a free-text address to a single best-match coordinate."""
    if not query or not query.strip():
        raise RoutingError("empty location")
    key = _api_key()
    if not key:
        return _mock_geocode(query)
    try:
        r = requests.get(
            "https://api.openrouteservice.org/geocode/search",
            params={"api_key": key, "text": query, "size": 1},
            timeout=8,
        )
        r.raise_for_status()
        data = r.json()
        features = data.get("features") or []
        if not features:
            raise RoutingError(f"no match for {query!r}")
        feat = features[0]
        coords = feat["geometry"]["coordinates"]
        label = feat["properties"].get("label") or query
        return Geocode(label=label, lon=float(coords[0]), lat=float(coords[1]))
    except requests.RequestException as e:
        raise RoutingError(f"geocoding failed: {e}") from e


def route(points: Iterable[Geocode]) -> Route:
    """Fetch a driving route through the given ordered points."""
    pts = list(points)
    if len(pts) < 2:
        raise RoutingError("need at least 2 points to route")
    key = _api_key()
    if not key:
        return _mock_route(pts)
    try:
        # driving-car works on every ORS plan tier; driving-hgv requires an upgraded account
        # and returns 404 on the free standard plan.
        r = requests.post(
            "https://api.openrouteservice.org/v2/directions/driving-car/geojson",
            headers={"Authorization": key, "Content-Type": "application/json"},
            json={"coordinates": [[p.lon, p.lat] for p in pts]},
            timeout=15,
        )
        r.raise_for_status()
        data = r.json()
        feat = data["features"][0]
        summary = feat["properties"]["summary"]
        return Route(
            distance_mi=summary["distance"] / METERS_PER_MILE,
            duration_h=summary["duration"] / 3600.0,
            geometry=feat["geometry"]["coordinates"],
        )
    except requests.RequestException as e:
        raise RoutingError(f"routing failed: {e}") from e
    except (KeyError, IndexError, ValueError) as e:
        raise RoutingError(f"unexpected routing response: {e}") from e


# ---- Mock fallback (deterministic, used when ORS_API_KEY is empty) ----

def _hash01(s: str) -> float:
    """Stable [0,1) float from string."""
    h = 0
    for ch in s:
        h = (h * 131 + ord(ch)) % 10_000_019
    return h / 10_000_019.0


def _mock_geocode(query: str) -> Geocode:
    # Pseudo-coords scattered across the continental US.
    h1, h2 = _hash01(query), _hash01(query[::-1])
    lat = 30.0 + h1 * 15.0  # 30.0 .. 45.0
    lon = -120.0 + h2 * 50.0  # -120.0 .. -70.0
    return Geocode(label=query, lon=lon, lat=lat)


def _great_circle_miles(a: Geocode, b: Geocode) -> float:
    from math import asin, cos, radians, sin, sqrt
    lat1, lat2 = radians(a.lat), radians(b.lat)
    dlat = lat2 - lat1
    dlon = radians(b.lon - a.lon)
    h = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    return 3958.8 * 2 * asin(sqrt(h))


def _mock_route(points: list[Geocode]) -> Route:
    # Sum great-circle distances * 1.2 fudge for road vs straight-line.
    total_mi = 0.0
    for i in range(len(points) - 1):
        total_mi += _great_circle_miles(points[i], points[i + 1]) * 1.2
    duration_h = total_mi / 55.0  # assume avg 55 mph
    geometry = [[p.lon, p.lat] for p in points]  # straight-line polyline
    return Route(distance_mi=total_mi, duration_h=duration_h, geometry=geometry)
