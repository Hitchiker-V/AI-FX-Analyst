import asyncio
import logging
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.services.market_simulator import MarketSimulator
from app.services.execution_engine import ExecutionEngine
from app.services.data_seeder import seed_historical_data, get_recent_bounds
from app.config import settings
from app.models import Rate

logger = logging.getLogger(__name__)

class SimState:
    def __init__(self):
        self.seed_historical = False
        self.needs_initialization = True
        self.max_ticks = 32

sim_state = SimState()

async def tick_generator_loop():
    """
    Background loop that generates a new FX rate every TICK_INTERVAL_SECONDS.
    On first run, or when reset via admin API, initializes simulator bounds.
    """
    logger.info("Starting tick generator loop...")
    simulator = None
    
    while True:
        try:
            with SessionLocal() as db:
                if sim_state.needs_initialization:
                    logger.info(f"Initializing simulator. seed_historical={sim_state.seed_historical}")
                    if sim_state.seed_historical:
                        seed_historical_data(db, csv_path=settings.historical_csv_path)
                        bounds = get_recent_bounds(db, lookback=30)
                        simulator = MarketSimulator(
                            base_rate=bounds["base_rate"],
                            volatility=0.10,
                            min_rate=bounds["min_rate"],
                            max_rate=bounds["max_rate"],
                        )
                        sim_state.max_ticks = 3847 # 3815 + 32
                    else:
                        from datetime import datetime, timedelta
                        bounds = {"base_rate": 91.00, "min_rate": 90.50, "max_rate": 93.00}
                        simulator = MarketSimulator(
                            base_rate=bounds["base_rate"],
                            volatility=0.10,
                            min_rate=bounds["min_rate"],
                            max_rate=bounds["max_rate"],
                        )
                        db.query(Rate).delete() # Ensure clear start if not historical
                        db.commit()
                        
                        # Pre-generate 64 ticks in the PAST (bulk save for speed)
                        logger.info("Pre-generating 64 mock ticks as past history...")
                        current_ts = datetime.now() - timedelta(seconds=64 * 5)
                        current_rate = bounds["base_rate"]
                        
                        rates_to_save = []
                        for _ in range(64):
                            rates_to_save.append(Rate(pair="USD_INR", rate=current_rate, timestamp=current_ts))
                            current_rate = simulator.generate_tick(current_rate)
                            current_ts += timedelta(seconds=5)
                        
                        db.bulk_save_objects(rates_to_save)
                        db.commit()
                        
                        sim_state.max_ticks = 97 # 64 warmup + 1 starting + 32 simulation
                        
                    sim_state.needs_initialization = False

                limit = sim_state.max_ticks
                if db.query(Rate).count() < limit:
                    rate_obj = simulator.run_simulation_step(db, step_days=sim_state.seed_historical)
                    logger.debug(f"Generated new rate: {rate_obj.rate}")
        except Exception as e:
            logger.error(f"Error in tick generator: {e}")
            
        await asyncio.sleep(settings.tick_interval_seconds)

async def execution_engine_loop():
    """
    Background loop that checks pending orders against the latest market rate.
    """
    logger.info("Starting execution engine loop...")
    engine = ExecutionEngine()
    
    while True:
        try:
            with SessionLocal() as db:
                engine.scan_and_execute(db)
        except Exception as e:
            logger.error(f"Error in execution engine: {e}")
            
        await asyncio.sleep(settings.tick_interval_seconds)

async def start_background_tasks():
    asyncio.create_task(tick_generator_loop())
    asyncio.create_task(execution_engine_loop())
