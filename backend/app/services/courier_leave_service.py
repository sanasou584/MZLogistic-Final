from datetime import date

from sqlalchemy.orm import Session

from app.models.courier_leave import CourierLeaveRequest
from app.models.user import User

WEEKDAY_VALUES = [
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
]


def has_active_approved_leave(
    db: Session,
    courier_id: int,
    *,
    on_date: date | None = None,
) -> bool:
    target = on_date or date.today()
    return (
        db.query(CourierLeaveRequest.id)
        .filter(
            CourierLeaveRequest.courier_id == courier_id,
            CourierLeaveRequest.status == "approved",
            CourierLeaveRequest.start_date <= target,
            CourierLeaveRequest.end_date >= target,
        )
        .first()
        is not None
    )


def effective_courier_status(db: Session, user: User) -> str:
    today = date.today()

    if user.contract_end_date and user.contract_end_date <= today:
        return "contract_ended"

    if has_active_approved_leave(db, user.id, on_date=today):
        return "temporary_leave"

    manual_status = user.courier_status or "active"
    if manual_status == "active" and user.day_off == WEEKDAY_VALUES[today.weekday()]:
        return "day_off"

    return manual_status
