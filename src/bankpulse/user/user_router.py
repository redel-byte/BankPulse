from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from bankpulse.core.authorization import Access
from bankpulse.core.database import get_db
from bankpulse.core.exceptions import (
    ConflictError,
    InvalidReferenceError,
    NotFoundError,
)
from bankpulse.core.rbac import require_roles
from bankpulse.role.role_model import RoleName

from .user_controller import UserController
from .user_repository import UserRepository
from .user_schema import CreateUser, UpdateUser, UserRead, UserStatusUpdate

router = APIRouter(prefix="/users")


@router.get("/", response_model=list[UserRead])
def list_users(
    access: Access,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
) -> list[UserRead]:
    return [UserRead.model_validate(user) for user in access.list_users(offset, limit)]


@router.get("/{user_id}", response_model=UserRead)
def get_user(
    access: Access, user_id: int, db: Annotated[Session, Depends(get_db)]
) -> UserRead:
    access.check_user(user_id)
    repo = UserRepository(db=db)
    controller = UserController(repo=repo)
    try:
        return controller.get_user(user_id=user_id)
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.post(
    "/",
    response_model=UserRead,
    status_code=201,
    dependencies=[Depends(require_roles((RoleName.GESTIONNAIRE, RoleName.ADMIN)))],
)
def create_user(
    access: Access, data: CreateUser, db: Annotated[Session, Depends(get_db)]
) -> UserRead:
    access.check_creation_role(data.id_role)
    repo = UserRepository(db=db)
    controller = UserController(repo=repo)
    try:
        return controller.create_user(data=data)
    except ConflictError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except InvalidReferenceError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except IntegrityError as error:
        raise HTTPException(
            status_code=409, detail="User data conflicts with existing records"
        ) from error


@router.patch("/{user_id}/status", response_model=UserRead)
def change_status(
    access: Access,
    user_id: int,
    data: UserStatusUpdate,
    db: Annotated[Session, Depends(get_db)],
) -> UserRead:
    access.require(RoleName.ADMIN)
    repo = UserRepository(db=db)
    controller = UserController(repo=repo)
    try:
        return controller.change_status(user_id=user_id, data=data)
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.patch("/{user_id}", response_model=UserRead)
def update_user(
    access: Access,
    user_id: int,
    data: UpdateUser,
    db: Annotated[Session, Depends(get_db)],
) -> UserRead:
    access.require(RoleName.GESTIONNAIRE)
    access.check_user(user_id)
    repo = UserRepository(db=db)
    controller = UserController(repo=repo)
    try:
        return controller.update_user(user_id=user_id, data=data)
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ConflictError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except IntegrityError as error:
        raise HTTPException(
            status_code=409, detail="User data conflicts with existing records"
        ) from error
