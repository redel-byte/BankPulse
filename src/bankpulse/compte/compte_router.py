from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from bankpulse.core.database import get_db

from .compte_controller import CompteController
from .compte_repository import CompteRepository
from .compte_schema import CompteRead, CompteStatusUpdate, CreateCompte

router = APIRouter(prefix="/comptes", tags=["comptes"])


@router.get("/", response_model=list[CompteRead])
def list_accounts(
    db: Annotated[Session, Depends(get_db)],
    user_id: int | None = Query(default=None, gt=0),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
):
    controller = CompteController(CompteRepository(db))
    return controller.list_accounts(user_id, offset, limit)


@router.get("/{compte_id}", response_model=CompteRead)
def get_account(compte_id: int, db: Annotated[Session, Depends(get_db)]):
    controller = CompteController(CompteRepository(db))
    return controller.get_account(compte_id)


@router.post("/", response_model=CompteRead, status_code=201)
def create_account(data: CreateCompte, db: Annotated[Session, Depends(get_db)]):
    controller = CompteController(CompteRepository(db))
    return controller.create_account(data)


@router.patch("/{compte_id}/status", response_model=CompteRead)
def change_status(
    compte_id: int,
    data: CompteStatusUpdate,
    db: Annotated[Session, Depends(get_db)],
):
    controller = CompteController(CompteRepository(db))
    return controller.change_status(compte_id, data)
