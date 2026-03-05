import pytest
from app.models import Rate
from datetime import datetime, timedelta

def test_get_recommendation_api(client, db_session):
    # Seed 512 rates for TimesFM context
    base_time = datetime.now() - timedelta(hours=1)
    for i in range(512):
        rate = Rate(
            pair="USD_INR",
            rate=83.00 + (i * 0.001),
            timestamp=base_time + timedelta(seconds=i*5)
        )
        db_session.add(rate)
    db_session.commit()
    
    response = client.get("/api/analyst/recommendation")
    assert response.status_code == 200
    data = response.json()
    assert "signal" in data
    assert "reasoning" in data
    assert "forecast" in data
    assert len(data["forecast"]) == 32

def test_get_recommendation_insufficient_data(client, db_session):
    # Only 10 rates
    for i in range(10):
        db_session.add(Rate(pair="USD_INR", rate=83.00))
    db_session.commit()
    
    response = client.get("/api/analyst/recommendation")
    assert response.status_code == 400
    assert "Insufficient data" in response.json()["detail"]
