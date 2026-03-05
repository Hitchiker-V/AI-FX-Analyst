import pytest
from datetime import datetime
from app.models import Order, OrderStatus, User
from app.services.execution_engine import ExecutionEngine

def test_evaluate_order():
    engine = ExecutionEngine()
    
    # Target 83.50, current 83.55 -> True
    order = Order(target_rate=83.50)
    assert engine.evaluate_order(order, 83.55) is True
    
    # Target 83.50, current 83.45 -> False
    assert engine.evaluate_order(order, 83.45) is False
    
    # Target 83.50, current 83.50 -> True
    assert engine.evaluate_order(order, 83.50) is True

def test_execute_order_success(db_session):
    engine = ExecutionEngine()
    
    # Setup user and order
    user = User(balance_usd=1000.0, balance_inr=0.0)
    db_session.add(user)
    db_session.commit()
    
    order = Order(user_id=user.id, target_rate=83.50, amount_usd=100.0, status=OrderStatus.PENDING)
    db_session.add(order)
    db_session.commit()
    
    # Execute
    current_rate = 83.60
    success = engine.execute_order(db_session, order, current_rate)
    
    assert success is True
    assert order.status == OrderStatus.EXECUTED
    assert order.executed_at is not None
    
    # Verify user balances
    db_session.refresh(user)
    assert user.balance_usd == 900.0
    assert user.balance_inr == 100.0 * 83.60

def test_execute_order_insufficient_funds(db_session):
    engine = ExecutionEngine()
    
    user = User(balance_usd=50.0, balance_inr=0.0)
    db_session.add(user)
    db_session.commit()
    
    order = Order(user_id=user.id, target_rate=83.50, amount_usd=100.0, status=OrderStatus.PENDING)
    db_session.add(order)
    db_session.commit()
    
    success = engine.execute_order(db_session, order, 83.50)
    assert success is False
    assert order.status == OrderStatus.PENDING # Should remain pending or fail?
    # PRD says it should be pending if logic doesn't say otherwise.
    # But usually we might want a failed status. For now stay pending as per sprint plan.

def test_execute_order_already_processed(db_session):
    engine = ExecutionEngine()
    user = User(balance_usd=1000.0)
    db_session.add(user)
    db_session.commit()
    
    order = Order(user_id=user.id, target_rate=83.50, amount_usd=100.0, status=OrderStatus.EXECUTED)
    db_session.add(order)
    db_session.commit()
    
    success = engine.execute_order(db_session, order, 83.60)
    assert success is False
