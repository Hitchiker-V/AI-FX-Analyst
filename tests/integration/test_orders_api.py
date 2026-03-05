import pytest
from app.models import User, Order, OrderStatus

def test_create_order_api(client, db_session):
    # Seed user
    user = User(balance_usd=1000.0)
    db_session.add(user)
    db_session.commit()
    
    payload = {
        "user_id": user.id,
        "target_rate": 83.50,
        "amount_usd": 100.0
    }
    response = client.post("/api/orders", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["target_rate"] == 83.50
    assert data["status"] == "pending"

def test_get_orders_api(client, db_session):
    user = User(balance_usd=1000.0)
    db_session.add(user)
    db_session.commit()
    
    order = Order(user_id=user.id, target_rate=83.50, amount_usd=50.0)
    db_session.add(order)
    db_session.commit()
    
    response = client.get(f"/api/orders?user_id={user.id}")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["target_rate"] == 83.50

def test_cancel_order_api(client, db_session):
    user = User(balance_usd=1000.0)
    db_session.add(user)
    db_session.commit()
    
    order = Order(user_id=user.id, target_rate=83.50, amount_usd=50.0)
    db_session.add(order)
    db_session.commit()
    
    response = client.delete(f"/api/orders/{order.id}")
    assert response.status_code == 200
    
    db_session.refresh(order)
    assert order.status == OrderStatus.CANCELLED
