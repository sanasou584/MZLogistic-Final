from __future__ import annotations

from datetime import date
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from pydantic import BaseModel, Field, model_validator
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.core.email_service import send_courier_approved_email
from app.db.session import get_db
from app.models.user import User
from app.services.courier_leave_service import effective_courier_status

router = APIRouter()

CourierStatus = Literal["active", "temporary_leave", "contract_ended"]
DayOff = Literal[
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
]
Depot = Literal["kairouan", "sousse"]


class CourierApprovalRequest(BaseModel):
    assigned_region: str = Field(min_length=2, max_length=120)
    assigned_depot: Depot
    courier_status: CourierStatus = "active"
    day_off: DayOff
    contract_end_date: date

    @model_validator(mode="after")
    def validate_contract(self):
        if self.contract_end_date <= date.today():
            raise ValueError("La date de fin de contrat doit etre future")
        return self


class CourierUpdateRequest(BaseModel):
    assigned_region: str | None = Field(default=None, min_length=2, max_length=120)
    assigned_depot: Depot | None = None
    courier_status: CourierStatus | None = None
    day_off: DayOff | None = None
    contract_end_date: date | None = None

    @model_validator(mode="after")
    def validate_contract(self):
        if self.contract_end_date is not None and self.contract_end_date <= date.today():
            raise ValueError("La nouvelle date de fin de contrat doit etre future")
        return self



def _serialize(db: Session, user: User) -> dict:
    manual_status = user.courier_status or "active"
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "phone": user.phone,
        "is_approved": user.is_approved,
        "is_active": user.is_active,
        "assigned_region": user.assigned_region,
        "assigned_depot": user.assigned_depot,
        "courier_status": effective_courier_status(db, user),
        "manual_courier_status": manual_status,
        "day_off": user.day_off,
        "contract_end_date": user.contract_end_date,
        "created_at": user.created_at,
    }


def _get_courier(db: Session, courier_id: int) -> User:
    courier = (
        db.query(User)
        .filter(User.id == courier_id, User.role == "courier")
        .first()
    )
    if not courier:
        raise HTTPException(status_code=404, detail="Livreur introuvable")
    return courier


@router.get("/pending")
def pending_couriers(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    rows = (
        db.query(User)
        .filter(
            User.role == "courier",
            User.is_approved.is_(False),
            User.is_active.is_(True),
        )
        .order_by(User.created_at.desc())
        .all()
    )
    return [_serialize(db, row) for row in rows]


@router.get("/approved")
def approved_couriers(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    rows = (
        db.query(User)
        .filter(User.role == "courier", User.is_approved.is_(True))
        .order_by(User.created_at.desc())
        .all()
    )
    return [_serialize(db, row) for row in rows]


@router.post("/{courier_id}/approve")
def approve_courier(
    courier_id: int,
    payload: CourierApprovalRequest,
    tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    courier = _get_courier(db, courier_id)
    courier.is_approved = True
    courier.is_active = True
    courier.assigned_region = payload.assigned_region.strip()
    courier.assigned_depot = payload.assigned_depot
    courier.courier_status = payload.courier_status
    courier.day_off = payload.day_off
    courier.contract_end_date = payload.contract_end_date
    db.commit()
    db.refresh(courier)

    # L'approbation reste immediate. L'email est envoye en arriere-plan.
    tasks.add_task(send_courier_approved_email, courier.email, courier.name)
    return _serialize(db, courier)


@router.patch("/{courier_id}")
def update_courier(
    courier_id: int,
    payload: CourierUpdateRequest,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    courier = _get_courier(db, courier_id)
    if not courier.is_approved:
        raise HTTPException(status_code=400, detail="Le livreur doit d'abord etre approuve")

    fields = payload.model_fields_set
    if "assigned_region" in fields and payload.assigned_region is not None:
        courier.assigned_region = payload.assigned_region.strip()
    if "assigned_depot" in fields and payload.assigned_depot is not None:
        courier.assigned_depot = payload.assigned_depot
    if "day_off" in fields and payload.day_off is not None:
        courier.day_off = payload.day_off
    if "contract_end_date" in fields and payload.contract_end_date is not None:
        courier.contract_end_date = payload.contract_end_date
    if "courier_status" in fields and payload.courier_status is not None:
        if (
            payload.courier_status != "contract_ended"
            and courier.contract_end_date
            and courier.contract_end_date <= date.today()
            and "contract_end_date" not in fields
        ):
            raise HTTPException(
                status_code=400,
                detail="Ajoutez une nouvelle date de fin de contrat future pour reactiver ce livreur",
            )
        courier.courier_status = payload.courier_status
        courier.is_active = payload.courier_status != "contract_ended"

    db.commit()
    db.refresh(courier)
    return _serialize(db, courier)


@router.post("/{courier_id}/reject")
def reject_courier(
    courier_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    courier = _get_courier(db, courier_id)
    courier.is_approved = False
    courier.is_active = False
    db.commit()
    return {"ok": True, "message": "Demande livreur refusee"}


@router.delete("/{courier_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_courier(
    courier_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    courier = _get_courier(db, courier_id)
    db.delete(courier)
    db.commit()
