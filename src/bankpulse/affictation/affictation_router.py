from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from bankpulse.core.authorization import Access
from bankpulse.core.database import get_db
from bankpulse.role.role_model import RoleName

from .affictation_controller import AffectationController
from .affictation_repository import AffectationRepository
from .affictation_schema import AffectationRead, CreateAffectation, UpdateAffectation

router = APIRouter(prefix="/affectations", tags=["affectations"])


@router.get("/", response_model=list[AffectationRead])
def list_affectations(
    access: Access,
    db: Annotated[Session, Depends(get_db)],
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
):
    access.require(RoleName.ADMIN)
    controller = AffectationController(AffectationRepository(db))
    return controller.list_affectations(offset, limit)


@router.get("/{affectation_id}", response_model=AffectationRead)
def get_affectation(
    access: Access, affectation_id: int, db: Annotated[Session, Depends(get_db)]
):
    access.require(RoleName.ADMIN)
    controller = AffectationController(AffectationRepository(db))
    return controller.get_affectation(affectation_id)


@router.post("/", response_model=AffectationRead, status_code=201)
def create_affectation(
    access: Access, data: CreateAffectation, db: Annotated[Session, Depends(get_db)]
):
    access.require(RoleName.ADMIN)
    controller = AffectationController(AffectationRepository(db))
    return controller.create_affectation(data)


@router.patch("/{affectation_id}", response_model=AffectationRead)
def update_affectation(
    access: Access,
    affectation_id: int,
    data: UpdateAffectation,
    db: Annotated[Session, Depends(get_db)],
):
    access.require(RoleName.ADMIN)
    controller = AffectationController(AffectationRepository(db))
    return controller.update_affectation(affectation_id, data)
