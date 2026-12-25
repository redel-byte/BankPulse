import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

from bankpulse.affictation.affictation_router import router as affectation_router
from bankpulse.assistente.assistant_router import router as assistant_router
from bankpulse.auth.auth_router import router as auth_router
from bankpulse.compte.compte_router import router as compte_router
from bankpulse.core.config import settings
from bankpulse.core.exceptions import (
    ConflictError,
    InvalidReferenceError,
    NotFoundError,
)
from bankpulse.core.logging import AppLogger
from bankpulse.depot.depot_router import router as depot_router
from bankpulse.retrait.retrait_router import router as retrait_router
from bankpulse.role.role_router import router as role_router
from bankpulse.transaction.transaction_router import router as transaction_router
from bankpulse.user.user_router import router as user_router
from bankpulse.virement.virement_router import router as virement_router

AppLogger(settings.log_dir, logging.getLevelName(settings.log_level)).configure()
log = logging.getLogger(__name__)

app = FastAPI(title="BankPulse")
app.include_router(auth_router)
app.include_router(assistant_router)
app.include_router(user_router)
app.include_router(role_router)
app.include_router(affectation_router)
app.include_router(compte_router)
app.include_router(transaction_router)
app.include_router(depot_router)
app.include_router(retrait_router)
app.include_router(virement_router)


@app.exception_handler(NotFoundError)
async def not_found_handler(request: Request, error: NotFoundError):
    log.warning(
        "Request rejected method=%s status=404 error=%s",
        request.method,
        type(error).__name__,
    )
    return JSONResponse(status_code=404, content={"detail": str(error)})


@app.exception_handler(ConflictError)
async def conflict_handler(request: Request, error: ConflictError):
    log.warning(
        "Request rejected method=%s status=409 error=%s",
        request.method,
        type(error).__name__,
    )
    return JSONResponse(status_code=409, content={"detail": str(error)})


@app.exception_handler(InvalidReferenceError)
async def invalid_reference_handler(request: Request, error: InvalidReferenceError):
    log.warning(
        "Request rejected method=%s status=400 error=%s",
        request.method,
        type(error).__name__,
    )
    return JSONResponse(status_code=400, content={"detail": str(error)})


@app.exception_handler(IntegrityError)
async def integrity_handler(request: Request, error: IntegrityError):
    log.warning(
        "Request rejected method=%s status=409 error=%s",
        request.method,
        type(error).__name__,
    )
    return JSONResponse(
        status_code=409, content={"detail": "Data conflicts with existing records"}
    )


@app.get("/health")
def health():
    return {"message": "BankPulse is running"}


@app.exception_handler(Exception)
async def unexpected_error_handler(request: Request, error: Exception):
    log.error(
        "Unhandled request failure method=%s",
        request.method,
        exc_info=(type(error), error, error.__traceback__),
    )
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})
