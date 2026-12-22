from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field, model_validator

LeaveStatus = Literal["pending", "approved", "denied"]


class CourierLeaveCreate(BaseModel):
    start_date: date
    end_date: date
    description_conge: str = Field(min_length=3, max_length=500)

    @model_validator(mode="after")
    def validate_dates(self):
        if self.start_date < date.today():
            raise ValueError("La date de debut ne peut pas etre dans le passe")
        if self.end_date < self.start_date:
            raise ValueError("La date de fin doit etre superieure ou egale a la date de debut")
        return self


class CourierLeaveDeny(BaseModel):
    denial_reason: str = Field(min_length=3, max_length=500)


class CourierLeaveOut(BaseModel):
    id: int
    courier_id: int
    courier_name: str
    courier_email: str
    start_date: date
    end_date: date
    description_conge: str
    status: LeaveStatus
    denial_reason: str | None = None
    requested_at: datetime
    reviewed_at: datetime | None = None
    reviewed_by_id: int | None = None
    reviewer_name: str | None = None
    is_current: bool = False
