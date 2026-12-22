from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from bankpulse.core.authorization import Access
from bankpulse.core.database import get_db
from bankpulse.role.role_model import RoleName

from .role_controller import RoleController
from .role_repository import RoleRepository
from .role_schema import RoleCreate, RoleRead

router = APIRouter(prefix="/roles", tags=["roles"])


@router.get("/", response_model=list[RoleRead])
def list_roles(access: Access, db: Annotated[Session, Depends(get_db)]):
    access.require(RoleName.ADMIN)
    controller = RoleController(RoleRepository(db))
    return controller.list_roles()


@router.get("/{role_id}", response_model=RoleRead)
def get_role(access: Access, role_id: int, db: Annotated[Session, Depends(get_db)]):
    access.require(RoleName.ADMIN)
    controller = RoleController(RoleRepository(db))
    return controller.get_role(role_id)


@router.post("/", response_model=RoleRead, status_code=201)
def create_role(
    access: Access, data: RoleCreate, db: Annotated[Session, Depends(get_db)]
):
    access.require(RoleName.ADMIN)
    controller = RoleController(RoleRepository(db))
    return controller.create_role(data)
