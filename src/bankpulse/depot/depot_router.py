from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from bankpulse.core.authorization import Access
from bankpulse.core.database import get_db
from bankpulse.role.role_model import RoleName
from bankpulse.transaction.transaction_controller import TransactionController
from bankpulse.transaction.transaction_repository import TransactionRepository

from .depot_schema import CreateDepot, DepotRead

router = APIRouter(prefix="/depots", tags=["depots"])


@router.get("/", response_model=list[DepotRead])
def list_depots(
    access: Access,
    db: Annotated[Session, Depends(get_db)],
    compte_id: int = Query(gt=0),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
):
    access.check_account(compte_id)
    controller = TransactionController(TransactionRepository(db))
    return controller.list_depots(compte_id, offset, limit)


@router.get("/{transaction_id}", response_model=DepotRead)
def get_depot(
    access: Access, transaction_id: int, db: Annotated[Session, Depends(get_db)]
):
    access.check_transaction(transaction_id)
    controller = TransactionController(TransactionRepository(db))
    return controller.get_depot(transaction_id)


@router.post("/", response_model=DepotRead, status_code=201)
def create_depot(
    access: Access, data: CreateDepot, db: Annotated[Session, Depends(get_db)]
):
    access.require(RoleName.CLIENT)
    access.check_account(data.id_compte)
    controller = TransactionController(TransactionRepository(db))
    return controller.deposit(data)
