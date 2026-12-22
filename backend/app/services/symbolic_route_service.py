from __future__ import annotations

import math
import re
from collections import defaultdict
from datetime import date
from typing import Iterable

from sqlalchemy.orm import Session, selectinload

from app.models.colis import Colis
from app.models.tournee import Tournee, TourneeColis
from app.models.user import User
from app.models.vehicle import Vehicle, VehicleStatus
from app.services.courier_leave_service import WEEKDAY_VALUES, has_active_approved_leave
from app.services.geocoding import geocode_delivery_address

try:
    from ortools.constraint_solver import pywrapcp, routing_enums_pb2
    from ortools.sat.python import cp_model
except ImportError as exc:  # pragma: no cover
    raise RuntimeError(
        "OR-Tools n'est pas installe. Lancez: python -m pip install -r requirements.txt"
    ) from exc


# ---------------------------------------------------------------------------
# BASE DE CONNAISSANCES DU SYSTEME EXPERT
# ---------------------------------------------------------------------------
DEPOTS = {
    "kairouan": {
        "label": "Depot Kairouan AFH 4",
        "adresse": "AFH 4, Kairouan, Tunisie",
        "latitude": 35.68779123889766,
        "longitude": 10.083732874866017,
    },
    "sousse": {
        "label": "Depot Sousse Msaken",
        "adresse": "Msaken, Sousse, Tunisie",
        "latitude": 35.77005959180682,
        "longitude": 10.594931528518906,
    },
}

GOVERNORATE_COORDS = {
    "Tunis": (36.8065, 10.1815),
    "Ariana": (36.8665, 10.1647),
    "Ben Arous": (36.7531, 10.2189),
    "Manouba": (36.8080, 10.0972),
    "Bizerte": (37.2746, 9.8739),
    "Nabeul": (36.4513, 10.7350),
    "Sousse": (35.8256, 10.6370),
    "Monastir": (35.7643, 10.8113),
    "Kairouan": (35.6781, 10.0963),
    "Le Kef": (36.1742, 8.7049),
    "Kef": (36.1742, 8.7049),
    "Sfax": (34.7406, 10.7603),
    "Mahdia": (35.5047, 11.0622),
    "Beja": (36.7333, 9.1833),
    "Jendouba": (36.5011, 8.7802),
    "Zaghouan": (36.4029, 10.1429),
    "Siliana": (36.0833, 9.3667),
    "Kasserine": (35.1676, 8.8365),
    "Sidi Bouzid": (35.0382, 9.4849),
    "Gabes": (33.8815, 10.0982),
    "Medenine": (33.3549, 10.5055),
    "Tataouine": (32.9297, 10.4518),
    "Gafsa": (34.4250, 8.7842),
    "Tozeur": (33.9197, 8.1335),
    "Kebili": (33.7044, 8.9690),
}

# Regles explicites, modifiables sans reentrainement.
HEAVY_PARCEL_THRESHOLD_KG = 500.0
MAX_PARCELS_PER_GROUP = 60
MAX_COURIER_CANDIDATES_PER_GROUP = 8
MAX_VEHICLE_CANDIDATES_PER_GROUP = 8
UNASSIGNED_GROUP_PENALTY = 1_000_000

EXPERT_RULES = [
    "R1: seuls les colis acceptes et en attente sont planifiables",
    "R2: les colis sont regroupes par depot de depart et gouvernorat de destination",
    "R3: un groupe normal contient au maximum 60 colis et doit rester transportable",
    "R4: un colis de 500 kg ou plus peut former une tournee dediee",
    "R5: un livreur doit etre actif, approuve, sous contrat, hors conge et hors repos",
    "R6: le depot affecte au livreur doit correspondre au depot de la tournee lorsqu'il est renseigne",
    "R7: un vehicule doit etre actif et respecter les capacites de poids et de volume",
    "R8: la meme region est prioritaire, sinon la region la plus proche est favorisee",
    "R9: le vehicule compatible avec le moins de capacite inutilisee est favorise",
    "R10: un livreur et un vehicule ne sont utilises qu'une fois dans une meme generation",
    "R11: OR-Tools minimise le cout symbolique global et optimise l'ordre des arrets",
]


def clean_region(value: str | None) -> str:
    if not value:
        return "Sans Region"
    text = str(value).strip().lower()
    for token in ("gouvernorat de", "gouvernorat", "governorate", "ولاية"):
        text = text.replace(token, "")
    text = re.sub(r"\s+", " ", text).strip()
    replacements = {
        "beja": "Beja",
        "béja": "Beja",
        "gabes": "Gabes",
        "gabès": "Gabes",
        "medenine": "Medenine",
        "médenine": "Medenine",
        "kebili": "Kebili",
        "kébili": "Kebili",
    }
    return replacements.get(text, text.title())


def normalize_depot(value: str | None) -> str:
    key = str(value or "kairouan").strip().lower()
    return key if key in DEPOTS else "kairouan"


def haversine_distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius = 6371.0
    lat1r, lon1r, lat2r, lon2r = [math.radians(float(v)) for v in (lat1, lon1, lat2, lon2)]
    dlat = lat2r - lat1r
    dlon = lon2r - lon1r
    a = math.sin(dlat / 2) ** 2 + math.cos(lat1r) * math.cos(lat2r) * math.sin(dlon / 2) ** 2
    return radius * 2 * math.atan2(math.sqrt(a), math.sqrt(max(1e-12, 1 - a)))


def region_distance_km(region_a: str | None, region_b: str | None) -> float:
    coords_a = GOVERNORATE_COORDS.get(clean_region(region_a))
    coords_b = GOVERNORATE_COORDS.get(clean_region(region_b))
    if not coords_a or not coords_b:
        return 300.0
    return haversine_distance_km(coords_a[0], coords_a[1], coords_b[0], coords_b[1])


def parcel_volume_cm3(parcel: Colis) -> float:
    dimensions = (parcel.longueur, parcel.largeur, parcel.hauteur)
    if any(value is None or float(value) <= 0 for value in dimensions):
        return 0.0
    return float(parcel.longueur) * float(parcel.largeur) * float(parcel.hauteur)


def vehicle_volume_cm3(vehicle: Vehicle) -> float:
    if vehicle.max_volume is not None and float(vehicle.max_volume) > 0:
        return float(vehicle.max_volume)
    dimensions = (vehicle.longueur, vehicle.largeur, vehicle.hauteur)
    if any(value is None or float(value) <= 0 for value in dimensions):
        return float("inf")
    return float(vehicle.longueur) * float(vehicle.largeur) * float(vehicle.hauteur)


def _ensure_coordinates(db: Session, parcel: Colis) -> tuple[float, float] | None:
    if parcel.latitude is not None and parcel.longitude is not None:
        return float(parcel.latitude), float(parcel.longitude)

    location = geocode_delivery_address(
        db,
        {
            "gouvernorat": parcel.gouvernorat,
            "delegation": parcel.delegation,
            "localite": parcel.localite,
            "rue": parcel.rue or parcel.adresse_livraison,
        },
    )
    if location is not None:
        parcel.latitude = location.latitude
        parcel.longitude = location.longitude
        db.add(parcel)
        return float(location.latitude), float(location.longitude)

    # Dernier recours: centre du gouvernorat. On ne l'enregistre pas dans le colis,
    # car il s'agit d'une approximation de planification.
    fallback = GOVERNORATE_COORDS.get(clean_region(parcel.gouvernorat or parcel.zone))
    if fallback:
        return fallback
    return None


def _resources_already_used(db: Session, execution_date: date) -> tuple[set[int], set[int]]:
    rows = (
        db.query(Tournee.courier_id, Tournee.vehicle_id)
        .filter(Tournee.execution_date == execution_date, Tournee.status == "accepted")
        .all()
    )
    return {row[0] for row in rows}, {row[1] for row in rows}


def prepare_available_parcels(
    db: Session,
    depot_filter: str | None = None,
) -> tuple[list[dict], list[dict]]:
    occupied_ids = {
        row[0]
        for row in (
            db.query(TourneeColis.colis_id)
            .join(Tournee, Tournee.id == TourneeColis.tournee_id)
            .filter(Tournee.status.in_(["proposed", "accepted"]))
            .all()
        )
    }
    rows = (
        db.query(Colis)
        .filter(Colis.admin_note == "accepte", Colis.statut == "en_attente")
        .order_by(Colis.id)
        .all()
    )

    prepared: list[dict] = []
    rejected: list[dict] = []
    for parcel in rows:
        if parcel.id in occupied_ids:
            continue
        depot_key = normalize_depot(parcel.depot_depart)
        if depot_filter and depot_key != depot_filter:
            continue
        coordinates = _ensure_coordinates(db, parcel)
        if coordinates is None:
            rejected.append(
                {
                    "parcel_ids": [parcel.id],
                    "reason": f"Colis {parcel.numero_suivi}: coordonnees GPS introuvables",
                }
            )
            continue
        latitude, longitude = coordinates
        prepared.append(
            {
                "id": parcel.id,
                "numero_suivi": parcel.numero_suivi,
                "adresse": parcel.adresse_livraison,
                "poids": float(parcel.poids or 0.0),
                "volume_cm3": parcel_volume_cm3(parcel),
                "latitude": float(latitude),
                "longitude": float(longitude),
                "region": clean_region(parcel.gouvernorat or parcel.zone),
                "depot": depot_key,
                "priorite": str(parcel.priorite_colis or "normal").lower(),
                "sensibilite": str(parcel.sensibilite_colis or "standard").lower(),
            }
        )
    db.flush()
    return prepared, rejected


def prepare_eligible_couriers(db: Session, execution_date: date) -> list[User]:
    used_couriers, _ = _resources_already_used(db, execution_date)
    rows = (
        db.query(User)
        .filter(User.role == "courier", User.is_active.is_(True), User.is_approved.is_(True))
        .order_by(User.id)
        .all()
    )
    weekday = WEEKDAY_VALUES[execution_date.weekday()]
    eligible: list[User] = []
    for courier in rows:
        if courier.id in used_couriers:
            continue
        # Le contrat est considere termine a sa date de fin.
        if courier.contract_end_date and courier.contract_end_date <= execution_date:
            continue
        if str(courier.courier_status or "active").lower() != "active":
            continue
        if str(courier.day_off or "").lower() == weekday:
            continue
        if has_active_approved_leave(db, courier.id, on_date=execution_date):
            continue
        eligible.append(courier)
    return eligible


def prepare_active_vehicles(db: Session, execution_date: date) -> list[Vehicle]:
    _, used_vehicles = _resources_already_used(db, execution_date)
    query = db.query(Vehicle).filter(Vehicle.status == VehicleStatus.actif)
    if used_vehicles:
        query = query.filter(~Vehicle.id.in_(used_vehicles))
    return query.order_by(Vehicle.max_length, Vehicle.id).all()


def build_logistic_groups(parcels: list[dict], vehicles: list[Vehicle]) -> tuple[list[dict], list[dict]]:
    if not vehicles:
        return [], [{"parcel_ids": [p["id"]], "reason": "Aucun vehicule actif disponible"} for p in parcels]

    max_weight = max(float(vehicle.max_length or 0) for vehicle in vehicles)
    volume_capacities = [vehicle_volume_cm3(vehicle) for vehicle in vehicles]
    if any(not math.isfinite(value) for value in volume_capacities):
        max_volume = float("inf")
    else:
        max_volume = max(volume_capacities) if volume_capacities else float("inf")

    by_area: dict[tuple[str, str], list[dict]] = defaultdict(list)
    unassigned: list[dict] = []

    for parcel in parcels:
        if parcel["poids"] > max_weight:
            unassigned.append(
                {
                    "parcel_ids": [parcel["id"]],
                    "reason": f"Colis {parcel['numero_suivi']} ({parcel['poids']:.1f} kg): aucun vehicule actif assez capacitaire",
                }
            )
            continue
        if parcel["volume_cm3"] > max_volume:
            unassigned.append(
                {
                    "parcel_ids": [parcel["id"]],
                    "reason": f"Colis {parcel['numero_suivi']}: volume superieur a tous les vehicules actifs",
                }
            )
            continue
        by_area[(parcel["depot"], parcel["region"])].append(parcel)

    groups: list[dict] = []
    group_number = 1

    for (depot, region), area_parcels in sorted(by_area.items()):
        heavy = [p for p in area_parcels if p["poids"] >= HEAVY_PARCEL_THRESHOLD_KG]
        normal = [p for p in area_parcels if p["poids"] < HEAVY_PARCEL_THRESHOLD_KG]

        # Regle R4: chaque colis lourd peut etre traite dans une tournee dediee.
        for parcel in sorted(heavy, key=lambda item: -item["poids"]):
            groups.append(
                {
                    "group_id": f"G{group_number}",
                    "depot": depot,
                    "region": region,
                    "parcels": [parcel],
                    "dedicated_heavy_route": True,
                }
            )
            group_number += 1

        normal.sort(
            key=lambda parcel: (
                0 if parcel["priorite"] == "urgent" else 1,
                0 if "fragile" in parcel["sensibilite"] else 1,
                -parcel["poids"],
                parcel["id"],
            )
        )

        batch: list[dict] = []
        batch_weight = 0.0
        batch_volume = 0.0

        def flush_batch() -> None:
            nonlocal group_number, batch, batch_weight, batch_volume
            if not batch:
                return
            groups.append(
                {
                    "group_id": f"G{group_number}",
                    "depot": depot,
                    "region": region,
                    "parcels": batch,
                    "dedicated_heavy_route": False,
                }
            )
            group_number += 1
            batch = []
            batch_weight = 0.0
            batch_volume = 0.0

        for parcel in normal:
            exceeds = bool(batch) and (
                len(batch) >= MAX_PARCELS_PER_GROUP
                or batch_weight + parcel["poids"] > max_weight
                or batch_volume + parcel["volume_cm3"] > max_volume
            )
            if exceeds:
                flush_batch()
            batch.append(parcel)
            batch_weight += parcel["poids"]
            batch_volume += parcel["volume_cm3"]
        flush_batch()

    return groups, unassigned


def _distance_matrix(points: list[dict]) -> list[list[int]]:
    matrix: list[list[int]] = []
    for source in points:
        row: list[int] = []
        for target in points:
            if source is target:
                row.append(0)
            else:
                km = haversine_distance_km(
                    source["latitude"], source["longitude"], target["latitude"], target["longitude"]
                )
                row.append(max(1, int(round(km * 1000))))
        matrix.append(row)
    return matrix


def optimize_stop_order(parcels: list[dict], depot_key: str) -> dict:
    depot = DEPOTS[depot_key]
    if len(parcels) == 1:
        parcel = parcels[0]
        distance = haversine_distance_km(
            depot["latitude"], depot["longitude"], parcel["latitude"], parcel["longitude"]
        )
        return {
            "ordered_parcels": parcels,
            "distance_km": round(distance * 2, 3),
            "leg_distances_km": [round(distance, 3)],
            "route_text": f"{depot['label']} -> {parcel['adresse']} -> {depot['label']}",
        }

    depot_point = {
        "latitude": depot["latitude"],
        "longitude": depot["longitude"],
        "adresse": depot["label"],
    }
    points = [depot_point] + parcels
    matrix = _distance_matrix(points)
    manager = pywrapcp.RoutingIndexManager(len(points), 1, 0)
    routing = pywrapcp.RoutingModel(manager)

    def distance_callback(from_index: int, to_index: int) -> int:
        return matrix[manager.IndexToNode(from_index)][manager.IndexToNode(to_index)]

    callback = routing.RegisterTransitCallback(distance_callback)
    routing.SetArcCostEvaluatorOfAllVehicles(callback)

    parameters = pywrapcp.DefaultRoutingSearchParameters()
    parameters.first_solution_strategy = routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
    parameters.local_search_metaheuristic = routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
    parameters.time_limit.seconds = 2

    solution = routing.SolveWithParameters(parameters)
    if solution is None:
        raise RuntimeError("OR-Tools n'a pas trouve d'ordre de livraison")

    ordered: list[dict] = []
    leg_distances: list[float] = []
    total_meters = 0
    index = routing.Start(0)
    while not routing.IsEnd(index):
        previous = index
        index = solution.Value(routing.NextVar(index))
        from_node = manager.IndexToNode(previous)
        to_node = manager.IndexToNode(index)
        meters = matrix[from_node][to_node]
        total_meters += meters
        if to_node != 0:
            ordered.append(parcels[to_node - 1])
            leg_distances.append(round(meters / 1000.0, 3))

    return {
        "ordered_parcels": ordered,
        "distance_km": round(total_meters / 1000.0, 3),
        "leg_distances_km": leg_distances,
        "route_text": " -> ".join([depot["label"], *[p["adresse"] for p in ordered], depot["label"]]),
    }


def _courier_experience(db: Session, courier_id: int, region: str) -> int:
    return (
        db.query(Tournee.id)
        .filter(
            Tournee.courier_id == courier_id,
            Tournee.region == region,
            Tournee.status.in_(["accepted", "completed"]),
        )
        .count()
    )


def _courier_rule_cost(db: Session, courier: User, group: dict) -> tuple[int, list[str]]:
    assigned_depot = str(courier.assigned_depot or "").strip().lower()
    assigned_region = clean_region(courier.assigned_region)
    reasons: list[str] = []

    # Regle dure R6: si le depot est renseigne, il doit correspondre.
    if assigned_depot and assigned_depot != group["depot"]:
        return 10**9, ["depot_livreur_incompatible"]

    cost = 0
    if assigned_depot == group["depot"]:
        reasons.append("meme_depot")
    else:
        cost += 1500
        reasons.append("depot_non_renseigne")

    if assigned_region == group["region"]:
        reasons.append("meme_region")
    else:
        distance = region_distance_km(assigned_region, group["region"])
        cost += 2500 + int(distance * 12)
        reasons.append(f"region_proche_{distance:.0f}km")

    experience = _courier_experience(db, courier.id, group["region"])
    cost -= min(experience, 20) * 40
    if experience:
        reasons.append(f"experience_region_{experience}")

    return max(0, cost), reasons


def _vehicle_rule_cost(vehicle: Vehicle, total_weight: float, total_volume_cm3: float) -> tuple[int, list[str]]:
    capacity = float(vehicle.max_length or 0)
    if capacity <= 0 or total_weight > capacity:
        return 10**9, ["capacite_poids_insuffisante"]

    volume_capacity = vehicle_volume_cm3(vehicle)
    if math.isfinite(volume_capacity) and total_volume_cm3 > volume_capacity:
        return 10**9, ["capacite_volume_insuffisante"]

    utilization = min(1.0, total_weight / capacity) if capacity else 0.0
    unused_ratio = 1.0 - utilization
    cost = int(unused_ratio * 3000)
    reasons = [f"charge_{utilization * 100:.0f}pct"]

    if math.isfinite(volume_capacity) and volume_capacity > 0 and total_volume_cm3 > 0:
        volume_utilization = min(1.0, total_volume_cm3 / volume_capacity)
        cost += int((1.0 - volume_utilization) * 500)
        reasons.append(f"volume_{volume_utilization * 100:.0f}pct")

    return cost, reasons


def create_symbolic_candidates(
    db: Session,
    groups: list[dict],
    couriers: list[User],
    vehicles: list[Vehicle],
) -> tuple[list[dict], list[dict]]:
    candidates: list[dict] = []
    unassigned: list[dict] = []
    candidate_id = 1

    for group in groups:
        parcels = group["parcels"]
        route = optimize_stop_order(parcels, group["depot"])
        total_weight = sum(p["poids"] for p in parcels)
        total_volume_cm3 = sum(p["volume_cm3"] for p in parcels)

        courier_ranked: list[tuple[int, User, list[str]]] = []
        for courier in couriers:
            cost, reasons = _courier_rule_cost(db, courier, group)
            if cost < 10**9:
                courier_ranked.append((cost, courier, reasons))
        courier_ranked.sort(key=lambda item: (item[0], item[1].id))
        courier_ranked = courier_ranked[:MAX_COURIER_CANDIDATES_PER_GROUP]

        vehicle_ranked: list[tuple[int, Vehicle, list[str]]] = []
        for vehicle in vehicles:
            cost, reasons = _vehicle_rule_cost(vehicle, total_weight, total_volume_cm3)
            if cost < 10**9:
                vehicle_ranked.append((cost, vehicle, reasons))
        vehicle_ranked.sort(key=lambda item: (item[0], float(item[1].max_length or 0), item[1].id))
        vehicle_ranked = vehicle_ranked[:MAX_VEHICLE_CANDIDATES_PER_GROUP]

        if not courier_ranked:
            unassigned.append(
                {
                    "group_id": group["group_id"],
                    "parcel_ids": [p["id"] for p in parcels],
                    "reason": "Aucun livreur eligible du depot pour cette date",
                }
            )
            continue
        if not vehicle_ranked:
            unassigned.append(
                {
                    "group_id": group["group_id"],
                    "parcel_ids": [p["id"] for p in parcels],
                    "reason": "Aucun vehicule actif compatible avec le poids et le volume du groupe",
                }
            )
            continue

        for courier_cost, courier, courier_reasons in courier_ranked:
            for vehicle_cost, vehicle, vehicle_reasons in vehicle_ranked:
                # La distance est la meme pour les ressources d'un meme groupe. Elle reste
                # dans le cout global pour favoriser une solution logistique compacte.
                distance_cost = int(route["distance_km"] * 25)
                expert_cost = max(0, distance_cost + courier_cost + vehicle_cost)
                candidates.append(
                    {
                        "candidate_id": candidate_id,
                        "group": group,
                        "route": route,
                        "courier": courier,
                        "vehicle": vehicle,
                        "expert_cost": expert_cost,
                        "rule_reasons": courier_reasons + vehicle_reasons,
                        "total_weight": total_weight,
                        "total_volume_cm3": total_volume_cm3,
                    }
                )
                candidate_id += 1

    return candidates, unassigned


def select_candidates_with_ortools(candidates: list[dict], groups: list[dict]) -> tuple[list[dict], list[str]]:
    model = cp_model.CpModel()
    variables = {
        candidate["candidate_id"]: model.NewBoolVar(f"candidate_{candidate['candidate_id']}")
        for candidate in candidates
    }

    candidates_by_group: dict[str, list[dict]] = defaultdict(list)
    for candidate in candidates:
        candidates_by_group[candidate["group"]["group_id"]].append(candidate)

    unassigned_variables: dict[str, cp_model.IntVar] = {}
    for group in groups:
        group_id = group["group_id"]
        group_candidates = candidates_by_group.get(group_id, [])
        if not group_candidates:
            continue
        unassigned_var = model.NewBoolVar(f"unassigned_{group_id}")
        unassigned_variables[group_id] = unassigned_var
        model.Add(
            sum(variables[item["candidate_id"]] for item in group_candidates) + unassigned_var == 1
        )

    courier_variables: dict[int, list[cp_model.IntVar]] = defaultdict(list)
    vehicle_variables: dict[int, list[cp_model.IntVar]] = defaultdict(list)
    for candidate in candidates:
        variable = variables[candidate["candidate_id"]]
        courier_variables[candidate["courier"].id].append(variable)
        vehicle_variables[candidate["vehicle"].id].append(variable)

    for items in courier_variables.values():
        model.Add(sum(items) <= 1)
    for items in vehicle_variables.values():
        model.Add(sum(items) <= 1)

    objective_terms = [
        candidate["expert_cost"] * variables[candidate["candidate_id"]]
        for candidate in candidates
    ]
    objective_terms.extend(
        UNASSIGNED_GROUP_PENALTY * variable for variable in unassigned_variables.values()
    )
    model.Minimize(sum(objective_terms))

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 8.0
    solver.parameters.num_search_workers = 8
    status = solver.Solve(model)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        raise RuntimeError("OR-Tools CP-SAT n'a pas trouve d'affectation globale")

    selected = [
        candidate
        for candidate in candidates
        if solver.Value(variables[candidate["candidate_id"]]) == 1
    ]
    unassigned_groups = [
        group_id
        for group_id, variable in unassigned_variables.items()
        if solver.Value(variable) == 1
    ]
    return selected, unassigned_groups


def _delete_old_proposals(db: Session, execution_date: date, depot_filter: str | None) -> None:
    query = db.query(Tournee).filter(
        Tournee.execution_date == execution_date,
        Tournee.status == "proposed",
    )
    if depot_filter:
        query = query.filter(Tournee.depot_depart == depot_filter)
    for route in query.all():
        db.delete(route)
    db.flush()


def generate_symbolic_tournees(
    db: Session,
    *,
    execution_date: date,
    depot_depart: str | None = None,
    start_hour: int = 8,
) -> dict:
    depot_filter = normalize_depot(depot_depart) if depot_depart else None
    _delete_old_proposals(db, execution_date, depot_filter)

    parcels, coordinate_rejections = prepare_available_parcels(db, depot_filter)
    couriers = prepare_eligible_couriers(db, execution_date)
    vehicles = prepare_active_vehicles(db, execution_date)
    groups, unassigned = build_logistic_groups(parcels, vehicles)
    unassigned.extend(coordinate_rejections)

    candidates, candidate_unassigned = create_symbolic_candidates(db, groups, couriers, vehicles)
    unassigned.extend(candidate_unassigned)

    group_ids_with_candidates = {candidate["group"]["group_id"] for candidate in candidates}
    groups_with_candidates = [g for g in groups if g["group_id"] in group_ids_with_candidates]

    selected: list[dict] = []
    solver_unassigned: list[str] = []
    if candidates:
        selected, solver_unassigned = select_candidates_with_ortools(candidates, groups_with_candidates)

    for group_id in solver_unassigned:
        group = next(group for group in groups if group["group_id"] == group_id)
        unassigned.append(
            {
                "group_id": group_id,
                "parcel_ids": [p["id"] for p in group["parcels"]],
                "reason": "Ressources insuffisantes pour affecter simultanement toutes les tournees",
            }
        )

    saved_routes: list[Tournee] = []
    for number, candidate in enumerate(selected, start=1):
        group = candidate["group"]
        route = candidate["route"]
        tournee = Tournee(
            nom=f"Tournee IA symbolique {number} - {group['region']}",
            execution_date=execution_date,
            start_hour=start_hour,
            depot_depart=group["depot"],
            region=group["region"],
            status="proposed",
            generated_by="symbolic_expert_ortools",
            courier_id=candidate["courier"].id,
            vehicle_id=candidate["vehicle"].id,
            distance_km=route["distance_km"],
            total_weight_kg=candidate["total_weight"],
            total_volume_m3=candidate["total_volume_cm3"] / 1_000_000.0,
            parcel_count=len(group["parcels"]),
            heavy_parcel_count=sum(
                p["poids"] >= HEAVY_PARCEL_THRESHOLD_KG for p in group["parcels"]
            ),
            route_text=route["route_text"],
        )
        db.add(tournee)
        db.flush()

        for order, parcel in enumerate(route["ordered_parcels"], start=1):
            leg_distance = (
                route["leg_distances_km"][order - 1]
                if order - 1 < len(route["leg_distances_km"])
                else 0.0
            )
            db.add(
                TourneeColis(
                    tournee_id=tournee.id,
                    colis_id=parcel["id"],
                    ordre=order,
                    distance_depuis_precedent=leg_distance,
                )
            )
        saved_routes.append(tournee)

    db.commit()
    for route in saved_routes:
        db.refresh(route)

    return {
        "message": "Generation par systeme expert terminee",
        "generation_type": "symbolic_expert_system_plus_ortools",
        "knowledge_base_rules": len(EXPERT_RULES),
        "available_parcels": len(parcels),
        "eligible_couriers": len(couriers),
        "active_vehicles": len(vehicles),
        "logistic_groups": len(groups),
        "candidates_evaluated": len(candidates),
        "selected_routes": len(saved_routes),
        "unassigned": unassigned,
        "route_ids": [route.id for route in saved_routes],
    }


def _expert_rules_for_route(route: Tournee) -> list[str]:
    rules = ["vehicule_actif_capacite_valide", "ordre_arrets_optimise_ortools"]
    if route.courier:
        if str(route.courier.assigned_depot or "").strip().lower() == route.depot_depart:
            rules.append("livreur_meme_depot")
        if clean_region(route.courier.assigned_region) == clean_region(route.region):
            rules.append("livreur_meme_region")
        else:
            rules.append("livreur_region_proche")
    if route.heavy_parcel_count:
        rules.append("tournee_colis_lourd")
    return rules


def serialize_tournee(route: Tournee) -> dict:
    stops = []
    for stop in sorted(route.stops, key=lambda item: item.ordre):
        parcel = stop.colis
        stops.append(
            {
                "order": stop.ordre,
                "distance_from_previous_km": stop.distance_depuis_precedent,
                "parcel_id": parcel.id,
                "tracking_number": parcel.numero_suivi,
                "address": parcel.adresse_livraison,
                "recipient": parcel.nom_destinataire,
                "weight_kg": parcel.poids,
                "latitude": parcel.latitude,
                "longitude": parcel.longitude,
                "priority": parcel.priorite_colis,
                "sensitivity": parcel.sensibilite_colis,
            }
        )

    depot = DEPOTS.get(route.depot_depart, DEPOTS["kairouan"])
    vehicle_capacity = float(route.vehicle.max_length or 0) if route.vehicle else 0.0
    utilization = (route.total_weight_kg / vehicle_capacity) if vehicle_capacity > 0 else 0.0

    return {
        "id": route.id,
        "name": route.nom,
        "execution_date": route.execution_date.isoformat(),
        "start_hour": route.start_hour,
        "depot_depart": route.depot_depart,
        "depot_label": depot["label"],
        "depot_latitude": depot["latitude"],
        "depot_longitude": depot["longitude"],
        "region": route.region,
        "status": route.status,
        "generated_by": route.generated_by,
        "courier_id": route.courier_id,
        "courier_name": route.courier.name if route.courier else "-",
        "courier_assigned_region": route.courier.assigned_region if route.courier else None,
        "vehicle_id": route.vehicle_id,
        "vehicle_name": route.vehicle.name if route.vehicle else "-",
        "vehicle_registration": route.vehicle.matricule if route.vehicle else "-",
        "vehicle_capacity_kg": vehicle_capacity or None,
        "capacity_utilization": round(utilization, 4),
        "distance_km": route.distance_km,
        "total_weight_kg": route.total_weight_kg,
        "total_volume_m3": route.total_volume_m3,
        "parcel_count": route.parcel_count,
        "heavy_parcel_count": route.heavy_parcel_count,
        "route_text": route.route_text,
        "expert_rules_applied": _expert_rules_for_route(route),
        "rejection_reason": route.rejection_reason,
        "created_at": route.created_at.isoformat() if route.created_at else None,
        "accepted_at": route.accepted_at.isoformat() if route.accepted_at else None,
        "rejected_at": route.rejected_at.isoformat() if route.rejected_at else None,
        "completed_at": route.completed_at.isoformat() if route.completed_at else None,
        "stops": stops,
    }


def get_route_with_details(db: Session, route_id: int) -> Tournee | None:
    return (
        db.query(Tournee)
        .options(
            selectinload(Tournee.courier),
            selectinload(Tournee.vehicle),
            selectinload(Tournee.stops).selectinload(TourneeColis.colis),
        )
        .filter(Tournee.id == route_id)
        .first()
    )


def list_routes(db: Session, *, statuses: Iterable[str] | None = None) -> list[Tournee]:
    query = db.query(Tournee).options(
        selectinload(Tournee.courier),
        selectinload(Tournee.vehicle),
        selectinload(Tournee.stops).selectinload(TourneeColis.colis),
    )
    if statuses:
        query = query.filter(Tournee.status.in_(list(statuses)))
    return query.order_by(Tournee.execution_date.desc(), Tournee.id.desc()).all()
