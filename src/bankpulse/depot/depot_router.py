from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from bankpulse.core.database import get_db
from bankpulse.transaction.transaction_controller import TransactionController
from bankpulse.transaction.transaction_repository import TransactionRepository

from .depot_schema import CreateDepot, DepotRead

router = APIRouter(prefix="/depots", tags=["depots"])


@router.get("/", response_model=list[DepotRead])
def list_depots(
    db: Annotated[Session, Depends(get_db)],
    compte_id: int = Query(gt=0),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
):
    controller = TransactionController(TransactionRepository(db))
    return controller.list_depots(compte_id, offset, limit)


@router.get("/{transaction_id}", response_model=DepotRead)
def get_depot(transaction_id: int, db: Annotated[Session, Depends(get_db)]):
    controller = TransactionController(TransactionRepository(db))
    return controller.get_depot(transaction_id)


@router.post("/", response_model=DepotRead, status_code=201)
def create_depot(data: CreateDepot, db: Annotated[Session, Depends(get_db)]):
    controller = TransactionController(TransactionRepository(db))
    return controller.deposit(data)
