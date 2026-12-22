from sqlalchemy import Column, Date, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import relationship

from app.db.base import Base


class CourierLeaveRequest(Base):
    __tablename__ = "courier_leave_requests"

    id = Column(Integer, primary_key=True, index=True)
    courier_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    start_date = Column(Date, nullable=False, index=True)
    end_date = Column(Date, nullable=False, index=True)
    description_conge = Column(Text, nullable=False)
    status = Column(String(20), nullable=False, default="pending", index=True)
    denial_reason = Column(Text, nullable=True)
    requested_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    reviewed_by_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    courier = relationship(
        "User",
        foreign_keys=[courier_id],
        back_populates="leave_requests",
    )
    reviewer = relationship(
        "User",
        foreign_keys=[reviewed_by_id],
        back_populates="reviewed_leave_requests",
    )
