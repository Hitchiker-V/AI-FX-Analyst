import pytest
from app.services.market_simulator import MarketSimulator
from app.models import Rate

def test_generate_tick_bounds():
    simulator = MarketSimulator(base_rate=83.00, volatility=0.05, min_rate=82.00, max_rate=84.00)
    current_rate = 83.00
    new_rate = simulator.generate_tick(current_rate)
    
    # Assert it's within a reasonable range
    assert 82.00 <= new_rate <= 84.00
    assert isinstance(new_rate, float)

def test_deterministic_generation():
    sim1 = MarketSimulator(seed=42)
    sim2 = MarketSimulator(seed=42)
    
    rate1 = sim1.generate_tick(83.00)
    rate2 = sim2.generate_tick(83.00)
    
    assert rate1 == rate2

def test_store_tick(db_session):
    simulator = MarketSimulator()
    rate_value = 83.25
    rate_obj = simulator.store_tick(db_session, rate_value)
    
    assert rate_obj.id is not None
    assert rate_obj.rate == rate_value
    assert rate_obj.pair == "USD_INR"
    
    # Verify in DB
    db_rate = db_session.query(Rate).first()
    assert db_rate.rate == rate_value

def test_generate_tick_clamping():
    # Test min/max clamping
    simulator = MarketSimulator(min_rate=83.00, max_rate=83.10)
    
    # Try to push above max
    rate = simulator.generate_tick(83.10)
    assert rate <= 83.10
    
    # Try to push below min
    rate = simulator.generate_tick(83.00)
    assert rate >= 83.00

def test_run_simulation_step(db_session):
    simulator = MarketSimulator(base_rate=83.00, min_rate=82.00, max_rate=84.00)
    
    # First step (empty DB)
    rate_obj = simulator.run_simulation_step(db_session)
    assert rate_obj.rate is not None
    assert 82.0 <= rate_obj.rate <= 84.0
    
    # Second step
    last_rate = rate_obj.rate
    rate_obj_2 = simulator.run_simulation_step(db_session)
    assert rate_obj_2.id != rate_obj.id
    assert abs(rate_obj_2.rate - last_rate) <= simulator.volatility + 0.01 
