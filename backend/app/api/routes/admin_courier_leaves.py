from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.api.deps import require_admin
from app.db.session import get_db
from app.models.courier_leave import CourierLeaveRequest
from app.models.user import User
from app.schemas.courier_leave import CourierLeaveDeny, CourierLeaveOut

router = APIRouter(prefix="/admin/courier-leaves", tags=["Administration conges livreurs"])


def _get_request(db: Session, request_id: int) -> CourierLeaveRequest:
    item = (
        db.query(CourierLeaveRequest)
        .options(
            joinedload(CourierLeaveRequest.courier),
            joinedload(CourierLeaveRequest.reviewer),
        )
        .filter(CourierLeaveRequest.id == request_id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=404, detail="Demande de conge introuvable")
    return item


def _serialize(item: CourierLeaveRequest) -> dict:
    today = date.today()
    return {
        "id": item.id,
        "courier_id": item.courier_id,
        "courier_name": item.courier.name if item.courier else "Livreur",
        "courier_email": item.courier.email if item.courier else "",
        "start_date": item.start_date,
        "end_date": item.end_date,
        "description_conge": item.description_conge,
        "status": item.status,
        "denial_reason": item.denial_reason,
        "requested_at": item.requested_at,
        "reviewed_at": item.reviewed_at,
        "reviewed_by_id": item.reviewed_by_id,
        "reviewer_name": item.reviewer.name if item.reviewer else None,
        "is_current": (
            item.status == "approved"
            and item.start_date <= today <= item.end_date
        ),
    }


@router.get("", response_model=list[CourierLeaveOut])
def list_leave_requests(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    rows = (
        db.query(CourierLeaveRequest)
        .options(
            joinedload(CourierLeaveRequest.courier),
            joinedload(CourierLeaveRequest.reviewer),
        )
        .order_by(CourierLeaveRequest.requested_at.desc(), CourierLeaveRequest.id.desc())
        .all()
    )
    return [_serialize(row) for row in rows]


@router.post("/{request_id}/approve", response_model=CourierLeaveOut)
def approve_leave_request(
    request_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    item = _get_request(db, request_id)
    if item.status != "pending":
        raise HTTPException(status_code=400, detail="Cette demande a deja ete traitee")
    if not item.courier or not item.courier.is_approved or not item.courier.is_active:
        raise HTTPException(status_code=400, detail="Le compte livreur n'est pas disponible")
    if item.courier.contract_end_date and item.end_date > item.courier.contract_end_date:
        raise HTTPException(
            status_code=400,
            detail="Le conge depasse la date de fin du contrat du livreur",
        )

    overlapping = (
        db.query(CourierLeaveRequest.id)
        .filter(
            CourierLeaveRequest.id != item.id,
            CourierLeaveRequest.courier_id == item.courier_id,
            CourierLeaveRequest.status == "approved",
            CourierLeaveRequest.start_date <= item.end_date,
            CourierLeaveRequest.end_date >= item.start_date,
        )
        .first()
    )
    if overlapping:
        raise HTTPException(
            status_code=409,
            detail="Cette periode chevauche un conge deja approuve",
        )

    item.status = "approved"
    item.denial_reason = None
    item.reviewed_at = datetime.utcnow()
    item.reviewed_by_id = admin.id
    db.commit()
    db.refresh(item)
    return _serialize(item)


@router.post("/{request_id}/deny", response_model=CourierLeaveOut)
def deny_leave_request(
    request_id: int,
    payload: CourierLeaveDeny,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    item = _get_request(db, request_id)
    if item.status != "pending":
        raise HTTPException(status_code=400, detail="Cette demande a deja ete traitee")

    item.status = "denied"
    item.denial_reason = payload.denial_reason.strip()
    item.reviewed_at = datetime.utcnow()
    item.reviewed_by_id = admin.id
    db.commit()
    db.refresh(item)
    return _serialize(item)
