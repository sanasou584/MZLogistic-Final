import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  CalendarDays,
  ChevronDown,
  MapPinned,
  PackageCheck,
  RefreshCw,
  Route,
  Truck,
  UserRound,
} from "lucide-react";
import { setOptions, importLibrary } from "@googlemaps/js-api-loader";
import { api } from "../../api/client.js";
import "./Planification.css";

const normalize = (value) => String(value || "").trim().toLowerCase();

function formatDate(value) {
  if (!value) return "-";
  const date = new Date(`${value}T00:00:00`);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleDateString("fr-TN");
}

function formatDistance(value) {
  const number = Number(value);
  return Number.isFinite(number) ? `${number.toFixed(number >= 100 ? 0 : 1)} km` : "-";
}

function routePoints(tournee) {
  const depotLat = Number(tournee?.depot_latitude);
  const depotLng = Number(tournee?.depot_longitude);
  const stops = Array.isArray(tournee?.stops) ? tournee.stops : [];
  const points = [];
  if (Number.isFinite(depotLat) && Number.isFinite(depotLng)) {
    points.push({ lat: depotLat, lng: depotLng, label: "D", kind: "depot" });
  }
  for (const stop of stops) {
    const lat = Number(stop.latitude);
    const lng = Number(stop.longitude);
    if (!Number.isFinite(lat) || !Number.isFinite(lng)) continue;
    points.push({
      lat,
      lng,
      label: String(stop.order || points.length),
      kind: "stop",
      title: stop.address || stop.tracking_number,
    });
  }
  if (points.length > 1 && points[0]?.kind === "depot") points.push({ ...points[0], label: "D" });
  return points;
}

let googleMapsConfigured = false;

function GoogleRouteMap({ tournee }) {
  const mapNodeRef = useRef(null);
  const overlaysRef = useRef([]);
  const points = useMemo(() => routePoints(tournee), [tournee]);
  const [mapError, setMapError] = useState("");
  const [roadInfo, setRoadInfo] = useState(null);
  const [roadLoading, setRoadLoading] = useState(false);

  useEffect(() => {
    let cancelled = false;

    async function loadMap() {
      if (!mapNodeRef.current || points.length < 2) return;

      const apiKey = String(import.meta.env.VITE_GOOGLE_MAPS_API_KEY || "").trim();
      if (!apiKey) {
        setMapError("Clé Google Maps absente. Ajoutez VITE_GOOGLE_MAPS_API_KEY dans frontend/.env.local.");
        return;
      }

      try {
        setMapError("");
        setRoadInfo(null);
        setRoadLoading(true);

        if (!googleMapsConfigured) {
          setOptions({ key: apiKey, language: "fr", region: "TN", v: "weekly" });
          googleMapsConfigured = true;
        }

        const { Map, Polyline } = await importLibrary("maps");
        await importLibrary("marker");
        if (cancelled || !mapNodeRef.current) return;

        for (const overlay of overlaysRef.current) overlay?.setMap?.(null);
        overlaysRef.current = [];

        const googleMaps = window.google?.maps;
        if (!googleMaps) throw new Error("Google Maps JavaScript API non disponible");

        const rawPath = points.map((point) => ({ lat: point.lat, lng: point.lng }));
        const map = new Map(mapNodeRef.current, {
          center: rawPath[0],
          zoom: 11,
          mapTypeControl: true,
          streetViewControl: false,
          fullscreenControl: true,
          gestureHandling: "greedy",
        });

        const bounds = new googleMaps.LatLngBounds();
        rawPath.forEach((point) => bounds.extend(point));

        points.forEach((point, index) => {
          if (index === points.length - 1 && point.kind === "depot") return;
          const depot = point.kind === "depot";
          const marker = new googleMaps.Marker({
            map,
            position: { lat: point.lat, lng: point.lng },
            title: depot
              ? `Dépôt ${tournee?.depot_label || tournee?.depot_depart || ""}`
              : point.title || `Arrêt ${point.label}`,
            label: {
              text: depot ? "D" : String(point.label),
              color: "#FFFFFF",
              fontSize: depot ? "13px" : "10px",
              fontWeight: "800",
            },
            icon: {
              path: googleMaps.SymbolPath.CIRCLE,
              scale: depot ? 11 : 8,
              fillColor: depot ? "#F59E0B" : "#10B981",
              fillOpacity: 1,
              strokeColor: "#FFFFFF",
              strokeWeight: 2.5,
            },
          });
          overlaysRef.current.push(marker);
        });

        map.fitBounds(bounds, 52);

        // Le backend reprend la logique du code initial fourni : OSRM calcule
        // la géométrie routière (GeoJSON) en conservant EXACTEMENT l'ordre
        // des arrêts produit par OR-Tools. Google Maps sert uniquement à
        // afficher le fond de carte, les marqueurs et cette géométrie.
        const { data } = await api.get(`/admin/tournees/${tournee.id}/road-route`);
        if (cancelled) return;

        const roadPath = Array.isArray(data?.road_path)
          ? data.road_path
              .map((point) => ({ lat: Number(point.lat), lng: Number(point.lng) }))
              .filter((point) => Number.isFinite(point.lat) && Number.isFinite(point.lng))
          : [];

        if (roadPath.length < 2) {
          throw new Error("Itinéraire routier vide");
        }

        const roadBounds = new googleMaps.LatLngBounds();
        roadPath.forEach((point) => roadBounds.extend(point));

        const routeLine = new Polyline({
          map,
          path: roadPath,
          geodesic: false,
          strokeColor: "#16A34A",
          strokeOpacity: 0.96,
          strokeWeight: 6,
          zIndex: 5,
        });
        overlaysRef.current.push(routeLine);
        map.fitBounds(roadBounds, 46);

        setRoadInfo({
          distanceKm: Number(data?.road_distance_km || 0),
          durationMinutes: Number(data?.road_duration_minutes || 0),
          batches: Number(data?.api_batches || 0),
          fallbackSegments: Number(data?.fallback_segments || 0),
        });

        if (Number(data?.fallback_segments || 0) > 0) {
          setMapError(
            `${data.fallback_segments} segment(s) n'ont pas pu être routés.`,
          );
        }
      } catch (error) {
        console.error("Google Maps / OSRM planification:", error);
        if (!cancelled) {
          const detail = error?.response?.data?.detail;
          setMapError(
            detail ||
              "Impossible de calculer le trajet routier OSRM. Vérifiez votre connexion Internet et le service de routage.",
          );
        }
      } finally {
        if (!cancelled) setRoadLoading(false);
      }
    }

    loadMap();
    return () => {
      cancelled = true;
      for (const overlay of overlaysRef.current) overlay?.setMap?.(null);
      overlaysRef.current = [];
    };
  }, [points, tournee?.id, tournee?.depot_depart, tournee?.depot_label]);

  if (points.length < 2) {
    return <div className="planningMapEmpty">Coordonnées GPS insuffisantes pour afficher Google Maps.</div>;
  }

  return (
    <div className="planningGoogleMapFrame">
      {mapError && <div className="planningMapError">{mapError}</div>}
      <div className="planningMapStage">
        <div ref={mapNodeRef} className="planningGoogleMap" aria-label="Carte Google Maps de la tournée planifiée" />
        {roadLoading && (
          <div className="planningMapLoading">
            <RefreshCw size={16} className="isSpinning" /> Calcul du trajet routier OSRM…
          </div>
        )}
        {roadInfo && (
          <div className="planningRoadStats">
            <strong>{roadInfo.distanceKm > 0 ? `${roadInfo.distanceKm.toFixed(1)} km` : "Route calculée"}</strong>
            {roadInfo.durationMinutes > 0 && <span>≈ {Math.round(roadInfo.durationMinutes)} min</span>}
          </div>
        )}
      </div>
      <div className="planningMapLegend">
        <span><i className="isDepot" /> Dépôt</span>
        <span><i className="isStop" /> Arrêts OR-Tools</span>
        <span><i className="isRoad" /> Trajet routier OSRM</span>
        <strong>Planification statique — aucun tracking GPS live</strong>
      </div>
    </div>
  );
}

function SummaryCard({ icon, label, value }) {
  return (
    <div className="planningSummaryCard">
      <span>{icon}</span>
      <div><small>{label}</small><strong>{value}</strong></div>
    </div>
  );
}

export default function Planification() {
  const [routes, setRoutes] = useState([]);
  const [selectedId, setSelectedId] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [dateFilter, setDateFilter] = useState("");
  const [depotFilter, setDepotFilter] = useState("");
  const [courierFilter, setCourierFilter] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const { data } = await api.get("/admin/tournees/accepted");
      const rows = Array.isArray(data) ? data : [];
      setRoutes(rows);
      setSelectedId((current) => current && rows.some((item) => item.id === current) ? current : rows[0]?.id || null);
    } catch (requestError) {
      setError(requestError?.response?.data?.detail || "Impossible de charger la planification.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const courierOptions = useMemo(() => [...new Set(routes.map((item) => item.courier_name).filter(Boolean))].sort(), [routes]);
  const filtered = useMemo(() => routes.filter((item) => {
    if (dateFilter && item.execution_date !== dateFilter) return false;
    if (depotFilter && normalize(item.depot_depart) !== depotFilter) return false;
    if (courierFilter && item.courier_name !== courierFilter) return false;
    return true;
  }), [routes, dateFilter, depotFilter, courierFilter]);

  useEffect(() => {
    if (!filtered.some((item) => item.id === selectedId)) setSelectedId(filtered[0]?.id || null);
  }, [filtered, selectedId]);

  const selected = filtered.find((item) => item.id === selectedId) || null;
  const totalParcels = filtered.reduce((sum, item) => sum + Number(item.parcel_count || 0), 0);
  const totalDistance = filtered.reduce((sum, item) => sum + Number(item.distance_km || 0), 0);

  return (
    <section className="planningPage">
      <header className="planningHero">
        <div>
          <span className="planningEyebrow"><MapPinned size={16} /> Planification opérationnelle</span>
          <h1>Planification des tournées</h1>
          <p>Consultez les tournées acceptées, leurs ressources et l’ordre des arrêts. Cette page n’utilise aucun suivi GPS en temps réel.</p>
        </div>
        <button type="button" className="planningRefresh" onClick={load} disabled={loading}>
          <RefreshCw size={17} className={loading ? "isSpinning" : ""} /> Actualiser
        </button>
      </header>

      <div className="planningSummaryGrid">
        <SummaryCard icon={<Route size={20} />} label="Tournées visibles" value={filtered.length} />
        <SummaryCard icon={<PackageCheck size={20} />} label="Colis planifiés" value={totalParcels} />
        <SummaryCard icon={<Truck size={20} />} label="Distance totale" value={formatDistance(totalDistance)} />
        <SummaryCard icon={<UserRound size={20} />} label="Livreurs" value={new Set(filtered.map((item) => item.courier_id)).size} />
      </div>

      <div className="planningFilters">
        <label><span>Date</span><input type="date" value={dateFilter} onChange={(event) => setDateFilter(event.target.value)} /></label>
        <label><span>Dépôt</span><select value={depotFilter} onChange={(event) => setDepotFilter(event.target.value)}><option value="">Tous les dépôts</option><option value="kairouan">Kairouan</option><option value="sousse">Sousse</option></select></label>
        <label><span>Livreur</span><select value={courierFilter} onChange={(event) => setCourierFilter(event.target.value)}><option value="">Tous les livreurs</option>{courierOptions.map((name) => <option key={name} value={name}>{name}</option>)}</select></label>
      </div>

      {error && <div className="planningError">{error}</div>}

      <div className="planningWorkspace">
        <aside className="planningRouteList">
          <div className="planningSectionTitle"><Route size={17} /> Tournées acceptées</div>
          {loading ? <p className="planningMuted">Chargement...</p> : filtered.length === 0 ? <p className="planningMuted">Aucune tournée acceptée pour ces filtres.</p> : filtered.map((item) => (
            <button key={item.id} type="button" className={`planningRouteItem ${item.id === selectedId ? "isActive" : ""}`} onClick={() => setSelectedId(item.id)}>
              <div><strong>{item.name}</strong><span>{item.region} · {item.depot_label || item.depot_depart}</span></div>
              <div className="planningRouteMeta"><span><CalendarDays size={14} /> {formatDate(item.execution_date)} à {item.start_hour}h</span><span>{item.parcel_count} colis · {formatDistance(item.distance_km)}</span><span>{item.courier_name} · {item.vehicle_registration}</span></div>
              <ChevronDown size={17} className="planningRouteChevron" />
            </button>
          ))}
        </aside>

        <div className="planningDetail">
          {!selected ? <div className="planningEmpty">Sélectionnez une tournée acceptée.</div> : <>
            <div className="planningDetailHeader">
              <div><span className="planningStatus">Acceptée</span><h2>{selected.name}</h2><p>{selected.depot_label} → {selected.region}</p></div>
              <div className="planningResourcePills"><span><UserRound size={15} /> {selected.courier_name}</span><span><Truck size={15} /> {selected.vehicle_name} · {selected.vehicle_registration}</span></div>
            </div>
            <GoogleRouteMap tournee={selected} />
            <div className="planningStops">
              <h3>Ordre des arrêts</h3>
              <div className="planningStopList">
                {(selected.stops || []).map((stop, index) => (
                  <article key={`${stop.parcel_id}-${stop.order}`} className="planningStop">
                    <span className="planningStopOrder">{stop.order || index + 1}</span>
                    <div><strong>{stop.tracking_number}</strong><p>{stop.address}</p><small>{stop.recipient} · {stop.weight_kg} kg{stop.distance_from_previous_km != null ? ` · ${Number(stop.distance_from_previous_km).toFixed(2)} km depuis l'arrêt précédent` : ""}</small></div>
                  </article>
                ))}
              </div>
            </div>
          </>}
        </div>
      </div>
    </section>
  );
}
