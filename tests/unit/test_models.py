import pytest
from datetime import datetime
from app.models import User, Rate, Order, OrderStatus
from sqlalchemy.exc import IntegrityError


def test_create_user(db_session):
    user = User(balance_usd=1000.0, balance_inr=0.0)
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    assert user.id is not None
    assert user.balance_usd == 1000.0
    assert user.balance_inr == 0.0


def test_create_rate(db_session):
    rate = Rate(pair="USD_INR", rate=83.50)
    db_session.add(rate)
    db_session.commit()
    db_session.refresh(rate)

    assert rate.id is not None
    assert rate.pair == "USD_INR"
    assert rate.rate == 83.50
    assert isinstance(rate.timestamp, datetime)


def test_create_order(db_session):
    user = User(balance_usd=500.0)
    db_session.add(user)
    db_session.commit()
    
    order = Order(user_id=user.id, target_rate=84.00, amount_usd=100.0)
    db_session.add(order)
    db_session.commit()
    db_session.refresh(order)

    assert order.id is not None
    assert order.user_id == user.id
    assert order.target_rate == 84.00
    assert order.amount_usd == 100.0
    assert order.status == OrderStatus.PENDING
    assert isinstance(order.created_at, datetime)
    assert order.executed_at is None
