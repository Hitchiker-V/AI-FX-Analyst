import pytest
from app.models import Rate

def test_get_current_rate_empty(client):
    response = client.get("/api/rates/current")
    assert response.status_code == 404

def test_get_current_rate(client, db_session):
    # Seed a rate
    rate = Rate(pair="USD_INR", rate=83.10)
    db_session.add(rate)
    db_session.commit()
    
    response = client.get("/api/rates/current")
    assert response.status_code == 200
    data = response.json()
    assert data["rate"] == 83.10
    assert data["pair"] == "USD_INR"

def test_get_rates_history(client, db_session):
    from datetime import datetime, timedelta
    # Seed multiple rates with distinct timestamps
    base_time = datetime.now()
    for i in range(5):
        rate = Rate(
            pair="USD_INR", 
            rate=83.00 + i,
            timestamp=base_time + timedelta(minutes=i)
        )
        db_session.add(rate)
    db_session.commit()
    
    response = client.get("/api/rates/history?limit=3")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 3
    # Check chronological order (descending by timestamp)
    assert data[0]["rate"] == 87.0
    assert data[1]["rate"] == 86.0
    assert data[2]["rate"] == 85.0
