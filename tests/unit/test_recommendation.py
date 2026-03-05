import pytest
import numpy as np
from app.services.recommendation import RecommendationEngine, Signal

def test_recommendation_hold():
    engine = RecommendationEngine(threshold=0.001) # 0.1%
    current_rate = 83.00
    # Forecast trending up to 83.20 ( > 83.00 * 1.001 = 83.083)
    forecast = np.linspace(83.01, 83.20, 32)
    
    result = engine.analyze(current_rate, forecast)
    assert result.signal == Signal.HOLD
    assert result.predicted_peak > current_rate

def test_recommendation_convert_now_downward():
    engine = RecommendationEngine(threshold=0.001)
    current_rate = 83.00
    # Forecast trending down
    forecast = np.linspace(82.99, 82.50, 32)
    
    result = engine.analyze(current_rate, forecast)
    assert result.signal == Signal.CONVERT_NOW

def test_recommendation_convert_now_flat():
    engine = RecommendationEngine(threshold=0.001)
    current_rate = 83.00
    # Forecast flat (83.05 is < 83.083 threshold)
    forecast = np.full(32, 83.05)
    
    result = engine.analyze(current_rate, forecast)
    assert result.signal == Signal.CONVERT_NOW

def test_recommendation_stats():
    engine = RecommendationEngine()
    current_rate = 83.00
    forecast = np.array([83.10, 83.20, 83.05])
    
    result = engine.analyze(current_rate, forecast)
    assert result.predicted_peak == 83.20
    assert result.predicted_trough == 83.05
    assert result.percent_change > 0
