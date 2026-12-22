import { useCallback, useEffect, useState } from "react";
import {
  BrainCircuit,
  CheckCircle2,
  MapPinned,
  PackageSearch,
  RefreshCw,
  Route,
  Scale,
  Sparkles,
  Truck,
  UserRoundCheck,
  XCircle,
} from "lucide-react";
import { api } from "../../api/client.js";

const today = new Date().toISOString().slice(0, 10);

const styles = {
  page: { display: "grid", gap: 20, paddingBottom: 40 },
  hero: {
    padding: 24,
    borderRadius: 24,
    color: "white",
    background: "linear-gradient(135deg,#0f766e,#0f4c81)",
    boxShadow: "0 18px 48px rgba(15,76,129,.22)",
  },
  grid: { display: "grid", gridTemplateColumns: "repeat(auto-fit,minmax(220px,1fr))", gap: 14 },
  panel: {
    background: "var(--surface,white)",
    border: "1px solid rgba(148,163,184,.24)",
    borderRadius: 20,
    padding: 18,
    boxShadow: "0 10px 30px rgba(15,23,42,.06)",
  },
  input: {
    width: "100%",
    border: "1px solid #cbd5e1",
    borderRadius: 12,
    padding: "11px 12px",
    background: "transparent",
    color: "inherit",
  },
  primary: {
    border: 0,
    borderRadius: 12,
    padding: "12px 16px",
    fontWeight: 800,
    color: "white",
    background: "linear-gradient(135deg,#0f766e,#2563eb)",
    cursor: "pointer",
  },
  secondary: {
    border: "1px solid #cbd5e1",
    borderRadius: 10,
    padding: "9px 12px",
    fontWeight: 700,
    background: "transparent",
    color: "inherit",
    cursor: "pointer",
  },
};

function Metric({ icon, label, value, hint }) {
  return (
    <div style={{ ...styles.panel, padding: 14 }}>
      <div style={{ display: "flex", alignItems: "center", gap: 8, color: "#0f766e", fontWeight: 800 }}>
        {icon}
        {label}
      </div>
      <div style={{ fontSize: "1.35rem", fontWeight: 900, marginTop: 8 }}>{value}</div>
      {hint && <small style={{ color: "#64748b" }}>{hint}</small>}
    </div>
  );
}

function RouteCard({ item, onRefresh }) {
  const [busy, setBusy] = useState(false);

  async function accept() {
    setBusy(true);
    try {
      await api.post(`/admin/tournees/${item.id}/accept`);
      await onRefresh();
    } finally {
      setBusy(false);
    }
  }

  async function reject() {
    const reason = window.prompt("Motif du refus de la tournée :");
    if (!reason || reason.trim().length < 3) return;
    setBusy(true);
    try {
      await api.post(`/admin/tournees/${item.id}/reject`, { reason: reason.trim() });
      await onRefresh();
    } finally {
      setBusy(false);
    }
  }

  const utilization = Math.round(Number(item.capacity_utilization || 0) * 100);

  return (
    <article style={styles.panel}>
      <div style={{ display: "flex", justifyContent: "space-between", gap: 12, flexWrap: "wrap" }}>
        <div>
          <span style={{ color: "#0f766e", fontWeight: 900 }}>{item.region}</span>
          <h3 style={{ margin: "5px 0" }}>{item.name}</h3>
          <div style={{ color: "#64748b" }}>{item.depot_label} · {item.execution_date} à {item.start_hour} h</div>
        </div>
        <span style={{ alignSelf: "start", background: "#ecfeff", color: "#0f766e", padding: "7px 11px", borderRadius: 999, fontWeight: 800 }}>
          IA symbolique + OR-Tools
        </span>
      </div>

      <div style={{ ...styles.grid, marginTop: 16 }}>
        <Metric icon={<MapPinned size={18} />} label="Distance optimisée" value={`${Number(item.distance_km || 0).toFixed(1)} km`} />
        <Metric icon={<PackageSearch size={18} />} label="Colis" value={item.parcel_count} hint={`${item.heavy_parcel_count || 0} colis lourd(s)`} />
        <Metric icon={<Scale size={18} />} label="Charge" value={`${Number(item.total_weight_kg || 0).toFixed(1)} kg`} hint={`${utilization} % de la capacité`} />
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit,minmax(200px,1fr))", gap: 10, marginTop: 14 }}>
        <div><b>Livreur :</b> {item.courier_name}</div>
        <div><b>Région livreur :</b> {item.courier_assigned_region || "Non renseignée"}</div>
        <div><b>Véhicule :</b> {item.vehicle_name} ({item.vehicle_registration})</div>
        <div><b>Capacité véhicule :</b> {item.vehicle_capacity_kg ?? "-"} kg</div>
      </div>

      <details style={{ marginTop: 14 }}>
        <summary style={{ cursor: "pointer", fontWeight: 800 }}>Règles appliquées par le système expert</summary>
        <ul>
          {(item.expert_rules_applied || []).map((rule) => <li key={rule}>{rule.replaceAll("_", " ")}</li>)}
        </ul>
      </details>

      <details style={{ marginTop: 14 }}>
        <summary style={{ cursor: "pointer", fontWeight: 800 }}>Ordre des arrêts calculé par OR-Tools</summary>
        <ol>
          {(item.stops || []).map((stop) => (
            <li key={stop.parcel_id} style={{ margin: "8px 0" }}>
              <b>{stop.tracking_number}</b> — {stop.address} — {stop.weight_kg} kg
            </li>
          ))}
        </ol>
      </details>

      <div style={{ display: "flex", gap: 10, marginTop: 18, flexWrap: "wrap" }}>
        <button type="button" disabled={busy} onClick={accept} style={{ ...styles.primary, background: "#16a34a" }}>
          <CheckCircle2 size={17} style={{ verticalAlign: "middle", marginRight: 6 }} /> Accepter
        </button>
        <button type="button" disabled={busy} onClick={reject} style={{ ...styles.secondary, color: "#dc2626", borderColor: "#fecaca" }}>
          <XCircle size={17} style={{ verticalAlign: "middle", marginRight: 6 }} /> Refuser
        </button>
      </div>
    </article>
  );
}

export default function RoutePlanner() {
  const [form, setForm] = useState({ execution_date: today, depot_depart: "", start_hour: 8 });
  const [routes, setRoutes] = useState([]);
  const [summary, setSummary] = useState(null);
  const [rules, setRules] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    const [routesResponse, rulesResponse] = await Promise.all([
      api.get("/admin/tournees/proposed"),
      api.get("/admin/tournees/expert-rules"),
    ]);
    setRoutes(routesResponse.data || []);
    setRules(rulesResponse.data?.rules || []);
  }, []);

  useEffect(() => {
    load().catch((err) => setError(err.response?.data?.detail || "Erreur de chargement"));
  }, [load]);

  async function generate(event) {
    event.preventDefault();
    setLoading(true);
    setError("");
    try {
      const response = await api.post("/admin/tournees/generate", {
        execution_date: form.execution_date,
        depot_depart: form.depot_depart || null,
        start_hour: Number(form.start_hour),
      });
      setSummary(response.data);
      await load();
    } catch (err) {
      setError(err.response?.data?.detail || "La génération des tournées a échoué");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div style={styles.page}>
      <section style={styles.hero}>
        <div style={{ display: "flex", gap: 14, alignItems: "center" }}>
          <BrainCircuit size={34} />
          <div>
            <h1 style={{ margin: 0 }}>Système expert d’IA symbolique</h1>
            <p style={{ marginBottom: 0, opacity: 0.9 }}>
              Les règles métier filtrent les ressources, le moteur symbolique affecte livreurs et véhicules, puis OR-Tools optimise les parcours. Aucun modèle de machine learning n’est utilisé.
            </p>
          </div>
        </div>
      </section>

      <section style={styles.panel}>
        <form onSubmit={generate} style={{ ...styles.grid, alignItems: "end" }}>
          <label>
            <b>Date d'exécution</b>
            <input type="date" min={today} value={form.execution_date} onChange={(e) => setForm({ ...form, execution_date: e.target.value })} style={styles.input} />
          </label>
          <label>
            <b>Dépôt</b>
            <select value={form.depot_depart} onChange={(e) => setForm({ ...form, depot_depart: e.target.value })} style={styles.input}>
              <option value="">Tous les dépôts</option>
              <option value="kairouan">Kairouan</option>
              <option value="sousse">Sousse</option>
            </select>
          </label>
          <label>
            <b>Heure de départ</b>
            <input type="number" min="5" max="18" value={form.start_hour} onChange={(e) => setForm({ ...form, start_hour: e.target.value })} style={styles.input} />
          </label>
          <button type="submit" disabled={loading} style={styles.primary}>
            {loading ? <RefreshCw size={17} /> : <Sparkles size={17} />} {loading ? "Génération..." : "Générer les tournées"}
          </button>
        </form>
        {error && <p style={{ color: "#b91c1c", fontWeight: 800 }}>{error}</p>}
      </section>

      {summary && (
        <section style={styles.panel}>
          <h2 style={{ marginTop: 0 }}>Résultat de la génération</h2>
          <div style={styles.grid}>
            <Metric icon={<PackageSearch size={18} />} label="Colis disponibles" value={summary.available_parcels} />
            <Metric icon={<UserRoundCheck size={18} />} label="Livreurs éligibles" value={summary.eligible_couriers} />
            <Metric icon={<Truck size={18} />} label="Véhicules actifs" value={summary.active_vehicles} />
            <Metric icon={<Route size={18} />} label="Groupes logistiques" value={summary.logistic_groups} />
            <Metric icon={<BrainCircuit size={18} />} label="Candidats par règles" value={summary.candidates_evaluated} />
            <Metric icon={<CheckCircle2 size={18} />} label="Tournées proposées" value={summary.selected_routes} />
          </div>
          {!!summary.unassigned?.length && (
            <details style={{ marginTop: 12 }}>
              <summary style={{ cursor: "pointer", fontWeight: 800 }}>Colis ou groupes non affectés</summary>
              <ul>{summary.unassigned.map((item, index) => <li key={index}>{item.reason}</li>)}</ul>
            </details>
          )}
        </section>
      )}

      <section style={styles.panel}>
        <details>
          <summary style={{ cursor: "pointer", fontWeight: 900 }}>Base de connaissances — {rules.length} règles</summary>
          <ol>{rules.map((rule) => <li key={rule} style={{ margin: "7px 0" }}>{rule}</li>)}</ol>
        </details>
      </section>

      <section style={{ display: "grid", gap: 16 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <h2 style={{ margin: 0 }}>Tournées proposées</h2>
          <button type="button" onClick={() => load().catch(() => {})} style={styles.secondary}><RefreshCw size={16} /> Actualiser</button>
        </div>
        {!routes.length && <div style={styles.panel}>Aucune tournée proposée. Validez des colis, ajoutez des livreurs et véhicules actifs, puis lancez la génération.</div>}
        {routes.map((item) => <RouteCard key={item.id} item={item} onRefresh={load} />)}
      </section>
    </div>
  );
}
