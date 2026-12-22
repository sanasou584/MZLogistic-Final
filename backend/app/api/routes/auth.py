import re

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.email_service import (
    EmailDeliveryError,
    otp_storage,
    send_password_reset_otp,
    verify_otp,
)
from app.core.security import create_access_token, hash_password, verify_password
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import (
    CourierRegisterRequest,
    ForgotPasswordRequest,
    LoginRequest,
    RegisterRequest,
    ResetPasswordRequest,
    TokenResponse,
    UpdateProfileRequest,
    VerifyOTPRequest,
)
from app.services.tunisia_locations import is_canonical_location
from app.services.courier_leave_service import effective_courier_status

router = APIRouter()


def _clean_phone(phone: str | None) -> str | None:
    if phone is None:
        return None
    value = re.sub(r"\s+", "", phone or "").strip()
    return value or None


def _validate_tn_phone(clean_phone: str | None, *, required: bool = True):
    if not clean_phone:
        if required:
            raise HTTPException(
                status_code=422,
                detail="Format telephone invalide. Exemple: +21612345678",
            )
        return

    if not re.fullmatch(r"\+216\d{8}", clean_phone):
        raise HTTPException(
            status_code=422,
            detail="Format telephone invalide. Exemple: +21612345678",
        )


def _validate_password(password: str | None):
    if not password:
        raise HTTPException(status_code=422, detail="Le mot de passe est requis")
    if len(password) < 8:
        raise HTTPException(
            status_code=422,
            detail="Le mot de passe doit contenir au moins 8 caracteres",
        )
    if len(password) > 50:
        raise HTTPException(
            status_code=422,
            detail="Le mot de passe ne doit pas depasser 50 caracteres",
        )


def _ensure_unique_identity(db: Session, *, email: str, phone: str | None):
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=400, detail="Email deja utilise")
    if phone and db.query(User).filter(User.phone == phone).first():
        raise HTTPException(status_code=400, detail="Telephone deja utilise")


def _save_user(db: Session, user: User) -> User:
    try:
        db.add(user)
        db.commit()
        db.refresh(user)
        return user
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail="Email ou telephone deja utilise",
        )
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Erreur serveur: {exc}")


def _create_shipper(db: Session, payload: RegisterRequest) -> User:
    clean_phone = _clean_phone(payload.phone)
    clean_phone2 = _clean_phone(payload.phone2)
    _validate_password(payload.password)
    _validate_tn_phone(clean_phone, required=True)
    _validate_tn_phone(clean_phone2, required=False)

    gouvernorat = payload.gouvernorat.strip()
    delegation = payload.delegation.strip()
    localite = payload.localite.strip()
    address = payload.address.strip()
    email = payload.email.lower()

    if not is_canonical_location(gouvernorat, delegation, localite):
        raise HTTPException(
            status_code=422,
            detail="Choisissez un gouvernorat, une delegation et une localite valides",
        )
    if clean_phone2 and clean_phone2 == clean_phone:
        raise HTTPException(
            status_code=400,
            detail="Le deuxieme telephone doit etre different du premier",
        )

    _ensure_unique_identity(db, email=email, phone=clean_phone)
    return _save_user(
        db,
        User(
            name=payload.full_name.strip(),
            email=email,
            phone=clean_phone,
            phone2=clean_phone2,
            password_hash=hash_password(payload.password),
            address=", ".join([address, localite, delegation, gouvernorat, "Tunisie"]),
            gouvernorat=gouvernorat,
            delegation=delegation,
            localite=localite,
            gender=None,
            ouvrir_colis_par_defaut="non",
            role="shipper",
            is_approved=False,
            is_active=True,
        ),
    )


def _create_courier(db: Session, payload: CourierRegisterRequest) -> User:
    clean_phone = _clean_phone(payload.phone)
    email = payload.email.lower()
    _validate_password(payload.password)
    _validate_tn_phone(clean_phone, required=True)
    _ensure_unique_identity(db, email=email, phone=clean_phone)

    return _save_user(
        db,
        User(
            name=payload.full_name.strip(),
            email=email,
            phone=clean_phone,
            password_hash=hash_password(payload.password),
            role="courier",
            is_approved=False,
            is_active=True,
            courier_status="active",
        ),
    )


def _login_for_role(db: Session, payload: LoginRequest, role: str) -> User:
    user = (
        db.query(User)
        .filter(User.email == payload.email.lower(), User.role == role)
        .first()
    )
    if not user or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Email ou mot de passe invalide")
    if role in {"shipper", "courier"} and not user.is_approved:
        raise HTTPException(status_code=403, detail="Compte en attente de confirmation admin")
    return user


def _token(user: User) -> dict:
    return {
        "access_token": create_access_token({"sub": str(user.id), "role": user.role}),
        "token_type": "bearer",
    }


def _serialize_user(user: User, db: Session | None = None) -> dict:
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "phone": user.phone,
        "phone2": user.phone2,
        "address": user.address,
        "gouvernorat": user.gouvernorat,
        "delegation": user.delegation,
        "localite": user.localite,
        "gender": user.gender,
        "ouvrir_colis_par_defaut": user.ouvrir_colis_par_defaut,
        "role": user.role,
        "is_approved": user.is_approved,
        "is_active": user.is_active,
        "assigned_region": user.assigned_region,
        "assigned_depot": user.assigned_depot,
        "courier_status": (
            effective_courier_status(db, user)
            if db is not None and user.role == "courier"
            else user.courier_status
        ),
        "day_off": user.day_off,
        "contract_end_date": user.contract_end_date,
    }


@router.post("/login", response_model=TokenResponse)
def admin_login(payload: LoginRequest, db: Session = Depends(get_db)):
    return _token(_login_for_role(db, payload, "admin"))


@router.post("/shipper/register", status_code=201)
def register_shipper(payload: RegisterRequest, db: Session = Depends(get_db)):
    _create_shipper(db, payload)
    return {"ok": True, "message": "Inscription recue. En attente de confirmation admin."}


@router.post("/shipper/login", response_model=TokenResponse)
def shipper_login(payload: LoginRequest, db: Session = Depends(get_db)):
    return _token(_login_for_role(db, payload, "shipper"))


@router.post("/courier/register", status_code=201)
def courier_register(payload: CourierRegisterRequest, db: Session = Depends(get_db)):
    _create_courier(db, payload)
    return {
        "ok": True,
        "message": "Inscription livreur recue. En attente de confirmation admin.",
    }


@router.post("/courier/login", response_model=TokenResponse)
def courier_login(payload: LoginRequest, db: Session = Depends(get_db)):
    return _token(_login_for_role(db, payload, "courier"))


@router.post("/forgot-password")
def forgot(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    email = payload.email.lower()
    user = db.query(User).filter(User.email == email).first()
    if not user:
        return {"message": "Si cet email existe, un code a ete envoye"}

    try:
        send_password_reset_otp(email)
    except EmailDeliveryError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return {"message": "Un code OTP a ete envoye par email. Il est valable 10 minutes."}


@router.post("/verify-otp")
def verify(payload: VerifyOTPRequest):
    if not verify_otp(payload.email.lower(), payload.otp_code):
        raise HTTPException(status_code=400, detail="Code OTP invalide ou expire")
    return {"message": "Code OTP verifie avec succes"}


@router.post("/reset-password")
def reset(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    email = payload.email.lower()
    if not verify_otp(email, payload.otp_code):
        raise HTTPException(status_code=400, detail="Code OTP invalide ou expire")
    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(status_code=404, detail="Utilisateur non trouve")
    _validate_password(payload.new_password)
    user.password_hash = hash_password(payload.new_password)
    db.commit()
    otp_storage.pop(email, None)
    return {"message": "Mot de passe reinitialise avec succes"}


@router.get("/me")
def me(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return _serialize_user(user, db)


@router.patch("/me")
def update_me(
    payload: UpdateProfileRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    data = payload.model_dump(exclude_unset=True)

    if "full_name" in data:
        user.name = data.pop("full_name").strip()

    if "email" in data and data["email"]:
        email = data.pop("email").lower()
        existing = db.query(User).filter(User.email == email, User.id != user.id).first()
        if existing:
            raise HTTPException(status_code=400, detail="Email deja utilise")
        user.email = email

    if "phone" in data:
        clean_phone = _clean_phone(data.pop("phone"))
        _validate_tn_phone(clean_phone, required=True)
        existing = db.query(User).filter(User.phone == clean_phone, User.id != user.id).first()
        if existing:
            raise HTTPException(status_code=400, detail="Telephone deja utilise")
        user.phone = clean_phone

    if "phone2" in data:
        clean_phone2 = _clean_phone(data.pop("phone2"))
        _validate_tn_phone(clean_phone2, required=False)
        if clean_phone2 and clean_phone2 == user.phone:
            raise HTTPException(
                status_code=400,
                detail="Le deuxieme telephone doit etre different du premier",
            )
        user.phone2 = clean_phone2

    for key, value in data.items():
        setattr(user, key, value)

    db.commit()
    db.refresh(user)
    return _serialize_user(user, db)
