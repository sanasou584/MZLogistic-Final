import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowLeft, Edit3, Plus, Printer, Search, Trash2 } from "lucide-react";
import colisService from "../../api/colisService.js";
import ThemeToggleButton from "../../components/ThemeToggleButton.jsx";
import { printColis } from "../../utils/printColis.js";

const formatDate = (value) => {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "-" : date.toLocaleString("fr-TN");
};

const decisionLabel = (parcel) => {
  const note = String(parcel?.admin_note || "").toLowerCase();
  if (note.includes("accept")) return "Accepte";
  if (note.includes("refus")) return "Refuse";
  return "En attente";
};

export default function TousColis() {
  const navigate = useNavigate();
  const [parcels, setParcels] = useState([]);
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    try {
      setError("");
      setParcels(await colisService.getAll());
    } catch (requestError) {
      setError(requestError?.response?.data?.detail || "Impossible de charger les colis.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const filtered = useMemo(() => {
    const normalized = query.trim().toLowerCase();
    if (!normalized) return parcels;
    return parcels.filter((parcel) =>
      [parcel.numero_suivi, parcel.nom_destinataire, parcel.adresse_livraison]
        .filter(Boolean)
        .some((value) => String(value).toLowerCase().includes(normalized)),
    );
  }, [parcels, query]);

  const remove = async (parcel) => {
    if (!window.confirm(`Supprimer le colis ${parcel.numero_suivi} ?`)) return;
    try {
      await colisService.delete(parcel.id);
      setParcels((current) => current.filter((item) => item.id !== parcel.id));
    } catch (requestError) {
      setError(requestError?.response?.data?.detail || "Suppression impossible.");
    }
  };

  return (
    <main className="shipperPage">
      <header className="shipperPageHeader">
        <button type="button" onClick={() => navigate("/expediteur/dashboard")} aria-label="Retour"><ArrowLeft size={19} /></button>
        <div><span>Espace expediteur</span><h1>Tous les colis</h1></div>
        <ThemeToggleButton />
      </header>
      <section className="shipperToolbar">
        <label><Search size={17} /><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Rechercher par numero, destinataire ou adresse" /></label>
        <Link to="/expediteur/colis/nouveau" className="shipperPrimaryButton"><Plus size={17} /> Nouveau colis</Link>
      </section>
      {error ? <div className="shipperError">{error}</div> : null}
      <section className="shipperParcelGrid">
        {loading ? <p>Chargement...</p> : filtered.length === 0 ? <p>Aucun colis trouve.</p> : filtered.map((parcel) => {
          const locked = decisionLabel(parcel) === "Accepte";
          return (
            <article className="shipperParcelCard" key={parcel.id}>
              <div><span>{parcel.numero_suivi}</span><strong>{parcel.nom_destinataire}</strong><p>{parcel.adresse_livraison}</p></div>
              <dl>
                <div><dt>Decision</dt><dd>{decisionLabel(parcel)}</dd></div>
                <div><dt>Statut</dt><dd>{parcel.statut || "En attente"}</dd></div>
                <div><dt>Poids</dt><dd>{parcel.poids} kg</dd></div>
                <div><dt>Derniere mise a jour</dt><dd>{formatDate(parcel.updated_at)}</dd></div>
              </dl>
              <div className="shipperParcelActions">
                <button type="button" onClick={() => printColis(parcel).catch((printError) => setError(printError.message))}>
                  <Printer size={16} /> Imprimer
                </button>
                <Link to={`/expediteur/colis/${parcel.id}/modifier`} aria-disabled={locked} onClick={(event) => locked && event.preventDefault()}><Edit3 size={16} /> Modifier</Link>
                <button type="button" disabled={locked} onClick={() => remove(parcel)}><Trash2 size={16} /> Supprimer</button>
              </div>
            </article>
          );
        })}
      </section>
    </main>
  );
}
