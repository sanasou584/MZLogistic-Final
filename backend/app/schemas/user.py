from typing import Optional

from pydantic import BaseModel, EmailStr


class UserOut(BaseModel):
    id: int
    name: str
    email: EmailStr
    phone: Optional[str] = None
    phone2: Optional[str] = None
    address: Optional[str] = None
    gouvernorat: Optional[str] = None
    delegation: Optional[str] = None
    localite: Optional[str] = None
    gender: Optional[str] = None
    ouvrir_colis_par_defaut: Optional[str] = None
    role: str
    is_approved: bool
    is_active: bool

    class Config:
        from_attributes = True
