import os
os.environ["DISABLE_SQLALCHEMY_CEXT"] = "1"

from typing import List, Optional
from sqlalchemy.orm import  Session
from fastapi import FastAPI, HTTPException, Depends, status

import models
import schemas
from database import engine, get_db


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


# Create a new transaction (POST)
@app.post("/transactions", response_model=schemas.TransactionResponse, status_code=status.HTTP_201_CREATED)
def craete_transaction(transaction: schemas.TransactionCreate, db: Session = Depends(get_db)):
    db_transaction = models.Transaction(**transaction.model_dump())
    db.add(db_transaction)
    db.commit()
    db.refresh(db_transaction)
    return db_transaction

# READ ALL transactions (GET) with optional filters
@app.get("transactions", response_model=List[schemas.TransactionResponse])
def get_transactions(
    currency: Optional[str] = None,
    transaction_type: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(models.Transaction)
    if currency:
        query = query.filter(models.Transaction.currency == currency.upper())
    if transaction_type:
        query = query.filter(models.Transaction.transaction_type == transaction_type.lower())
    return query.all()

# READ ONE specific transaction by ID (GET)
@app.get("/transactions/{transaction_id}", response_model=schemas.TransactionResponse)
def get_transaction(transaction_id: int, db: Session = Depends(get_db)):
    db_transaction = db.query(models.Transaction).filter(models.Transaction.id == transaction_id)
    if not db_transaction:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return db_transaction

# UPDATE an existing transaction by ID (PUT)
@app.put("/transactions/{transaction_id}", response_model=schemas.TransactionResponse)
def update_transaction(
    transaction_id: int,
    updated_data: schemas.TransactionCreate,
    db: Session = Depends(get_db)
):
    db_transaction = db.query(models.Transaction).filter(models.Transaction.id == transaction_id).first()
    if not db_transaction:
        raise HTTPException(status_code=404, detail="Transaction not found")
    for key, value in updated_data.model_dump().items():
        setattr(db_transaction, key, value)

    db.commit()
    db.refresh(db_transaction)
    return db_transaction

# DELETE a transaction by ID (DELETE)
@app.delete("/transactions/{transaction_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_transaction(transaction_id:int, db: Session = Depends(get_db)):
    db_transaction = db.query(models.Transaction).filter(models.Transaction.id == transaction_id).first()
    if not db_transaction:
        raise HTTPException(status_code=404, details="Transaction not found")

    db.delete(db_transaction)
    db.commit()
    return None 