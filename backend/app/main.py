from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.admin_colis import router as admin_colis_router
from app.api.routes.admin_courier_leaves import router as admin_courier_leaves_router
from app.api.routes.admin_couriers import router as admin_couriers_router
from app.api.routes.admin_shippers import router as admin_shippers_router
from app.api.routes.admin_stats import router as admin_stats_router
from app.api.routes.admin_tournees import router as admin_tournees_router
from app.api.routes.auth import router as auth_router
from app.api.routes.colis import router as colis_router
from app.api.routes.courier_leaves import router as courier_leaves_router
from app.api.routes.courier_tournees import router as courier_tournees_router
from app.api.routes.vehicles import router as vehicles_router
from app.core.config import settings
from app.core.security import hash_password
from app.db.base import Base
from app.db.migrations import ensure_user_courier_columns
from app.db.session import SessionLocal, engine
from app.models.colis import Colis  # noqa: F401
from app.models.colis_event import ColisEvent  # noqa: F401
from app.models.courier_leave import CourierLeaveRequest  # noqa: F401
from app.models.tournee import Tournee, TourneeColis  # noqa: F401
from app.models.user import User
from app.models.vehicle import Vehicle  # noqa: F401


def seed_admin():
    if not settings.SEED_ADMIN_ENABLED:
        return
    db = SessionLocal()
    try:
        email = settings.SEED_ADMIN_EMAIL.strip().lower()
        admin = db.query(User).filter(User.email == email).first()
        if not admin:
            db.add(
                User(
                    name=settings.SEED_ADMIN_NAME,
                    email=email,
                    phone=None,
                    password_hash=hash_password(settings.SEED_ADMIN_PASSWORD),
                    role="admin",
                    is_approved=True,
                    is_active=True,
                )
            )
            db.commit()
    finally:
        db.close()


@asynccontextmanager
async def lifespan(_app):
    Base.metadata.create_all(bind=engine)
    ensure_user_courier_columns(engine)
    seed_admin()
    yield


app = FastAPI(
    title="MZ Logistic - PostgreSQL et systeme expert IA symbolique",
    version="2.0.0-symbolic-expert",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL, "http://127.0.0.1:5173"],
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1):\d+",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(auth_router, prefix="/auth", tags=["Authentification"])
app.include_router(admin_shippers_router, prefix="/admin/shippers", tags=["Administration expediteurs"])
app.include_router(admin_couriers_router, prefix="/admin/couriers", tags=["Administration livreurs"])
app.include_router(colis_router)
app.include_router(admin_colis_router)
app.include_router(admin_stats_router, prefix="/admin/stats", tags=["Statistiques admin"])
app.include_router(vehicles_router)
app.include_router(courier_leaves_router)
app.include_router(courier_tournees_router)
app.include_router(admin_courier_leaves_router)
app.include_router(admin_tournees_router)


@app.get("/")
def root():
    return {
        "message": "API MZ Logistic operationnelle",
        "generation": "symbolic_expert_system_plus_ortools",
        "machine_learning": False,
    }


@app.get("/health")
def health():
    return {"status": "ok"}
