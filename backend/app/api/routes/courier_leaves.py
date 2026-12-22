from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.api.deps import require_courier
from app.db.session import get_db
from app.models.courier_leave import CourierLeaveRequest
from app.models.user import User
from app.schemas.courier_leave import CourierLeaveCreate, CourierLeaveOut

router = APIRouter(prefix="/courier/leaves", tags=["Conges livreur"])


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
def list_my_leave_requests(
    db: Session = Depends(get_db),
    courier: User = Depends(require_courier),
):
    rows = (
        db.query(CourierLeaveRequest)
        .options(
            joinedload(CourierLeaveRequest.courier),
            joinedload(CourierLeaveRequest.reviewer),
        )
        .filter(CourierLeaveRequest.courier_id == courier.id)
        .order_by(CourierLeaveRequest.requested_at.desc(), CourierLeaveRequest.id.desc())
        .all()
    )
    return [_serialize(row) for row in rows]


@router.post("", response_model=CourierLeaveOut, status_code=status.HTTP_201_CREATED)
def create_leave_request(
    payload: CourierLeaveCreate,
    db: Session = Depends(get_db),
    courier: User = Depends(require_courier),
):
    if not courier.is_approved:
        raise HTTPException(status_code=403, detail="Compte livreur non approuve")

    if courier.contract_end_date and payload.end_date > courier.contract_end_date:
        raise HTTPException(
            status_code=422,
            detail="La demande ne peut pas depasser la date de fin du contrat",
        )

    pending = (
        db.query(CourierLeaveRequest.id)
        .filter(
            CourierLeaveRequest.courier_id == courier.id,
            CourierLeaveRequest.status == "pending",
        )
        .first()
    )
    if pending:
        raise HTTPException(
            status_code=409,
            detail="Une demande de conge est deja en attente de traitement",
        )

    overlapping = (
        db.query(CourierLeaveRequest.id)
        .filter(
            CourierLeaveRequest.courier_id == courier.id,
            CourierLeaveRequest.status.in_(["pending", "approved"]),
            CourierLeaveRequest.start_date <= payload.end_date,
            CourierLeaveRequest.end_date >= payload.start_date,
        )
        .first()
    )
    if overlapping:
        raise HTTPException(
            status_code=409,
            detail="Cette periode chevauche une autre demande de conge",
        )

    item = CourierLeaveRequest(
        courier_id=courier.id,
        start_date=payload.start_date,
        end_date=payload.end_date,
        description_conge=payload.description_conge.strip(),
        status="pending",
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return _serialize(item)
