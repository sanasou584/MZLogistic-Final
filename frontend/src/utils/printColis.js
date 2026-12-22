import QRCode from "qrcode";

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function formatMoney(value) {
  const number = Number(value);
  return Number.isFinite(number) ? `${number.toFixed(2)} DT` : "-";
}

function formatDate(value) {
  if (!value) return "-";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "-" : date.toLocaleString("fr-TN");
}

function formatDimensions(colis) {
  const values = [colis?.longueur, colis?.largeur, colis?.hauteur].map(Number);
  if (values.some((value) => !Number.isFinite(value) || value <= 0)) return "Non definies";
  return `${values[0]} x ${values[1]} x ${values[2]} cm`;
}

function productRows(products) {
  if (!Array.isArray(products) || products.length === 0) {
    return '<tr><td colspan="5" class="empty">Aucun produit detaille</td></tr>';
  }

  return products
    .map((product, index) => {
      const quantity = Number(product?.quantite || 0);
      const unitPrice = Number(product?.prix || 0);
      const total = quantity * unitPrice;
      return `
        <tr>
          <td>${index + 1}</td>
          <td>${escapeHtml(product?.nom || "-")}</td>
          <td>${escapeHtml(product?.type || "-")} / ${escapeHtml(product?.taille || "-")}</td>
          <td>${escapeHtml(quantity || "-")}</td>
          <td>${escapeHtml(Number.isFinite(total) ? `${total.toFixed(2)} DT` : "-")}</td>
        </tr>
      `;
    })
    .join("");
}

export async function printColis(colis) {
  if (!colis) return;

  const popup = window.open("", "_blank", "width=980,height=900");
  if (!popup) {
    throw new Error("Autorisez les fenetres surgissantes pour imprimer le colis.");
  }

  popup.document.write("<p style='font-family:Arial;padding:24px'>Preparation du document...</p>");

  const trackingCode = colis.barcode_value || colis.numero_suivi || String(colis.id || "");
  let qrDataUrl = "";
  try {
    qrDataUrl = await QRCode.toDataURL(trackingCode, {
      width: 190,
      margin: 1,
      errorCorrectionLevel: "M",
    });
  } catch {
    qrDataUrl = "";
  }

  const decision = String(colis.admin_note || "").toLowerCase().includes("accept")
    ? "Accepte"
    : String(colis.admin_note || "").toLowerCase().includes("refus")
      ? "Refuse"
      : "En attente";

  const html = `
    <!doctype html>
    <html lang="fr">
      <head>
        <meta charset="utf-8" />
        <title>Colis ${escapeHtml(colis.numero_suivi || "")}</title>
        <style>
          * { box-sizing: border-box; }
          body { margin: 0; padding: 24px; font-family: Arial, sans-serif; color: #17233a; background: #fff; }
          .sheet { max-width: 820px; margin: 0 auto; border: 2px solid #1a2b4a; border-radius: 16px; overflow: hidden; }
          .header { display: flex; justify-content: space-between; gap: 20px; padding: 22px 24px; background: #1a2b4a; color: white; }
          .brand { font-size: 25px; font-weight: 900; }
          .subtitle { margin-top: 5px; color: #d8e2f4; font-size: 12px; }
          .tracking { text-align: right; }
          .tracking small { display: block; color: #f6c667; text-transform: uppercase; letter-spacing: 1px; }
          .tracking strong { display: block; margin-top: 6px; font-size: 20px; font-family: monospace; }
          .content { padding: 22px 24px 26px; }
          .top { display: grid; grid-template-columns: 1fr 190px; gap: 22px; align-items: start; }
          .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px 18px; }
          .field { padding: 10px 12px; border: 1px solid #dbe3ef; border-radius: 10px; background: #f8faff; }
          .field.full { grid-column: 1 / -1; }
          .field span { display: block; color: #68758a; font-size: 11px; text-transform: uppercase; letter-spacing: .5px; }
          .field strong { display: block; margin-top: 5px; font-size: 14px; line-height: 1.4; }
          .qr { text-align: center; border: 1px dashed #9aa8bb; border-radius: 12px; padding: 10px; }
          .qr img { width: 170px; height: 170px; }
          .qr div { font-family: monospace; font-weight: 800; margin-top: 4px; word-break: break-all; }
          h2 { margin: 24px 0 10px; font-size: 16px; }
          table { width: 100%; border-collapse: collapse; font-size: 12px; }
          th, td { border: 1px solid #d8e0eb; padding: 8px; text-align: left; }
          th { background: #eef3f9; }
          .empty { text-align: center; color: #68758a; }
          .footer { display: flex; justify-content: space-between; gap: 12px; margin-top: 22px; padding-top: 16px; border-top: 1px solid #d8e0eb; color: #68758a; font-size: 11px; }
          @media print {
            body { padding: 0; }
            .sheet { border-radius: 0; max-width: none; }
            @page { size: A4; margin: 10mm; }
          }
        </style>
      </head>
      <body>
        <section class="sheet">
          <header class="header">
            <div>
              <div class="brand">MZ Logistic</div>
              <div class="subtitle">Fiche d'expedition et etiquette colis</div>
            </div>
            <div class="tracking">
              <small>Numero de suivi</small>
              <strong>${escapeHtml(colis.numero_suivi || "-")}</strong>
            </div>
          </header>
          <main class="content">
            <div class="top">
              <div class="grid">
                <div class="field"><span>Destinataire</span><strong>${escapeHtml(colis.nom_destinataire || "-")}</strong></div>
                <div class="field"><span>Telephone</span><strong>${escapeHtml(colis.telephone_destinataire || "-")}</strong></div>
                <div class="field full"><span>Adresse de livraison</span><strong>${escapeHtml(colis.adresse_livraison || "-")}</strong></div>
                <div class="field"><span>Depot de depart</span><strong>${escapeHtml(colis.depot_depart || "Non defini")}</strong></div>
                <div class="field"><span>Decision admin</span><strong>${escapeHtml(decision)}</strong></div>
                <div class="field"><span>Statut</span><strong>${escapeHtml(colis.statut || "En attente")}</strong></div>
                <div class="field"><span>Priorite</span><strong>${escapeHtml(colis.priorite_colis || "normal")}</strong></div>
                <div class="field"><span>Poids</span><strong>${escapeHtml(colis.poids ?? "-")} kg</strong></div>
                <div class="field"><span>Dimensions</span><strong>${escapeHtml(formatDimensions(colis))}</strong></div>
                <div class="field"><span>Prix livraison</span><strong>${escapeHtml(formatMoney(colis.prix))}</strong></div>
                <div class="field"><span>Ouverture autorisee</span><strong>${escapeHtml(colis.ouvrir_colis || "non")}</strong></div>
                <div class="field full"><span>Sensibilite / Notes</span><strong>${escapeHtml(colis.sensibilite_colis || "Aucune")}</strong></div>
              </div>
              <div class="qr">
                ${qrDataUrl ? `<img src="${qrDataUrl}" alt="QR code colis" />` : "<p>QR indisponible</p>"}
                <div>${escapeHtml(trackingCode)}</div>
              </div>
            </div>

            <h2>Produits</h2>
            <table>
              <thead><tr><th>#</th><th>Designation</th><th>Type / Taille</th><th>Qte</th><th>Total</th></tr></thead>
              <tbody>${productRows(colis.produits)}</tbody>
            </table>

            <div class="footer">
              <span>Cree le ${escapeHtml(formatDate(colis.created_at))}</span>
              <span>Imprime le ${escapeHtml(new Date().toLocaleString("fr-TN"))}</span>
            </div>
          </main>
        </section>
      </body>
    </html>
  `;

  popup.onload = () => window.setTimeout(() => popup.print(), 250);
  popup.document.open();
  popup.document.write(html);
  popup.document.close();
  popup.focus();
}
