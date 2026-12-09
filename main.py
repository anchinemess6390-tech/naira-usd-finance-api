from fastapi import FastAPI, HTTPException

app = FastAPI(
    title="Naira-USD Personal Finance API",
    description="Track personal income, expenses, and NGN/USD conversions.",
    version="0.1.0"
)

@app.get("/")
def read_root():
    return {
        "message": "Welcome to the Naira-USD Personal Finance API!",
        "docs": "/docs"
    }

@app.get("/health")
def health_check():
    return {"status": "ok"}

@app.get("/convert/{amount}")
def convert_currency(
    amount: float,
    from_currency: str = "NGN",
    rate: float = 1600.0
):
    if amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be greater than zero")

    currency = from_currency.upper()

    if currency == "NGN":
        converted = round(amount / rate, 2)
        to_currency = "USD"
    elif currency == "USD":
        converted = round(amount * rate, 2)
        to_currency = "NGN"
    else:
        raise HTTPException(status_code=400, detail="Currency must be NGN or USD")

    return {
        "original_amount": amount,
        "from_currency": currency,
        "converted_amount": converted,
        "to_currency": to_currency,
        "exchange_rate": rate
    }