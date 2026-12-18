from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from bankpulse.core.database import get_db

from .transaction_controller import TransactionController
from .transaction_repository import TransactionRepository
from .transaction_schema import TransactionRead

router = APIRouter(prefix="/transactions", tags=["transactions"])


@router.get("/", response_model=list[TransactionRead])
def list_transactions(
    db: Annotated[Session, Depends(get_db)],
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
):
    controller = TransactionController(TransactionRepository(db))
    return controller.list_transactions(offset, limit)


@router.get("/{transaction_id}", response_model=TransactionRead)
def get_transaction(transaction_id: int, db: Annotated[Session, Depends(get_db)]):
    controller = TransactionController(TransactionRepository(db))
    return controller.get_transaction(transaction_id)
