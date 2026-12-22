import { useEffect, useState } from "react";
import { CheckCircle2, MapPinned, Package, Scale, Truck, UserRound } from "lucide-react";
import { api } from "../../api/client.js";

const panel = { background: "var(--surface,white)", border: "1px solid rgba(148,163,184,.25)", borderRadius: 20, padding: 18, boxShadow: "0 10px 30px rgba(15,23,42,.06)" };

export default function TourneesAccepted() {
  const [items, setItems] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    api.get("/admin/tournees/accepted")
      .then((response) => setItems(response.data || []))
      .catch((err) => setError(err.response?.data?.detail || "Erreur de chargement"));
  }, []);

  return (
    <div style={{ display: "grid", gap: 18 }}>
      <div>
        <h1 style={{ marginBottom: 4 }}>Tournées acceptées</h1>
        <p style={{ color: "#64748b" }}>Tournées générées par le système expert et validées par l'administrateur.</p>
      </div>
      {error && <div style={{ ...panel, color: "#b91c1c" }}>{error}</div>}
      {!items.length && <div style={panel}>Aucune tournée acceptée.</div>}
      {items.map((item) => (
        <article key={item.id} style={panel}>
          <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 10 }}>
            <div>
              <h2 style={{ margin: 0 }}>{item.name}</h2>
              <span style={{ color: "#64748b" }}>{item.execution_date} · {item.depot_label} · {item.region}</span>
            </div>
            <span style={{ color: "#166534", background: "#dcfce7", padding: "7px 12px", borderRadius: 999, fontWeight: 800 }}><CheckCircle2 size={16} /> Acceptée</span>
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit,minmax(180px,1fr))", gap: 12, marginTop: 16 }}>
            <div><UserRound size={17} /> <b>{item.courier_name}</b></div>
            <div><Truck size={17} /> {item.vehicle_name}</div>
            <div><Package size={17} /> {item.parcel_count} colis</div>
            <div><Scale size={17} /> {Number(item.total_weight_kg || 0).toFixed(1)} kg</div>
            <div><MapPinned size={17} /> {Number(item.distance_km || 0).toFixed(1)} km</div>
          </div>
          <details style={{ marginTop: 14 }}>
            <summary style={{ cursor: "pointer", fontWeight: 800 }}>Voir les arrêts</summary>
            <ol>{(item.stops || []).map((stop) => <li key={stop.parcel_id}>{stop.tracking_number} — {stop.address}</li>)}</ol>
          </details>
        </article>
      ))}
    </div>
  );
}
