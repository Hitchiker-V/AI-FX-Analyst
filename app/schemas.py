from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings
from typing import Optional
from datetime import datetime

from app.models import OrderStatus

# Request/Response schemas

class RateOut(BaseModel):
    id: int
    timestamp: datetime
    pair: str
    rate: float

    model_config = {"from_attributes": True}


class OrderCreate(BaseModel):
    user_id: int
    target_rate: float
    amount_usd: float


class OrderOut(BaseModel):
    id: int
    user_id: int
    target_rate: float
    amount_usd: float
    status: OrderStatus
    created_at: datetime
    executed_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class UserOut(BaseModel):
    id: int
    balance_usd: float
    balance_inr: float

    model_config = {"from_attributes": True}


class RecommendationOut(BaseModel):
    signal: str
    current_rate: float
    predicted_peak: float
    predicted_trough: float
    percent_change: float
    reasoning: str
    forecast: list[float]

class ResetRequest(BaseModel):
    seed_historical: bool
