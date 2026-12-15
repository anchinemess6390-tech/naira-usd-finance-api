import os
os.environ["DISABLE_SQLALCHEMY_CEXT"] = "1"

from typing import List, Optional
from sqlalchemy.orm import  Session
from fastapi import FastAPI, HTTPException, Depends, status
import csv
import io
from fastapi.responses import StreamingResponse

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
        raise HTTPException(status_code=404, detail="Transaction not found")

    db.delete(db_transaction)
    db.commit()
    return None 

# FINANCIAL SUMMARY & BUDGET ALERTS (GET)
@app.get("/summary")
def get_financial_summary(
    target_currency: str = "NGN",
    rate: float = 1600.0,
    monthly_budget: Optional[float] =None,
    db: Session = Depends(get_db)
):
    currency = target_currency.upper()
    if currency not in ("NGN", "USD"):
        raise HTTPException(status_code=400, detail="target_currency")
    if rate <= 0:
        raise HTTPException(status_code=400, detail="Exchange rate must be greater than Zero")


    transactions = db.query(models.Transaction).all()

    total_income = 0.0
    total_expense = 0.0

    for tx in transactions:
        # convert amount into the user's chosen target_currency
        if tx.currency == currency:
            converted_amount = tx.amount 
        elif tx.currncy == "USD" and currency == "NGN":
            converted_amount = tx.amount * rate
        else: # tx.currency == "NGN" and currency == "USD"
            converted_amount = tx.amount / rate 

        if tx.transaction_type == "income":
            total_income += converted_amount
        elif tx.transaction_type == "expense":
            total_expense += converted_amount

    total_income = round(total_income, 2)
    total_expense = round(total_expense, 2)
    net_balance = round(total_income - total_expense, 2)

    # Budget Alert Logic (80% Warning & 100% Exceeded threshold)
    budget_status = "No budget set"
    budget_used_percent = None

    if monthly_budget is not None:
        if monthly_budget <= 0:
            raise HTTPException(status_code=400, detail="monthly_budget must be greater than zero")
        budget_usd_percent = round((total_expense/ monthly_budget) * 100, 1)

        if budget_used_percent >= 100:
            budget_status = "ALLERT: Budget exceeded (100%)"
        elif budget_used_percent >= 80:
            budget_status = "WARNING: Approaching budget limit (80%)"
        else:
            budget_status = "OK: Within budget"
    return {
        "currency": currency,
        "exchange_rate_used": rate,
        "transaction_count": len(transactions),
        "total_income": total_income,
        "total_expense": total_expense,
        "net_balance": net_balance,
        "monthly_budget": monthly_budget,
        "budget_used_percent": budget_used_percent,
        "budget_status": budget_status
    }

# EXPORT TRANSACTIONS TO CSV FILE (GET)
@app.get("/export/csv")
def export_transactions_csv(db: Session = Depends(get_db)):
    transactions = db.query(models.Transaction).all()

    # 1. Create an in-memory text buffer (a virtual file)
    output = io.StringIO()
    writer = csv.writer(output)

    # 2. Write the spreadsheet column headers
    writer.writerow(["ID", "Title", "Amount", "Currency", "Type", "Category", "Created At"])

    # 3. Write each database transaction as a row
    for tx in transactions:
        writer.writerow([
            tx.id,
            tx.title,
            tx.amount,
            tx.currency,
            tx.transaction_type,
            tx.category,
            tx.created_at
        ])

    # 4. Rewind the virtual file back to the very beginning so it can be read
    output.seek(0)

    # 5. Send it to the browser as a downloadable CSV file
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=transactions.csv"}
    )