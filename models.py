from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Float, DateTime
from database import Base 



class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    amount = Column(Float, nullable=False)
    currency = Column(String, default="NGN", nullable=False)  
    transaction_type = Column(String, nullable=False)   # "income" or "expences"
    category = Column(String, default="General", nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))