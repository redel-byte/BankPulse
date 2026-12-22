from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from bankpulse.core.authorization import Access
from bankpulse.core.database import get_db
from bankpulse.role.role_model import RoleName

from .compte_controller import CompteController
from .compte_repository import CompteRepository
from .compte_schema import CompteRead, CompteStatusUpdate, CreateCompte

router = APIRouter(prefix="/comptes", tags=["comptes"])


@router.get("/", response_model=list[CompteRead])
def list_accounts(
    access: Access,
    user_id: int | None = Query(default=None, gt=0),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
):
    return access.list_accounts(user_id, offset, limit)


@router.get("/{compte_id}", response_model=CompteRead)
def get_account(
    access: Access, compte_id: int, db: Annotated[Session, Depends(get_db)]
):
    access.check_account(compte_id)
    controller = CompteController(CompteRepository(db))
    return controller.get_account(compte_id)


@router.post("/", response_model=CompteRead, status_code=201)
def create_account(
    access: Access, data: CreateCompte, db: Annotated[Session, Depends(get_db)]
):
    access.require(RoleName.GESTIONNAIRE)
    access.check_user(data.iduser)
    controller = CompteController(CompteRepository(db))
    return controller.create_account(data)


@router.patch("/{compte_id}/status", response_model=CompteRead)
def change_status(
    access: Access,
    compte_id: int,
    data: CompteStatusUpdate,
    db: Annotated[Session, Depends(get_db)],
):
    access.require(RoleName.GESTIONNAIRE)
    access.check_account(compte_id)
    controller = CompteController(CompteRepository(db))
    return controller.change_status(compte_id, data)
