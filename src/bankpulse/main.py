from fastapi import FastAPI

app = FastAPI(title="BankPulse")


@app.get("/health")
def health():
    return {"message": "BankPulse is running"}
