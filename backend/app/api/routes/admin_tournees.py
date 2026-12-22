from __future__ import annotations

from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.db.session import get_db
from app.models.tournee import Tournee
from app.models.user import User
from app.services.osrm_route_service import OsrmRouteError, compute_road_route
from app.services.symbolic_route_service import (
    EXPERT_RULES,
    generate_symbolic_tournees,
    get_route_with_details,
    list_routes,
    serialize_tournee,
)

router = APIRouter(prefix="/admin/tournees", tags=["admin-tournees-ia-symbolique"])


class GenerateSymbolicRequest(BaseModel):
    execution_date: date = Field(default_factory=date.today)
    depot_depart: str | None = None
    start_hour: int = Field(default=8, ge=5, le=18)


class RejectRouteRequest(BaseModel):
    reason: str = Field(min_length=3, max_length=500)


@router.get("/expert-rules")
def expert_rules(_admin: User = Depends(require_admin)):
    return {
        "system": "symbolic_expert_system_plus_ortools",
        "learning": False,
        "predictions": False,
        "rules": EXPERT_RULES,
    }


@router.post("/generate")
@router.post("/generate-symbolic", include_in_schema=False)
@router.post("/generate-ai", include_in_schema=False)
def generate_symbolic(
    payload: GenerateSymbolicRequest,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    if payload.execution_date < date.today():
        raise HTTPException(status_code=400, detail="La date d'execution ne peut pas etre dans le passe")
    try:
        return generate_symbolic_tournees(
            db,
            execution_date=payload.execution_date,
            depot_depart=payload.depot_depart,
            start_hour=payload.start_hour,
        )
    except RuntimeError as exc:
        db.rollback()
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Erreur generation IA symbolique: {exc}") from exc


@router.get("")
def get_routes(
    status: str | None = Query(default=None),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    statuses = [status] if status else None
    return [serialize_tournee(route) for route in list_routes(db, statuses=statuses)]


@router.get("/proposed")
def get_proposed_routes(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    return [serialize_tournee(route) for route in list_routes(db, statuses=["proposed"])]


@router.get("/accepted")
def get_accepted_routes(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    return [serialize_tournee(route) for route in list_routes(db, statuses=["accepted"])]


@router.get("/history")
def get_route_history(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    return [serialize_tournee(route) for route in list_routes(db, statuses=["completed", "rejected"])]


@router.get("/{route_id}")
def get_route(
    route_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    route = get_route_with_details(db, route_id)
    if route is None:
        raise HTTPException(status_code=404, detail="Tournee introuvable")
    return serialize_tournee(route)


@router.get("/{route_id}/road-route")
def get_road_route(
    route_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    route = get_route_with_details(db, route_id)
    if route is None:
        raise HTTPException(status_code=404, detail="Tournee introuvable")
    if route.status != "accepted":
        raise HTTPException(status_code=400, detail="La carte routiere est disponible pour les tournees acceptees")

    payload = serialize_tournee(route)
    points = [
        {"lat": payload["depot_latitude"], "lng": payload["depot_longitude"]},
        *[
            {"lat": stop.get("latitude"), "lng": stop.get("longitude")}
            for stop in payload.get("stops", [])
        ],
        {"lat": payload["depot_latitude"], "lng": payload["depot_longitude"]},
    ]
    try:
        result = compute_road_route(points)
    except OsrmRouteError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {"route_id": route.id, "route_name": route.nom, **result}


@router.post("/{route_id}/accept")
def accept_route(
    route_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    route = get_route_with_details(db, route_id)
    if route is None:
        raise HTTPException(status_code=404, detail="Tournee introuvable")
    if route.status != "proposed":
        raise HTTPException(status_code=400, detail="Seule une tournee proposee peut etre acceptee")

    conflict = (
        db.query(Tournee.id)
        .filter(
            Tournee.id != route.id,
            Tournee.execution_date == route.execution_date,
            Tournee.status == "accepted",
            ((Tournee.courier_id == route.courier_id) | (Tournee.vehicle_id == route.vehicle_id)),
        )
        .first()
    )
    if conflict:
        raise HTTPException(
            status_code=409,
            detail="Le livreur ou le vehicule est deja affecte a une tournee acceptee pour cette date",
        )

    route.status = "accepted"
    route.accepted_at = datetime.utcnow()
    for stop in route.stops:
        stop.colis.statut = "affecte"
    db.commit()
    db.refresh(route)
    return {"message": "Tournee acceptee", "route": serialize_tournee(route)}


@router.post("/{route_id}/reject")
def reject_route(
    route_id: int,
    payload: RejectRouteRequest,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    route = get_route_with_details(db, route_id)
    if route is None:
        raise HTTPException(status_code=404, detail="Tournee introuvable")
    if route.status != "proposed":
        raise HTTPException(status_code=400, detail="Seule une tournee proposee peut etre refusee")
    route.status = "rejected"
    route.rejection_reason = payload.reason.strip()
    route.rejected_at = datetime.utcnow()
    db.commit()
    db.refresh(route)
    return {"message": "Tournee refusee", "route": serialize_tournee(route)}
