from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.models import Rate
from app.schemas import RateOut

router = APIRouter(prefix="/api/rates", tags=["rates"])

@router.get("/current", response_model=RateOut)
def get_current_rate(db: Session = Depends(get_db)):
    rate = db.query(Rate).order_by(Rate.timestamp.desc()).first()
    if not rate:
        raise HTTPException(status_code=404, detail="No rates found")
    return rate

@router.get("/history", response_model=List[RateOut])
def get_rates_history(
    limit: int = Query(5000, ge=1, le=10000),
    db: Session = Depends(get_db)
):
    rates = db.query(Rate).order_by(Rate.timestamp.desc()).limit(limit).all()
    return rates
