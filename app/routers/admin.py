from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Rate, Order
from app.schemas import ResetRequest
from app.tasks.background import sim_state

router = APIRouter(prefix="/api/admin", tags=["admin"])

@router.post("/reset")
def reset_system(req: ResetRequest, db: Session = Depends(get_db)):
    db.query(Order).delete()
    db.query(Rate).delete()
    db.commit()
    
    sim_state.seed_historical = req.seed_historical
    sim_state.needs_initialization = True
    return {"status": "Reset triggered", "historical": req.seed_historical}
