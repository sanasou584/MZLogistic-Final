export function normalizeHistoryText(value) {
  return String(value || "")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .trim()
    .toLowerCase();
}

const HISTORY_ACTION_PRIORITY = Object.freeze({
  created: 10,
  approved: 20,
  rejected: 20,
  pickup: 30,
  warehouse_in: 40,
  warehouse_out: 50,
  courier_call: 60,
  delivery_issue: 70,
  pending: 80,
  return_pending: 90,
  delivered: 100,
  returned: 110,
  cancelled: 120,
  neutral: 130,
});

export function getHistoryEventTimestamp(event) {
  const value =
    event?.date ||
    event?.event_at ||
    event?.created_at ||
    event?.updated_at;

  if (!value) return Number.POSITIVE_INFINITY;

  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? Number.POSITIVE_INFINITY : date.getTime();
}

export function inferHistoryActionKey(event) {
  const kind = normalizeHistoryText(event?.kind);
  const title = normalizeHistoryText(event?.title);
  const note = normalizeHistoryText(event?.note);
  const status = normalizeHistoryText(event?.status || event?.statut);
  const stage = normalizeHistoryText(event?.tracking_stage);
  const text = [kind, title, note, status, stage].filter(Boolean).join(" ");

  if (!text) return "neutral";

  if (
    kind === "created" ||
    title.includes("demande d'enlevement") ||
    title.includes("colis ajoute") ||
    title.includes("creation")
  ) {
    return "created";
  }

  if (
    kind === "approved" ||
    title.includes("validation admin") ||
    title.includes("demande validee")
  ) {
    return "approved";
  }

  if (
    kind === "rejected" ||
    title.includes("refus admin") ||
    title.includes("demande refusee")
  ) {
    return "rejected";
  }

  if (
    kind === "return_pending" ||
    title.includes("retour expediteur a confirmer") ||
    title.includes("depot retour expediteur") ||
    note.includes("depose au depot pour retour expediteur")
  ) {
    return "return_pending";
  }

  if (
    kind === "returned" ||
    title.includes("retour expediteur") ||
    note.includes("remis a l expediteur")
  ) {
    return "returned";
  }

  if (
    kind === "delivery_issue" ||
    kind === "rescheduled" ||
    title.includes("livraison reportee") ||
    title.includes("a relivrer") ||
    note.includes("nouvelle tentative")
  ) {
    return "delivery_issue";
  }

  if (
    kind === "delivered" ||
    title.includes("colis arrive a destination") ||
    title === "livraison" ||
    note.includes("livraison a ete confirmee")
  ) {
    return "delivered";
  }

  if (
    kind === "pickup" ||
    kind === "picked_up" ||
    title.includes("enlevement") ||
    title.includes("prise en charge") ||
    note.includes("pris en charge") ||
    note.includes("recupere chez l expediteur")
  ) {
    return "pickup";
  }

  if (
    kind === "warehouse_out" ||
    title.includes("sorti du depot") ||
    note.includes("quitte le depot")
  ) {
    return "warehouse_out";
  }

  if (
    kind === "warehouse_in" ||
    title.includes("depose au depot") ||
    title.includes("statut: depot") ||
    title.includes("statut actuel: depot") ||
    note.includes("arrive au depot")
  ) {
    return "warehouse_in";
  }

  if (
    kind === "courier_call" ||
    title.includes("appel destinataire") ||
    note.includes("ouvert un appel")
  ) {
    return "courier_call";
  }

  if (
    kind === "pending" ||
    title.includes("statut actuel: en attente") ||
    title.includes("statut: en attente") ||
    note.includes("remis en attente")
  ) {
    return "pending";
  }

  if (kind === "cancelled" || title.includes("annule")) {
    return "cancelled";
  }

  return kind || "neutral";
}

export function sortHistoryEventsByAction(events = []) {
  return [...events].sort((left, right) => {
    const leftKey = inferHistoryActionKey(left);
    const rightKey = inferHistoryActionKey(right);
    const leftPriority =
      HISTORY_ACTION_PRIORITY[leftKey] ?? HISTORY_ACTION_PRIORITY.neutral;
    const rightPriority =
      HISTORY_ACTION_PRIORITY[rightKey] ?? HISTORY_ACTION_PRIORITY.neutral;

    if (leftPriority !== rightPriority) {
      return leftPriority - rightPriority;
    }

    const leftTime = getHistoryEventTimestamp(left);
    const rightTime = getHistoryEventTimestamp(right);

    if (leftTime !== rightTime) {
      return leftTime - rightTime;
    }

    return String(left?.id || "").localeCompare(String(right?.id || ""));
  });
}

export function getLatestHistoryEvent(events = []) {
  let latestEvent = null;
  let latestTime = Number.NEGATIVE_INFINITY;

  events.forEach((event) => {
    const eventTime = getHistoryEventTimestamp(event);
    if (eventTime > latestTime && Number.isFinite(eventTime)) {
      latestTime = eventTime;
      latestEvent = event;
    }
  });

  return latestEvent;
}

export function isPickupHistoryEvent(event) {
  const kind = normalizeHistoryText(event?.kind || event?.status || event?.statut);
  const title = normalizeHistoryText(event?.title);

  return (
    kind === "pickup" ||
    kind === "picked_up" ||
    title.includes("colis recupere chez l expediteur") ||
    title.includes("pris chez expediteur") ||
    title.includes("recupere chez expediteur") ||
    title.includes("en cours d enlevement")
  );
}

function isWarehouseInEvent(event) {
  const kind = normalizeHistoryText(event?.kind || event?.status || event?.statut);
  const title = normalizeHistoryText(event?.title);

  return (
    kind === "warehouse_in" ||
    title.includes("colis depose au depot") ||
    title.includes("entree depot") ||
    title.includes("recevoir au depot")
  );
}

function isWarehouseOutEvent(event) {
  const kind = normalizeHistoryText(event?.kind || event?.status || event?.statut);
  const title = normalizeHistoryText(event?.title);

  return (
    kind === "warehouse_out" ||
    title.includes("colis sorti du depot") ||
    title.includes("sortie depot")
  );
}

function stripCourierNameFromNote(note) {
  return String(note || "").replace(/\s+par\s+Livreur\b[^.]*(?=\.)/gi, "");
}

export function sanitizeHistoryEvent(event) {
  if (!event || isPickupHistoryEvent(event)) return null;

  if (isWarehouseInEvent(event)) {
    return {
      ...event,
      title: "Colis depose au depot",
      note: "Le colis est arrive au depot.",
    };
  }

  if (isWarehouseOutEvent(event)) {
    return {
      ...event,
      title: "Colis sorti du depot",
      note: "Le colis a quitte le depot pour la livraison.",
    };
  }

  return {
    ...event,
    note: stripCourierNameFromNote(event.note),
  };
}
