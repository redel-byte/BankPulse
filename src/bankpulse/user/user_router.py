from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from bankpulse.core.database import get_db
from bankpulse.core.exceptions import (
    ConflictError,
    InvalidReferenceError,
    NotFoundError,
)

from .user_controller import UserController
from .user_repository import UserRepository
from .user_schema import CreateUser, UpdateUser, UserRead, UserStatusUpdate

router = APIRouter(prefix="/users")


@router.get("/", response_model=list[UserRead])
def list_users(
    db: Annotated[Session, Depends(get_db)],
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
) -> list[UserRead]:
    repo = UserRepository(db=db)
    controller = UserController(repo=repo)
    return controller.list_users(offset=offset, limit=limit)


@router.get("/{user_id}", response_model=UserRead)
def get_user(user_id: int, db: Annotated[Session, Depends(get_db)]) -> UserRead:
    repo = UserRepository(db=db)
    controller = UserController(repo=repo)
    try:
        return controller.get_user(user_id=user_id)
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.post("/", response_model=UserRead, status_code=201)
def create_user(data: CreateUser, db: Annotated[Session, Depends(get_db)]) -> UserRead:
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
    user_id: int,
    data: UserStatusUpdate,
    db: Annotated[Session, Depends(get_db)],
) -> UserRead:
    repo = UserRepository(db=db)
    controller = UserController(repo=repo)
    try:
        return controller.change_status(user_id=user_id, data=data)
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.patch("/{user_id}", response_model=UserRead)
def update_user(
    user_id: int, data: UpdateUser, db: Annotated[Session, Depends(get_db)]
) -> UserRead:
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
