from datetime import datetime

from sqlalchemy import (
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.db.base import Base


class Tournee(Base):
    __tablename__ = "tournees"

    id = Column(Integer, primary_key=True, index=True)
    nom = Column(String(220), nullable=False)
    execution_date = Column(Date, nullable=False, index=True)
    start_hour = Column(Integer, nullable=False, default=8)
    depot_depart = Column(String(80), nullable=False, index=True)
    region = Column(String(120), nullable=False, index=True)
    status = Column(String(30), nullable=False, default="proposed", index=True)
    generated_by = Column(String(80), nullable=False, default="symbolic_expert_ortools")

    courier_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    vehicle_id = Column(Integer, ForeignKey("vehicles.id", ondelete="RESTRICT"), nullable=False)

    distance_km = Column(Float, nullable=False, default=0)
    total_weight_kg = Column(Float, nullable=False, default=0)
    total_volume_m3 = Column(Float, nullable=False, default=0)
    parcel_count = Column(Integer, nullable=False, default=0)
    heavy_parcel_count = Column(Integer, nullable=False, default=0)

    route_text = Column(Text, nullable=True)
    rejection_reason = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    accepted_at = Column(DateTime, nullable=True)
    rejected_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)

    courier = relationship("User", foreign_keys=[courier_id])
    vehicle = relationship("Vehicle", foreign_keys=[vehicle_id])
    stops = relationship(
        "TourneeColis",
        back_populates="tournee",
        cascade="all, delete-orphan",
        order_by="TourneeColis.ordre",
    )


class TourneeColis(Base):
    __tablename__ = "tournee_colis"
    __table_args__ = (
        UniqueConstraint("tournee_id", "colis_id", name="uq_tournee_colis"),
    )

    id = Column(Integer, primary_key=True, index=True)
    tournee_id = Column(Integer, ForeignKey("tournees.id", ondelete="CASCADE"), nullable=False, index=True)
    colis_id = Column(Integer, ForeignKey("colis.id", ondelete="RESTRICT"), nullable=False, index=True)
    ordre = Column(Integer, nullable=False)
    distance_depuis_precedent = Column(Float, nullable=False, default=0)

    tournee = relationship("Tournee", back_populates="stops")
    colis = relationship("Colis")
