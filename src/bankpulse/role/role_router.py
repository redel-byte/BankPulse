from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from bankpulse.core.database import get_db

from .role_controller import RoleController
from .role_repository import RoleRepository
from .role_schema import RoleCreate, RoleRead

router = APIRouter(prefix="/roles", tags=["roles"])


@router.get("/", response_model=list[RoleRead])
def list_roles(db: Annotated[Session, Depends(get_db)]):
    controller = RoleController(RoleRepository(db))
    return controller.list_roles()


@router.get("/{role_id}", response_model=RoleRead)
def get_role(role_id: int, db: Annotated[Session, Depends(get_db)]):
    controller = RoleController(RoleRepository(db))
    return controller.get_role(role_id)


@router.post("/", response_model=RoleRead, status_code=201)
def create_role(data: RoleCreate, db: Annotated[Session, Depends(get_db)]):
    controller = RoleController(RoleRepository(db))
    return controller.create_role(data)
