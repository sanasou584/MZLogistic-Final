from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, selectinload

from app.api.deps import require_courier
from app.db.session import get_db
from app.models.tournee import Tournee, TourneeColis
from app.models.user import User
from app.services.osrm_route_service import OsrmRouteError, compute_road_route
from app.services.symbolic_route_service import DEPOTS, serialize_tournee

router = APIRouter(prefix="/courier", tags=["livreur-planification"])


def _courier_routes_query(db: Session, courier_id: int):
    return (
        db.query(Tournee)
        .options(
            selectinload(Tournee.courier),
            selectinload(Tournee.vehicle),
            selectinload(Tournee.stops).selectinload(TourneeColis.colis),
        )
        .filter(
            Tournee.courier_id == courier_id,
            Tournee.status == "accepted",
        )
    )


def _courier_route_payload(route: Tournee) -> dict:
    payload = serialize_tournee(route)
    payload["planning_only"] = True
    payload["tracking_enabled"] = False
    return payload


@router.get("/planification")
def courier_planification(
    db: Session = Depends(get_db),
    courier: User = Depends(require_courier),
):
    rows = (
        _courier_routes_query(db, courier.id)
        .order_by(Tournee.execution_date.asc(), Tournee.start_hour.asc(), Tournee.id.asc())
        .all()
    )
    today = date.today()
    routes = [_courier_route_payload(route) for route in rows]
    return {
        "tracking_enabled": False,
        "courier_id": courier.id,
        "courier_name": courier.name,
        "today": today.isoformat(),
        "routes": routes,
        "upcoming_count": sum(1 for route in rows if route.execution_date >= today),
        "parcel_count": sum(route.parcel_count or 0 for route in rows),
    }


@router.get("/tournees/{route_id}")
def courier_route_details(
    route_id: int,
    db: Session = Depends(get_db),
    courier: User = Depends(require_courier),
):
    route = _courier_routes_query(db, courier.id).filter(Tournee.id == route_id).first()
    if route is None:
        raise HTTPException(status_code=404, detail="Tournee affectee introuvable")
    return _courier_route_payload(route)


@router.get("/tournees/{route_id}/road-route")
def courier_road_route(
    route_id: int,
    db: Session = Depends(get_db),
    courier: User = Depends(require_courier),
):
    route = _courier_routes_query(db, courier.id).filter(Tournee.id == route_id).first()
    if route is None:
        raise HTTPException(status_code=404, detail="Tournee affectee introuvable")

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


@router.get("/colis-affectes")
def courier_assigned_parcels(
    db: Session = Depends(get_db),
    courier: User = Depends(require_courier),
):
    routes = (
        _courier_routes_query(db, courier.id)
        .order_by(Tournee.execution_date.asc(), Tournee.start_hour.asc(), Tournee.id.asc())
        .all()
    )

    parcels: list[dict] = []
    for route in routes:
        depot = DEPOTS.get(route.depot_depart, DEPOTS["kairouan"])
        for stop in sorted(route.stops, key=lambda item: item.ordre):
            colis = stop.colis
            parcels.append(
                {
                    "tournee_id": route.id,
                    "tournee_name": route.nom,
                    "execution_date": route.execution_date.isoformat(),
                    "start_hour": route.start_hour,
                    "depot_depart": route.depot_depart,
                    "depot_label": depot["label"],
                    "region": route.region,
                    "vehicle_name": route.vehicle.name if route.vehicle else "-",
                    "vehicle_registration": route.vehicle.matricule if route.vehicle else "-",
                    "order": stop.ordre,
                    "distance_from_previous_km": stop.distance_depuis_precedent,
                    "parcel_id": colis.id,
                    "tracking_number": colis.numero_suivi,
                    "status": colis.statut,
                    "address": colis.adresse_livraison,
                    "recipient": colis.nom_destinataire,
                    "recipient_phone": colis.telephone_destinataire,
                    "recipient_email": colis.email_destinataire,
                    "weight_kg": colis.poids,
                    "price": colis.prix,
                    "latitude": colis.latitude,
                    "longitude": colis.longitude,
                    "priority": colis.priorite_colis,
                    "sensitivity": colis.sensibilite_colis,
                    "open_parcel": colis.ouvrir_colis,
                    "products": colis.produits or [],
                }
            )

    return {
        "tracking_enabled": False,
        "courier_id": courier.id,
        "courier_name": courier.name,
        "count": len(parcels),
        "parcels": parcels,
    }
