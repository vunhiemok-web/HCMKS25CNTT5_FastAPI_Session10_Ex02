from pydantic import BaseModel
from typing import Optional, Any
from datetime import datetime


class MembershipCreate(BaseModel):
    card_number: str
    customer_id: int


class MembershipOut(BaseModel):
    id: int
    card_number: str
    customer_id: int

    class Config:
        from_attributes = True


class StandardResponse(BaseModel):
    status: str
    status_code: int
    message: str
    data: Optional[Any] = None
    timestamp: str
    path: str