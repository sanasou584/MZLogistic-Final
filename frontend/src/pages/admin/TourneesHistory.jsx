import { useEffect, useState } from "react";
import { Archive, CheckCircle2, XCircle } from "lucide-react";
import { api } from "../../api/client.js";

const panel = { background: "var(--surface,white)", border: "1px solid rgba(148,163,184,.25)", borderRadius: 18, padding: 17, boxShadow: "0 10px 30px rgba(15,23,42,.05)" };

export default function TourneesHistory() {
  const [items, setItems] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    api.get("/admin/tournees/history")
      .then((response) => setItems(response.data || []))
      .catch((err) => setError(err.response?.data?.detail || "Erreur de chargement"));
  }, []);

  return (
    <div style={{ display: "grid", gap: 16 }}>
      <div>
        <h1 style={{ marginBottom: 4 }}><Archive size={28} /> Historique des tournées</h1>
        <p style={{ color: "#64748b" }}>Historique des tournées terminées ou refusées générées par le système expert.</p>
      </div>
      {error && <div style={{ ...panel, color: "#b91c1c" }}>{error}</div>}
      {!items.length && <div style={panel}>Aucun historique disponible.</div>}
      {items.map((item) => {
        const completed = item.status === "completed";
        return (
          <article key={item.id} style={panel}>
            <div style={{ display: "flex", justifyContent: "space-between", gap: 12, flexWrap: "wrap" }}>
              <div>
                <h3 style={{ margin: 0 }}>{item.name}</h3>
                <div style={{ color: "#64748b", marginTop: 5 }}>{item.execution_date} · {item.courier_name} · {item.vehicle_name}</div>
              </div>
              <span style={{ color: completed ? "#166534" : "#991b1b", background: completed ? "#dcfce7" : "#fee2e2", padding: "7px 11px", borderRadius: 999, fontWeight: 800 }}>
                {completed ? <CheckCircle2 size={16} /> : <XCircle size={16} />} {completed ? "Terminée" : "Refusée"}
              </span>
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit,minmax(170px,1fr))", gap: 10, marginTop: 14 }}>
              <div><b>Dépôt :</b> {item.depot_label}</div>
              <div><b>Gouvernorat :</b> {item.region}</div>
              <div><b>Distance :</b> {Number(item.distance_km || 0).toFixed(1)} km</div>
              <div><b>Colis :</b> {item.parcel_count}</div>
              <div><b>Poids :</b> {Number(item.total_weight_kg || 0).toFixed(1)} kg</div>
            </div>
            {item.rejection_reason && <p style={{ color: "#991b1b" }}><b>Motif :</b> {item.rejection_reason}</p>}
          </article>
        );
      })}
    </div>
  );
}
