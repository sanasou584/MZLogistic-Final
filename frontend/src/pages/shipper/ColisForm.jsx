import { useEffect, useMemo, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import {
  AlertCircle,
  ArrowLeft,
  Check,
  PackagePlus,
  Plus,
  Trash2,
  Truck,
} from "lucide-react";

import colisService from "../../api/colisService.js";
import ThemeToggleButton from "../../components/ThemeToggleButton.jsx";
import { isApprovedAdminNote } from "../../constants/adminDecision.js";
import {
  getDelegations,
  getLocalities,
  governorates,
  isCanonicalLocation,
} from "../../data/tunisiaLocations.js";
import "./ColisForm.css";

const LOCATION_NAMES = governorates;
const CLOTHING_SIZES = ["XS", "S", "M", "L", "XL", "XXL"];
const SHOE_SIZES = ["36", "37", "38", "39", "40", "41", "42", "43", "44", "45"];
const OTHER_SIZES = ["Unique", "Petit", "Moyen", "Grand", "Très grand"];

const STATUS_META = {
  en_attente: { label: "En attente", tone: "waiting" },
  planifie: { label: "Planifié", tone: "planned" },
  annule: { label: "Annulé", tone: "cancelled" },
};

const INITIAL_FORM = {
  gouvernorat: "",
  delegation: "",
  localite: "",
  rue: "",
  nom_destinataire: "",
  genre_destinataire: "",
  telephone1: "",
  telephone2: "",
  email_destinataire: "",
  poids: "",
  statut: "en_attente",
  prix: "",
  longueur: "",
  largeur: "",
  hauteur: "",
  priorite_colis: "normal",
  ouvrir_colis: "non",
  sensibilite_colis: "",
};

let productSequence = 0;

function createProduct(values = {}) {
  const type = values.type || "autre";
  return {
    _id: ++productSequence,
    nom: values.nom || "",
    quantite: values.quantite ?? 1,
    prix: values.prix ?? "",
    type,
    taille: values.taille || getSizes(type)[0],
  };
}

function getSizes(type) {
  if (type === "vetement") return CLOTHING_SIZES;
  if (type === "chaussure") return SHOE_SIZES;
  return OTHER_SIZES;
}

function calculateDeliveryFee(weight) {
  const value = Number(weight);
  if (!value || value <= 0) return "";
  if (value < 4) return "8.00";
  if (value < 5) return "15.00";
  return "20.00";
}

function digitsOnly(value) {
  return String(value || "").replace(/\D/g, "").slice(0, 8);
}

function formatPhone(value) {
  const digits = digitsOnly(value);
  if (digits.length <= 2) return digits;
  if (digits.length <= 5) return `${digits.slice(0, 2)} ${digits.slice(2)}`;
  return `${digits.slice(0, 2)} ${digits.slice(2, 5)} ${digits.slice(5)}`;
}

function validateName(value) {
  const name = value.trim();
  if (!name) return "Le nom complet est requis.";
  if (name.length < 3) return "Le nom doit contenir au moins 3 caractères.";
  if (/\d/.test(name)) return "Le nom ne doit pas contenir de chiffres.";
  if (/[^a-zA-ZÀ-ÿ\s\-']/u.test(name)) return "Le nom contient un caractère non autorisé.";
  return null;
}

function validatePhone(value, required) {
  const digits = digitsOnly(value);
  if (!digits && !required) return null;
  if (!digits) return "Le numéro de téléphone est requis.";
  if (digits.length !== 8) return `Saisissez exactement 8 chiffres (${digits.length}/8).`;
  return null;
}

function validateEmail(value) {
  if (!value.trim()) return null;
  return /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(value.trim())
    ? null
    : "Saisissez une adresse e-mail valide.";
}

function composeAddress(form) {
  return [form.rue, form.localite, form.delegation, form.gouvernorat, "Tunisie"]
    .map((part) => String(part || "").trim())
    .filter(Boolean)
    .join(", ");
}

function parseLegacyAddress(address) {
  const parts = String(address || "")
    .split(",")
    .map((part) => part.trim())
    .filter(Boolean);

  if (parts.at(-1)?.toLocaleLowerCase("fr") === "tunisie") parts.pop();
  const governorate = parts.at(-1) || "";
  if (!LOCATION_NAMES.includes(governorate)) {
    return { rue: address || "", localite: "", delegation: "", gouvernorat: "" };
  }

  parts.pop();
  const delegation = parts.at(-1) || "";
  const validDelegations = getDelegations(governorate);
  if (!validDelegations.includes(delegation)) {
    return { rue: parts.join(", "), localite: "", delegation: "", gouvernorat: governorate };
  }

  parts.pop();
  const possibleLocality = parts.at(-1) || "";
  const validLocalities = getLocalities(governorate, delegation);
  const hasLocality = validLocalities.includes(possibleLocality);
  if (hasLocality) parts.pop();

  return {
    rue: parts.join(", "),
    localite: hasLocality ? possibleLocality : "",
    delegation,
    gouvernorat: governorate,
  };
}

function serverErrorMessage(error) {
  const detail = error?.response?.data?.detail;
  if (Array.isArray(detail)) {
    return detail.map((item) => item?.msg || String(item)).join(" ");
  }
  return String(detail || error?.message || "Une erreur est survenue pendant l'enregistrement.");
}

function describedBy(field, errors, helperId) {
  return [errors[field] ? `${field}-error` : "", helperId || ""].filter(Boolean).join(" ") || undefined;
}

function FieldError({ field, errors }) {
  if (!errors[field]) return null;
  return (
    <p className="order-field-error" id={`${field}-error`}>
      <AlertCircle aria-hidden="true" size={15} />
      {errors[field]}
    </p>
  );
}

function LegacyOption({ value, options }) {
  if (!value || options.includes(value)) return null;
  return <option value={value}>{value} (valeur existante à corriger)</option>;
}

export default function ColisForm() {
  const navigate = useNavigate();
  const { id } = useParams();
  const isEdit = Boolean(id);
  const formRef = useRef(null);
  const submittingRef = useRef(false);
  const [form, setForm] = useState(INITIAL_FORM);
  const [products, setProducts] = useState(() => [createProduct()]);
  const [errors, setErrors] = useState({});
  const [loading, setLoading] = useState(false);
  const [fetchLoading, setFetchLoading] = useState(isEdit);

  const delegations = useMemo(
    () => getDelegations(form.gouvernorat),
    [form.gouvernorat],
  );
  const localities = useMemo(
    () => getLocalities(form.gouvernorat, form.delegation),
    [form.gouvernorat, form.delegation],
  );
  const productSubtotal = useMemo(
    () => products.reduce(
      (sum, product) => sum + (Number(product.quantite) || 0) * (Number(product.prix) || 0),
      0,
    ),
    [products],
  );
  const deliveryFee = Number(form.prix) || 0;
  const grandTotal = deliveryFee + productSubtotal;
  const status = STATUS_META[form.statut] || STATUS_META.en_attente;

  useEffect(() => {
    setForm((current) => ({ ...current, prix: calculateDeliveryFee(current.poids) }));
  }, [form.poids]);

  useEffect(() => {
    if (!isEdit) return undefined;

    let cancelled = false;
    colisService
      .getOne(id)
      .then((data) => {
        if (cancelled) return;
        if (isApprovedAdminNote(data.admin_note)) {
          navigate("/expediteur/colis/tous", { replace: true });
          return;
        }

        const legacyAddress = parseLegacyAddress(data.adresse_livraison);
        const phones = String(data.telephone_destinataire || "").split(" / ");
        setForm({
          gouvernorat: data.gouvernorat || legacyAddress.gouvernorat || "",
          delegation: data.delegation || legacyAddress.delegation || "",
          localite: data.localite || legacyAddress.localite || "",
          rue: data.rue || legacyAddress.rue || "",
          nom_destinataire: data.nom_destinataire || "",
          genre_destinataire: data.genre_destinataire || "",
          telephone1: formatPhone(phones[0] || ""),
          telephone2: formatPhone(phones[1] || ""),
          email_destinataire: data.email_destinataire || "",
          poids: data.poids ?? "",
          statut: data.statut || "en_attente",
          prix: calculateDeliveryFee(data.poids),
          longueur: data.longueur ?? "",
          largeur: data.largeur ?? "",
          hauteur: data.hauteur ?? "",
          priorite_colis: data.priorite_colis || "normal",
          ouvrir_colis: data.ouvrir_colis || "non",
          sensibilite_colis: data.sensibilite_colis || "",
        });
        setProducts(
          data.produits?.length
            ? data.produits.map((product) => createProduct(product))
            : [createProduct()],
        );
      })
      .catch(() => {
        if (!cancelled) {
          setErrors({ submit: "Ce colis est introuvable ou n'est plus accessible." });
        }
      })
      .finally(() => {
        if (!cancelled) setFetchLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [id, isEdit, navigate]);

  function updateField(event) {
    let { name, value } = event.target;
    if (name === "telephone1" || name === "telephone2") value = formatPhone(value);

    setForm((current) => {
      if (name === "gouvernorat") {
        return { ...current, gouvernorat: value, delegation: "", localite: "" };
      }
      if (name === "delegation") {
        return { ...current, delegation: value, localite: "" };
      }
      return { ...current, [name]: value };
    });

    setErrors((current) => {
      const next = { ...current, [name]: null, submit: null };
      if (name === "gouvernorat") {
        next.delegation = null;
        next.localite = null;
      }
      if (name === "delegation") next.localite = null;
      return next;
    });
  }

  function updateProduct(productId, field, value) {
    setProducts((current) => current.map((product) => {
      if (product._id !== productId) return product;
      if (field === "type") {
        return { ...product, type: value, taille: getSizes(value)[0] };
      }
      return { ...product, [field]: value };
    }));
    setErrors((current) => ({ ...current, [`product-${productId}-${field}`]: null, submit: null }));
  }

  function addProduct() {
    setProducts((current) => [...current, createProduct()]);
  }

  function removeProduct(productId) {
    setProducts((current) => current.length > 1
      ? current.filter((product) => product._id !== productId)
      : current);
  }

  function validate() {
    const next = {};
    const nameError = validateName(form.nom_destinataire);
    const firstPhoneError = validatePhone(form.telephone1, true);
    const secondPhoneError = validatePhone(form.telephone2, false);
    const emailError = validateEmail(form.email_destinataire);
    if (nameError) next.nom_destinataire = nameError;
    if (firstPhoneError) next.telephone1 = firstPhoneError;
    if (secondPhoneError) next.telephone2 = secondPhoneError;
    if (emailError) next.email_destinataire = emailError;
    if (!form.genre_destinataire) next.genre_destinataire = "Le genre du destinataire est requis.";

    if (!form.gouvernorat) next.gouvernorat = "Le gouvernorat est requis.";
    else if (!LOCATION_NAMES.includes(form.gouvernorat)) next.gouvernorat = "Choisissez un gouvernorat dans la liste.";
    if (!form.delegation) next.delegation = "La délégation est requise.";
    else if (!delegations.includes(form.delegation)) next.delegation = "Choisissez une délégation valide.";
    if (!form.localite) next.localite = "La localité est requise.";
    else if (!isCanonicalLocation(form.gouvernorat, form.delegation, form.localite)) {
      next.localite = "Choisissez une localité valide.";
    }
    if (!form.rue.trim()) next.rue = "L'adresse complémentaire est requise.";
    if (!form.poids || Number(form.poids) <= 0) next.poids = "Saisissez un poids supérieur à zéro.";

    ["longueur", "largeur", "hauteur"].forEach((field) => {
      if (form[field] !== "" && Number(form[field]) <= 0) {
        next[field] = "La valeur doit être supérieure à zéro.";
      }
    });

    products.forEach((product) => {
      if (!product.nom.trim()) next[`product-${product._id}-nom`] = "La désignation est requise.";
      if (!product.quantite || Number(product.quantite) < 1) {
        next[`product-${product._id}-quantite`] = "Minimum 1.";
      }
      if (product.prix === "" || Number(product.prix) < 0) {
        next[`product-${product._id}-prix`] = "Saisissez un prix valide.";
      }
    });
    return next;
  }

  function focusError(errorMap) {
    const firstKey = Object.keys(errorMap)[0];
    if (!firstKey) return;
    window.requestAnimationFrame(() => {
      const target = document.getElementById(firstKey === "submit" ? "order-error-summary" : firstKey);
      target?.focus();
      target?.scrollIntoView({ behavior: "smooth", block: "center" });
    });
  }

  async function submit(event) {
    event.preventDefault();
    if (submittingRef.current) return;

    const validationErrors = validate();
    if (Object.keys(validationErrors).length) {
      setErrors(validationErrors);
      focusError(validationErrors);
      return;
    }

    submittingRef.current = true;
    setLoading(true);
    setErrors({});
    const payload = {
      gouvernorat: form.gouvernorat,
      delegation: form.delegation,
      localite: form.localite,
      rue: form.rue.trim(),
      adresse_livraison: composeAddress(form),
      destination_label: form.localite,
      nom_destinataire: form.nom_destinataire.trim(),
      genre_destinataire: form.genre_destinataire,
      telephone_destinataire: [digitsOnly(form.telephone1), digitsOnly(form.telephone2)]
        .filter(Boolean)
        .join(" / "),
      email_destinataire: form.email_destinataire.trim() || null,
      poids: Number(form.poids),
      longueur: form.longueur === "" ? null : Number(form.longueur),
      largeur: form.largeur === "" ? null : Number(form.largeur),
      hauteur: form.hauteur === "" ? null : Number(form.hauteur),
      prix: Number(grandTotal),
      prix_free: null,
      priorite_colis: form.priorite_colis,
      ouvrir_colis: form.ouvrir_colis,
      sensibilite_colis: form.sensibilite_colis.trim() || null,
      produits: products.map((product) => ({
        nom: product.nom.trim(),
        quantite: Number(product.quantite),
        prix: Number(product.prix),
        type: product.type,
        taille: product.taille,
      })),
    };

    try {
      if (isEdit) {
        await colisService.update(id, payload);
        navigate("/expediteur/colis/tous", { replace: true });
      } else {
        await colisService.create(payload);
        navigate("/expediteur/dashboard", { replace: true });
      }
    } catch (error) {
      const submitErrors = { submit: serverErrorMessage(error) };
      setErrors(submitErrors);
      focusError(submitErrors);
    } finally {
      submittingRef.current = false;
      setLoading(false);
    }
  }

  const errorEntries = Object.entries(errors).filter(([, message]) => Boolean(message));

  if (fetchLoading) {
    return (
      <div className="order-loading" role="status" aria-live="polite">
        <div className="order-loading-line" />
        <div className="order-loading-surface" />
        <span>Chargement de la commande...</span>
      </div>
    );
  }

  return (
    <div className="order-page">
      <header className="order-toolbar">
        <button className="order-brand" type="button" onClick={() => navigate("/expediteur/dashboard")}>
          <span className="order-brand-mark" aria-hidden="true"><Truck size={19} /></span>
          <span><strong>MZ Logistic</strong><small>Espace expéditeur</small></span>
        </button>
        <div className="order-toolbar-actions">
          <ThemeToggleButton compact />
          <button className="order-back-button" type="button" onClick={() => navigate(-1)}>
            <ArrowLeft aria-hidden="true" size={17} />
            Retour
          </button>
        </div>
      </header>

      <main className="order-shell">
        <div className="order-heading">
          <PackagePlus aria-hidden="true" size={28} />
          <div>
            <h1>{isEdit ? "Modifier la commande" : "Ajouter une nouvelle commande"}</h1>
            <span className="order-heading-rule" aria-hidden="true" />
          </div>
        </div>

        <form ref={formRef} className="order-form" onSubmit={submit} noValidate>
          {errorEntries.length > 0 && (
            <div
              className="order-error-summary"
              id="order-error-summary"
              role="alert"
              tabIndex={-1}
            >
              <AlertCircle aria-hidden="true" size={20} />
              <div>
                <strong>Vérifiez les informations saisies</strong>
                <ul>
                  {errorEntries.map(([field, message]) => (
                    <li key={field}>{message}</li>
                  ))}
                </ul>
              </div>
            </div>
          )}

          <section className="order-section" aria-labelledby="client-section-title">
            <h2 id="client-section-title">Informations sur le client</h2>
            <div className="order-grid order-client-grid">
              <div className="order-field">
                <label htmlFor="nom_destinataire">Nom complet <span aria-hidden="true">*</span></label>
                <input
                  id="nom_destinataire"
                  name="nom_destinataire"
                  value={form.nom_destinataire}
                  onChange={updateField}
                  autoComplete="name"
                  required
                  aria-invalid={Boolean(errors.nom_destinataire)}
                  aria-describedby={describedBy("nom_destinataire", errors)}
                  placeholder="Ex. Amine Ben Salah"
                />
                <FieldError field="nom_destinataire" errors={errors} />
              </div>

              <div className="order-field">
                <label htmlFor="genre_destinataire">Genre du destinataire <span aria-hidden="true">*</span></label>
                <select
                  id="genre_destinataire"
                  name="genre_destinataire"
                  value={form.genre_destinataire}
                  onChange={updateField}
                  required
                  aria-invalid={Boolean(errors.genre_destinataire)}
                  aria-describedby={describedBy("genre_destinataire", errors)}
                >
                  <option value="">Selectionner</option>
                  <option value="feminin">Feminin</option>
                  <option value="masculin">Masculin</option>
                </select>
                <FieldError field="genre_destinataire" errors={errors} />
              </div>

              <div className="order-field">
                <label htmlFor="telephone1">Téléphone <span aria-hidden="true">*</span></label>
                <div className="order-input-with-meta">
                  <input
                    id="telephone1"
                    name="telephone1"
                    value={form.telephone1}
                    onChange={updateField}
                    autoComplete="tel"
                    inputMode="numeric"
                    required
                    aria-invalid={Boolean(errors.telephone1)}
                    aria-describedby={describedBy("telephone1", errors, "telephone1-help")}
                    placeholder="20 111 222"
                  />
                  <span aria-hidden="true">{digitsOnly(form.telephone1).length}/8</span>
                </div>
                <small id="telephone1-help">Numéro tunisien à 8 chiffres.</small>
                <FieldError field="telephone1" errors={errors} />
              </div>

              <div className="order-field">
                <label htmlFor="telephone2">Téléphone 2 <span className="order-optional">Optionnel</span></label>
                <div className="order-input-with-meta">
                  <input
                    id="telephone2"
                    name="telephone2"
                    value={form.telephone2}
                    onChange={updateField}
                    autoComplete="tel"
                    inputMode="numeric"
                    aria-invalid={Boolean(errors.telephone2)}
                    aria-describedby={describedBy("telephone2", errors)}
                    placeholder="21 333 444"
                  />
                  {form.telephone2 && <span aria-hidden="true">{digitsOnly(form.telephone2).length}/8</span>}
                </div>
                <FieldError field="telephone2" errors={errors} />
              </div>

              <div className="order-field order-email-field">
                <label htmlFor="email_destinataire">E-mail <span className="order-optional">Optionnel</span></label>
                <input
                  id="email_destinataire"
                  name="email_destinataire"
                  type="email"
                  value={form.email_destinataire}
                  onChange={updateField}
                  autoComplete="email"
                  aria-invalid={Boolean(errors.email_destinataire)}
                  aria-describedby={describedBy("email_destinataire", errors)}
                  placeholder="client@exemple.tn"
                />
                <FieldError field="email_destinataire" errors={errors} />
              </div>
            </div>
          </section>

          <section className="order-section" aria-labelledby="address-section-title">
            <h2 id="address-section-title">Adresse du client</h2>
            <div className="order-grid order-address-grid">
              <div className="order-field">
                <label htmlFor="gouvernorat">Gouvernorat <span aria-hidden="true">*</span></label>
                <select
                  id="gouvernorat"
                  name="gouvernorat"
                  value={form.gouvernorat}
                  onChange={updateField}
                  required
                  aria-invalid={Boolean(errors.gouvernorat)}
                  aria-describedby={describedBy("gouvernorat", errors)}
                >
                  <option value="">Sélectionner un gouvernorat</option>
                  <LegacyOption value={form.gouvernorat} options={LOCATION_NAMES} />
                  {LOCATION_NAMES.map((name) => <option key={name} value={name}>{name}</option>)}
                </select>
                <FieldError field="gouvernorat" errors={errors} />
              </div>

              <div className="order-field">
                <label htmlFor="delegation">Délégation <span aria-hidden="true">*</span></label>
                <select
                  id="delegation"
                  name="delegation"
                  value={form.delegation}
                  onChange={updateField}
                  disabled={!form.gouvernorat}
                  required
                  aria-invalid={Boolean(errors.delegation)}
                  aria-describedby={describedBy("delegation", errors)}
                >
                  <option value="">{form.gouvernorat ? "Sélectionner une délégation" : "Choisissez d'abord un gouvernorat"}</option>
                  <LegacyOption value={form.delegation} options={delegations} />
                  {delegations.map((name) => <option key={name} value={name}>{name}</option>)}
                </select>
                <FieldError field="delegation" errors={errors} />
              </div>

              <div className="order-field">
                <label htmlFor="localite">Localité <span aria-hidden="true">*</span></label>
                <select
                  id="localite"
                  name="localite"
                  value={form.localite}
                  onChange={updateField}
                  disabled={!form.delegation}
                  required
                  aria-invalid={Boolean(errors.localite)}
                  aria-describedby={describedBy("localite", errors)}
                >
                  <option value="">{form.delegation ? "Sélectionner une localité" : "Choisissez d'abord une délégation"}</option>
                  <LegacyOption value={form.localite} options={localities} />
                  {localities.map((name) => <option key={name} value={name}>{name}</option>)}
                </select>
                <FieldError field="localite" errors={errors} />
              </div>

              <div className="order-field">
                <label htmlFor="rue">Adresse complémentaire <span aria-hidden="true">*</span></label>
                <input
                  id="rue"
                  name="rue"
                  value={form.rue}
                  onChange={updateField}
                  autoComplete="street-address"
                  required
                  aria-invalid={Boolean(errors.rue)}
                  aria-describedby={describedBy("rue", errors, "address-preview")}
                  placeholder="Rue, numéro, résidence ou repère"
                />
                <FieldError field="rue" errors={errors} />
              </div>
            </div>
            <p className="order-address-preview" id="address-preview">
              <strong>Adresse complète :</strong> {composeAddress(form) || "Complétez les quatre champs d'adresse."}
            </p>
          </section>

          <section className="order-section" aria-labelledby="products-section-title">
            <div className="order-section-heading">
              <h2 id="products-section-title">Informations sur le produit</h2>
              <button className="order-add-product" type="button" onClick={addProduct}>
                <Plus aria-hidden="true" size={16} />
                Ajouter un produit
              </button>
            </div>

            <div className="order-products">
              {products.map((product, index) => {
                const sizes = getSizes(product.type);
                const nameKey = `product-${product._id}-nom`;
                const quantityKey = `product-${product._id}-quantite`;
                const priceKey = `product-${product._id}-prix`;
                return (
                  <fieldset className="order-product-row" key={product._id}>
                    <legend>Produit {index + 1}</legend>
                    <div className="order-field order-product-name">
                      <label htmlFor={nameKey}>Désignation <span aria-hidden="true">*</span></label>
                      <input
                        id={nameKey}
                        value={product.nom}
                        onChange={(event) => updateProduct(product._id, "nom", event.target.value)}
                        required
                        aria-invalid={Boolean(errors[nameKey])}
                        aria-describedby={describedBy(nameKey, errors)}
                        placeholder="Ex. T-shirt"
                      />
                      <FieldError field={nameKey} errors={errors} />
                    </div>
                    <div className="order-field">
                      <label htmlFor={`product-${product._id}-type`}>Type</label>
                      <select
                        id={`product-${product._id}-type`}
                        value={product.type}
                        onChange={(event) => updateProduct(product._id, "type", event.target.value)}
                      >
                        <option value="autre">Autre</option>
                        <option value="vetement">Vêtement</option>
                        <option value="chaussure">Chaussure</option>
                      </select>
                    </div>
                    <div className="order-field">
                      <label htmlFor={quantityKey}>Quantité <span aria-hidden="true">*</span></label>
                      <input
                        id={quantityKey}
                        type="number"
                        min="1"
                        step="1"
                        value={product.quantite}
                        onChange={(event) => updateProduct(product._id, "quantite", event.target.value)}
                        required
                        aria-invalid={Boolean(errors[quantityKey])}
                        aria-describedby={describedBy(quantityKey, errors)}
                      />
                      <FieldError field={quantityKey} errors={errors} />
                    </div>
                    <div className="order-field">
                      <label htmlFor={priceKey}>Prix unitaire (DT) <span aria-hidden="true">*</span></label>
                      <input
                        id={priceKey}
                        type="number"
                        min="0"
                        step="0.1"
                        value={product.prix}
                        onChange={(event) => updateProduct(product._id, "prix", event.target.value)}
                        required
                        aria-invalid={Boolean(errors[priceKey])}
                        aria-describedby={describedBy(priceKey, errors)}
                        placeholder="0.00"
                      />
                      <FieldError field={priceKey} errors={errors} />
                    </div>
                    <div className="order-field">
                      <label htmlFor={`product-${product._id}-taille`}>Taille</label>
                      <select
                        id={`product-${product._id}-taille`}
                        value={product.taille}
                        onChange={(event) => updateProduct(product._id, "taille", event.target.value)}
                      >
                        {sizes.map((size) => <option key={size} value={size}>{size}</option>)}
                      </select>
                    </div>
                    <button
                      className="order-remove-product"
                      type="button"
                      onClick={() => removeProduct(product._id)}
                      disabled={products.length === 1}
                      aria-label={`Supprimer le produit ${index + 1}`}
                    >
                      <Trash2 aria-hidden="true" size={18} />
                    </button>
                  </fieldset>
                );
              })}
            </div>
            <div className="order-subtotal">
              <span>Sous-total produits</span>
              <strong>{productSubtotal.toFixed(2)} DT</strong>
            </div>
          </section>

          <section className="order-section" aria-labelledby="parcel-section-title">
            <h2 id="parcel-section-title">Informations sur le colis</h2>
            <div className="order-grid order-parcel-grid">
              <div className="order-field">
                <label htmlFor="poids">Poids (kg) <span aria-hidden="true">*</span></label>
                <input
                  id="poids"
                  name="poids"
                  type="number"
                  min="0.1"
                  step="0.1"
                  value={form.poids}
                  onChange={updateField}
                  required
                  aria-invalid={Boolean(errors.poids)}
                  aria-describedby={describedBy("poids", errors, "delivery-fee-help")}
                  placeholder="0.5"
                />
                <FieldError field="poids" errors={errors} />
              </div>
              <div className="order-field">
                <label htmlFor="delivery-fee">Frais de livraison</label>
                <output className="order-readonly-value" id="delivery-fee" htmlFor="poids">
                  <strong>{form.prix || "0.00"}</strong><span>DT</span>
                </output>
                <small id="delivery-fee-help">Calculés automatiquement selon le poids.</small>
              </div>
              <div className="order-field">
                <label htmlFor="parcel-status">Statut</label>
                <output className={`order-status order-status-${status.tone}`} id="parcel-status">
                  {status.label}
                </output>
                <small>Mis à jour par l'administration.</small>
              </div>
              <div className="order-field">
                <label htmlFor="longueur">Longueur (cm)</label>
                <input
                  id="longueur"
                  name="longueur"
                  type="number"
                  min="0.1"
                  step="0.1"
                  value={form.longueur}
                  onChange={updateField}
                  aria-invalid={Boolean(errors.longueur)}
                  aria-describedby={describedBy("longueur", errors)}
                  placeholder="40"
                />
                <FieldError field="longueur" errors={errors} />
              </div>
              <div className="order-field">
                <label htmlFor="largeur">Largeur (cm)</label>
                <input
                  id="largeur"
                  name="largeur"
                  type="number"
                  min="0.1"
                  step="0.1"
                  value={form.largeur}
                  onChange={updateField}
                  aria-invalid={Boolean(errors.largeur)}
                  aria-describedby={describedBy("largeur", errors)}
                  placeholder="30"
                />
                <FieldError field="largeur" errors={errors} />
              </div>
              <div className="order-field">
                <label htmlFor="hauteur">Hauteur (cm)</label>
                <input
                  id="hauteur"
                  name="hauteur"
                  type="number"
                  min="0.1"
                  step="0.1"
                  value={form.hauteur}
                  onChange={updateField}
                  aria-invalid={Boolean(errors.hauteur)}
                  aria-describedby={describedBy("hauteur", errors)}
                  placeholder="25"
                />
                <FieldError field="hauteur" errors={errors} />
              </div>
              <div className="order-field">
                <label htmlFor="priorite_colis">Priorité</label>
                <select id="priorite_colis" name="priorite_colis" value={form.priorite_colis} onChange={updateField}>
                  <option value="normal">Normale - livraison standard</option>
                  <option value="urgent">Urgente - traitement prioritaire</option>
                  <option value="sensible">Sensible - attention particulière</option>
                </select>
              </div>
              <fieldset className="order-choice-field order-open-field">
                <legend>Ouverture avant paiement</legend>
                <p id="open-parcel-help">Ce choix concerne uniquement ce colis.</p>
                <div className="order-choice-options">
                  <label className={form.ouvrir_colis === "non" ? "is-selected" : ""}>
                    <input
                      type="radio"
                      name="ouvrir_colis"
                      value="non"
                      checked={form.ouvrir_colis === "non"}
                      onChange={updateField}
                      aria-describedby="open-parcel-help"
                    />
                    <span><strong>Non</strong><small>Garder le colis ferme</small></span>
                  </label>
                  <label className={form.ouvrir_colis === "oui" ? "is-selected" : ""}>
                    <input
                      type="radio"
                      name="ouvrir_colis"
                      value="oui"
                      checked={form.ouvrir_colis === "oui"}
                      onChange={updateField}
                      aria-describedby="open-parcel-help"
                    />
                    <span><strong>Oui</strong><small>Autoriser l ouverture</small></span>
                  </label>
                </div>
              </fieldset>
              <div className="order-field order-sensitivity-field">
                <label htmlFor="sensibilite_colis">Consignes de manipulation <span className="order-optional">Optionnel</span></label>
                <textarea
                  id="sensibilite_colis"
                  name="sensibilite_colis"
                  value={form.sensibilite_colis}
                  onChange={updateField}
                  rows="3"
                  placeholder="Ex. Ne pas écraser, conserver à la verticale"
                />
              </div>
            </div>

            <div className="order-total-grid" aria-label="Récapitulatif du prix">
              <div><span>Produits</span><strong>{productSubtotal.toFixed(2)} DT</strong></div>
              <div><span>Livraison</span><strong>{deliveryFee.toFixed(2)} DT</strong></div>
              <div className="order-grand-total"><span>Total</span><strong>{grandTotal.toFixed(2)} DT</strong></div>
            </div>
          </section>

          <button className="order-submit" type="submit" disabled={loading}>
            {loading ? (
              "Enregistrement en cours..."
            ) : (
              <><Check aria-hidden="true" size={17} />{isEdit ? "Enregistrer les modifications" : "Ajouter la commande"}</>
            )}
          </button>
          <button className="order-cancel" type="button" onClick={() => navigate("/expediteur/dashboard")} disabled={loading}>
            Annuler
          </button>
        </form>
      </main>
    </div>
  );
}
