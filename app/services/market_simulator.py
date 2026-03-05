import random
from sqlalchemy.orm import Session
from app.models import Rate

class MarketSimulator:
    def __init__(
        self, 
        base_rate: float = 91.00, 
        volatility: float = 0.10, 
        seed: int = None,
        min_rate: float = 90.50,
        max_rate: float = 93.00
    ):
        self.base_rate = base_rate
        self.volatility = volatility
        self.min_rate = min_rate
        self.max_rate = max_rate
        if seed is not None:
            self.rng = random.Random(seed)
        else:
            self.rng = random.Random()

    def generate_tick(self, current_rate: float) -> float:
        """
        Generates a new USD/INR rate using a simple bounded random walk.
        """
        change = self.rng.uniform(-self.volatility, self.volatility)
        new_rate = current_rate + change
        
        # Bounded clamping
        new_rate = max(self.min_rate, min(self.max_rate, new_rate))
        
        return round(new_rate, 4)

    def store_tick(self, db: Session, rate: float, timestamp=None, pair: str = "USD_INR") -> Rate:
        """
        Persists a new rate tick to the database.
        """
        if timestamp:
            db_rate = Rate(pair=pair, rate=rate, timestamp=timestamp)
        else:
            db_rate = Rate(pair=pair, rate=rate)
            
        db.add(db_rate)
        db.commit()
        db.refresh(db_rate)
        return db_rate

    def run_simulation_step(self, db: Session, step_days: bool = False) -> Rate:
        """
        High-level step: read last rate, generate next, store it.
        """
        from datetime import datetime, timedelta
        
        last_rate_obj = db.query(Rate).order_by(Rate.timestamp.desc()).first()
        current_rate = last_rate_obj.rate if last_rate_obj else self.base_rate
        
        # Calculate next timestamp
        if last_rate_obj and last_rate_obj.timestamp:
            if step_days:
                next_timestamp = last_rate_obj.timestamp + timedelta(days=1)
            else:
                next_timestamp = last_rate_obj.timestamp + timedelta(seconds=5)
        else:
            next_timestamp = datetime.now()
        
        new_rate = self.generate_tick(current_rate)
        return self.store_tick(db, new_rate, timestamp=next_timestamp)
