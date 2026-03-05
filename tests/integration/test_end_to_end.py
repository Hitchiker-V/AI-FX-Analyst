import pytest
from app.models import User, Rate, Order, OrderStatus
from app.services.execution_engine import ExecutionEngine

def test_full_execution_flow(db_session):
    # 1. Seed User
    user = User(balance_usd=10000.0, balance_inr=0.0)
    db_session.add(user)
    db_session.commit()
    
    # 2. Create Order
    # Target 83.50, amount $1000
    order = Order(user_id=user.id, target_rate=83.50, amount_usd=1000.0)
    db_session.add(order)
    db_session.commit()
    
    engine = ExecutionEngine()
    
    from datetime import datetime, timedelta
    base_time = datetime.now()
    
    # 3. Simulate rate below target
    rate1 = Rate(pair="USD_INR", rate=83.40, timestamp=base_time)
    db_session.add(rate1)
    db_session.commit()
    
    engine.scan_and_execute(db_session)
    
    db_session.refresh(order)
    assert order.status == OrderStatus.PENDING
    
    # 4. Simulate rate hitting target
    rate2 = Rate(pair="USD_INR", rate=83.55, timestamp=base_time + timedelta(seconds=5))
    db_session.add(rate2)
    db_session.commit()
    
    engine.scan_and_execute(db_session)
    
    db_session.refresh(order)
    db_session.refresh(user)
    
    assert order.status == OrderStatus.EXECUTED
    assert order.executed_at is not None
    assert user.balance_usd == 9000.0
    assert user.balance_inr == 1000.0 * 83.55
