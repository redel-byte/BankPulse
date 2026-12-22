from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from bankpulse.core.authorization import Access
from bankpulse.core.database import get_db
from bankpulse.role.role_model import RoleName
from bankpulse.transaction.transaction_controller import TransactionController
from bankpulse.transaction.transaction_repository import TransactionRepository

from .retrait_schema import CreateRetrait, RetraitRead

router = APIRouter(prefix="/retraits", tags=["retraits"])


@router.get("/", response_model=list[RetraitRead])
def list_retraits(
    access: Access,
    db: Annotated[Session, Depends(get_db)],
    compte_id: int = Query(gt=0),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
):
    access.check_account(compte_id)
    controller = TransactionController(TransactionRepository(db))
    return controller.list_retraits(compte_id, offset, limit)


@router.get("/{transaction_id}", response_model=RetraitRead)
def get_retrait(
    access: Access, transaction_id: int, db: Annotated[Session, Depends(get_db)]
):
    access.check_transaction(transaction_id)
    controller = TransactionController(TransactionRepository(db))
    return controller.get_retrait(transaction_id)


@router.post("/", response_model=RetraitRead, status_code=201)
def create_retrait(
    access: Access, data: CreateRetrait, db: Annotated[Session, Depends(get_db)]
):
    access.require(RoleName.CLIENT)
    access.check_account(data.idcompte)
    controller = TransactionController(TransactionRepository(db))
    return controller.withdraw(data)
