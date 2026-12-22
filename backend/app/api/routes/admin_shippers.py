from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.orm import Session
from app.api.deps import require_admin
from app.core.email_service import send_shipper_approved_email
from app.db.session import get_db
from app.models.user import User
from app.schemas.user import UserOut
router = APIRouter()
@router.get("/pending", response_model=list[UserOut])
def pending(db: Session = Depends(get_db), _=Depends(require_admin)):
    return db.query(User).filter(User.role == "shipper", User.is_approved == False, User.is_active == True).order_by(User.id.desc()).all()
@router.get("/approved", response_model=list[UserOut])
def approved(db: Session = Depends(get_db), _=Depends(require_admin)):
    return db.query(User).filter(User.role == "shipper", User.is_approved == True, User.is_active == True).order_by(User.id.desc()).all()
@router.post("/{shipper_id}/approve")
def approve(shipper_id: int, tasks: BackgroundTasks, db: Session = Depends(get_db), _=Depends(require_admin)):
    user = db.query(User).filter(User.id == shipper_id, User.role == "shipper").first()
    if not user: raise HTTPException(404, "Expediteur introuvable")
    user.is_approved = True; db.commit(); db.refresh(user); tasks.add_task(send_shipper_approved_email, user.email, user.name)
    return {"message": "Approved"}
@router.delete("/{shipper_id}")
def reject(shipper_id: int, db: Session = Depends(get_db), _=Depends(require_admin)):
    user = db.query(User).filter(User.id == shipper_id, User.role == "shipper").first()
    if not user: raise HTTPException(404, "Expediteur introuvable")
    db.delete(user); db.commit(); return {"message": "Deleted"}
