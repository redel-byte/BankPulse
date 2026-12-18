from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

from bankpulse.affictation.affictation_router import router as affectation_router
from bankpulse.compte.compte_router import router as compte_router
from bankpulse.core.exceptions import (
    ConflictError,
    InvalidReferenceError,
    NotFoundError,
)
from bankpulse.depot.depot_router import router as depot_router
from bankpulse.retrait.retrait_router import router as retrait_router
from bankpulse.role.role_router import router as role_router
from bankpulse.transaction.transaction_router import router as transaction_router
from bankpulse.user.user_router import router as user_router
from bankpulse.virement.virement_router import router as virement_router

app = FastAPI(title="BankPulse")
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
    return JSONResponse(status_code=404, content={"detail": str(error)})


@app.exception_handler(ConflictError)
async def conflict_handler(request: Request, error: ConflictError):
    return JSONResponse(status_code=409, content={"detail": str(error)})


@app.exception_handler(InvalidReferenceError)
async def invalid_reference_handler(request: Request, error: InvalidReferenceError):
    return JSONResponse(status_code=400, content={"detail": str(error)})


@app.exception_handler(IntegrityError)
async def integrity_handler(request: Request, error: IntegrityError):
    return JSONResponse(
        status_code=409, content={"detail": "Data conflicts with existing records"}
    )


@app.get("/health")
def health():
    return {"message": "BankPulse is running"}
