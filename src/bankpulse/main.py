from fastapi import FastAPI

from bankpulse.user.user_router import router as user_router

app = FastAPI(title="BankPulse")
app.include_router(user_router)


@app.get("/health")
def health():
    return {"message": "BankPulse is running"}
