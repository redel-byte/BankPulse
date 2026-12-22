from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from bankpulse.core.authorization import Access
from bankpulse.core.database import get_db
from bankpulse.role.role_model import RoleName

from .virement_controller import VirementController
from .virement_repository import VirementRepository
from .virement_schema import CreateVirement, VirementRead

router = APIRouter(prefix="/virements", tags=["virements"])


@router.get("/", response_model=list[VirementRead])
def list_virements(
    access: Access,
    db: Annotated[Session, Depends(get_db)],
    compte_id: int = Query(gt=0),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
):
    access.check_account(compte_id)
    controller = VirementController(VirementRepository(db))
    return controller.list_virements(compte_id, offset, limit)


@router.get("/{transaction_id}", response_model=VirementRead)
def get_virement(
    access: Access, transaction_id: int, db: Annotated[Session, Depends(get_db)]
):
    access.check_transaction(transaction_id)
    controller = VirementController(VirementRepository(db))
    return controller.get_virement(transaction_id)


@router.post("/", response_model=VirementRead, status_code=201)
def create_virement(
    access: Access, data: CreateVirement, db: Annotated[Session, Depends(get_db)]
):
    access.require(RoleName.CLIENT)
    access.check_account(data.idcomptesource)
    access.check_account(data.idcompte_destination)
    controller = VirementController(VirementRepository(db))
    return controller.transfer(data)
