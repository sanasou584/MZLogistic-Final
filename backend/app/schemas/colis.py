from datetime import datetime
from typing import Any, Literal, Optional
from pydantic import BaseModel, Field
OpenColisType = Literal["oui", "non"]
PriorityType = Literal["normal", "sensible", "urgent"]

class ColisBase(BaseModel):
    adresse_livraison: str
    nom_destinataire: str
    genre_destinataire: Optional[str] = None
    telephone_destinataire: str
    email_destinataire: Optional[str] = None
    poids: float
    statut: Optional[str] = "en_attente"
    prix: float
    prix_free: Optional[float] = None
    produits: Optional[list[Any]] = None
    ouvrir_colis: OpenColisType = "non"
    sensibilite_colis: Optional[str] = None
    priorite_colis: PriorityType = "normal"
    zone: Optional[str] = None
    gouvernorat: Optional[str] = None
    delegation: Optional[str] = None
    localite: Optional[str] = None
    rue: Optional[str] = None
    destination_label: Optional[str] = None
    longueur: Optional[float] = None
    largeur: Optional[float] = None
    hauteur: Optional[float] = None

class ColisCreate(ColisBase):
    numero_suivi: Optional[str] = None
    depot_depart: Optional[str] = None
class ColisUpdate(BaseModel):
    adresse_livraison: Optional[str] = None
    nom_destinataire: Optional[str] = None
    genre_destinataire: Optional[str] = None
    telephone_destinataire: Optional[str] = None
    email_destinataire: Optional[str] = None
    poids: Optional[float] = None
    statut: Optional[str] = None
    prix: Optional[float] = None
    prix_free: Optional[float] = None
    produits: Optional[list[Any]] = None
    ouvrir_colis: Optional[OpenColisType] = None
    sensibilite_colis: Optional[str] = None
    priorite_colis: Optional[PriorityType] = None
    zone: Optional[str] = None
    gouvernorat: Optional[str] = None
    delegation: Optional[str] = None
    localite: Optional[str] = None
    rue: Optional[str] = None
    destination_label: Optional[str] = None
    depot_depart: Optional[str] = None
    longueur: Optional[float] = None
    largeur: Optional[float] = None
    hauteur: Optional[float] = None
class ColisHistoryEventResponse(BaseModel):
    id: int
    kind: str
    title: str
    note: Optional[str] = None
    date: datetime
    is_notification: bool = False
    is_read: bool = False
    expires_at: Optional[datetime] = None
    class Config: from_attributes = True
class ColisNotificationResponse(BaseModel):
    id: int
    colis_id: int
    numero_suivi: str
    nom_destinataire: str
    kind: str
    title: str
    note: Optional[str] = None
    date: datetime
    expires_at: Optional[datetime] = None
    is_read: bool = False
class ColisResponse(ColisBase):
    id: int
    numero_suivi: str
    barcode_value: Optional[str] = None
    shipper_id: int
    depot_depart: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    delivery_priority: int = 1
    tracking_stage: str = "pending_pickup"
    admin_note: Optional[str] = None
    admin_note_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    history: list[ColisHistoryEventResponse] = Field(default_factory=list)
    class Config: from_attributes = True
