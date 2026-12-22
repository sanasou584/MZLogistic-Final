from __future__ import annotations

import json
import math
import threading
from hashlib import sha256
from typing import Iterable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from app.core.config import settings

_CACHE: dict[str, dict] = {}
_CACHE_LOCK = threading.Lock()


class OsrmRouteError(RuntimeError):
    pass


def _coord(value) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def normalize_route_points(points: Iterable[dict]) -> list[dict[str, float]]:
    normalized: list[dict[str, float]] = []
    for point in points:
        lat = _coord(point.get("lat"))
        lng = _coord(point.get("lng"))
        if lat is None or lng is None:
            continue
        current = {"lat": round(lat, 7), "lng": round(lng, 7)}
        if normalized and normalized[-1] == current:
            continue
        normalized.append(current)
    return normalized


def _request_osrm_route(nodes: list[dict[str, float]]) -> dict:
    if len(nodes) < 2:
        return {
            "path": nodes,
            "distance_meters": 0,
            "duration_seconds": 0.0,
        }

    coordinates = ";".join(f'{point["lng"]},{point["lat"]}' for point in nodes)
    params = urlencode(
        {
            "overview": "full",
            "geometries": "geojson",
            "steps": "true",
        }
    )
    base_url = settings.OSRM_BASE_URL.rstrip("/")
    url = f"{base_url}/route/v1/driving/{coordinates}?{params}"
    request = Request(
        url,
        method="GET",
        headers={
            "Accept": "application/json",
            "User-Agent": "MZ-Logistic-PFE/1.0",
        },
    )

    try:
        with urlopen(request, timeout=settings.OSRM_TIMEOUT_SECONDS) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        try:
            details = exc.read().decode("utf-8", errors="replace")
        except Exception:
            details = str(exc)
        raise OsrmRouteError(f"OSRM HTTP {exc.code}: {details[:500]}") from exc
    except URLError as exc:
        raise OsrmRouteError(f"Service routier OSRM inaccessible: {exc.reason}") from exc
    except TimeoutError as exc:
        raise OsrmRouteError("Service routier OSRM: délai dépassé") from exc
    except json.JSONDecodeError as exc:
        raise OsrmRouteError("Réponse OSRM invalide") from exc

    if payload.get("code") != "Ok":
        message = payload.get("message") or payload.get("code") or "erreur inconnue"
        raise OsrmRouteError(f"OSRM n'a pas pu calculer le trajet: {message}")

    routes = payload.get("routes") or []
    if not routes:
        raise OsrmRouteError("OSRM n'a renvoyé aucun itinéraire routier")

    route = routes[0]
    geometry = (route.get("geometry") or {}).get("coordinates") or []
    path: list[dict[str, float]] = []
    for pair in geometry:
        if not isinstance(pair, list) or len(pair) < 2:
            continue
        lng = _coord(pair[0])
        lat = _coord(pair[1])
        if lat is None or lng is None:
            continue
        path.append({"lat": lat, "lng": lng})

    if len(path) < 2:
        raise OsrmRouteError("OSRM a renvoyé une géométrie routière vide")

    return {
        "path": path,
        "distance_meters": int(float(route.get("distance") or 0)),
        "duration_seconds": float(route.get("duration") or 0.0),
    }


def compute_road_route(points: Iterable[dict]) -> dict:
    """
    Calcule la géométrie routière en suivant EXACTEMENT l'ordre des points reçu.

    Cette logique reprend le principe du code initial fourni par l'utilisateur:
    router.project-osrm.org/route/v1/driving avec overview=full et geometries=geojson.
    OR-Tools reste responsable de l'ordre des arrêts; OSRM ne réoptimise pas cet ordre.
    """
    normalized = normalize_route_points(points)
    if len(normalized) < 2:
        raise OsrmRouteError("Coordonnées insuffisantes pour calculer un itinéraire routier")

    max_points = max(2, min(50, int(settings.OSRM_MAX_POINTS_PER_REQUEST)))
    cache_payload = {
        "points": normalized,
        "base_url": settings.OSRM_BASE_URL,
        "max_points": max_points,
    }
    cache_key = sha256(json.dumps(cache_payload, sort_keys=True).encode("utf-8")).hexdigest()
    with _CACHE_LOCK:
        cached = _CACHE.get(cache_key)
    if cached is not None:
        return {**cached, "cache_hit": True}

    start = 0
    road_path: list[dict[str, float]] = []
    total_distance_meters = 0
    total_duration_seconds = 0.0
    api_batches = 0

    while start < len(normalized) - 1:
        end = min(start + max_points - 1, len(normalized) - 1)
        nodes = normalized[start : end + 1]
        segment = _request_osrm_route(nodes)
        api_batches += 1

        segment_path = segment["path"]
        if road_path and segment_path and road_path[-1] == segment_path[0]:
            road_path.extend(segment_path[1:])
        else:
            road_path.extend(segment_path)

        total_distance_meters += int(segment["distance_meters"])
        total_duration_seconds += float(segment["duration_seconds"])
        start = end

    result = {
        "source": "osrm",
        "routing_provider": "OSRM",
        "map_provider": "Google Maps",
        "travel_mode": "driving",
        "tracking_enabled": False,
        "preserves_ortools_stop_order": True,
        "road_path": road_path,
        "road_distance_km": round(total_distance_meters / 1000.0, 2),
        "road_duration_minutes": round(total_duration_seconds / 60.0, 1),
        "api_batches": api_batches,
        "fallback_segments": 0,
        "cache_hit": False,
    }

    with _CACHE_LOCK:
        if len(_CACHE) >= 256:
            _CACHE.clear()
        _CACHE[cache_key] = result
    return result
