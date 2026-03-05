from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
import numpy as np
from app.database import get_db
from app.models import Rate
from app.schemas import RecommendationOut
from app.config import settings
from app.services.forecaster import Forecaster
from app.services.recommendation import RecommendationEngine
from app.services.reasoning import ReasoningGenerator

router = APIRouter(prefix="/api/analyst", tags=["analyst"])

# Initialize services based on settings
forecaster = Forecaster(
    model_id=settings.timesfm_model_id, 
    enable_ai=settings.enable_timesfm,
    context_len=settings.forecast_context_length,
    horizon_len=settings.forecast_horizon
) 
recommender = RecommendationEngine(threshold=settings.hold_threshold_percent / 100)
reasoner = ReasoningGenerator(api_key=settings.gemini_api_key, model_id=settings.gemini_model_id)

@router.get("/recommendation", response_model=RecommendationOut)
def get_recommendation(
    generate_reasoning: bool = True,
    db: Session = Depends(get_db)
):
    # 1. Fetch historical data (context window)
    # The last 512 ticks
    rates_objs = db.query(Rate).order_by(Rate.timestamp.desc()).limit(512).all()
    
    if len(rates_objs) < 32:
        raise HTTPException(status_code=400, detail=f"Insufficient data for analysis. Need at least 32 ticks, have {len(rates_objs)}.")
    
    # Needs to be in chronological order for forecasting
    rates_values = np.array([r.rate for r in reversed(rates_objs)])
    current_rate = rates_values[-1]
    
    # 2. Run Forecast
    try:
        forecast_array = forecaster.forecast(rates_values)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
        
    # 3. Analyze Trend
    recommendation = recommender.analyze(current_rate, forecast_array)
    
    # 4. Generate Reasoning
    if generate_reasoning:
        reasoning_text = reasoner.generate(recommendation)
    else:
        reasoning_text = "AI reasoning is disabled. Toggle 'Generate Reasoning' to enable insights."
    
    return RecommendationOut(
        signal=recommendation.signal.value,
        current_rate=recommendation.current_rate,
        predicted_peak=recommendation.predicted_peak,
        predicted_trough=recommendation.predicted_trough,
        percent_change=round(recommendation.percent_change, 4),
        reasoning=reasoning_text,
        forecast=forecast_array.tolist()
    )
