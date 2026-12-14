from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field, ConfigDict

# 1. Shared fields that both creating amd reading a transaction use
class TransactionBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=100, examples=["Lunch Shawarma"])
    amount: float = Field(..., gt=0, examples=[3500.0])
    currency: Literal["NGN", "USD"] = "NGN"
    transaction_type: Literal["income", "expense"]
    category: str = Field(default="General", min_length=1, max_length=50)

# 2. What the user sends when Creating or UPDATING a transaction (no id or created_at neede!)
class TransactionCreate(TransactionBase):
    pass 

# 3. What our API sends BACK to the user (includes id and from the database)
class TransactionReasponse(TransactionBase):
    id: int
    created_at: datetime
    model_config = ConfigDict(from_attributted=True)