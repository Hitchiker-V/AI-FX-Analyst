import csv
import logging
from datetime import datetime
from sqlalchemy.orm import Session
from app.models import Rate

logger = logging.getLogger(__name__)


def seed_historical_data(db: Session, csv_path: str, pair: str = "USD_INR") -> int:
    """
    Seeds the rates table with historical data from a CSV file.
    Only runs if the table is empty (guard against duplicates on restart).

    CSV format expected:
        Date,Close
        01/01/2015 23:58:00,63.028

    Returns the number of records inserted (0 if skipped).
    """
    existing_count = db.query(Rate).count()
    if existing_count > 0:
        logger.info(f"Historical data already present ({existing_count} rows). Skipping seed.")
        return 0

    logger.info(f"Seeding historical data from {csv_path}...")

    rates = []
    with open(csv_path, "r") as f:
        reader = csv.DictReader(f)
        for row in reader:
            timestamp = datetime.strptime(row["Date"], "%d/%m/%Y %H:%M:%S")
            rate_value = float(row["Close"])
            rates.append(Rate(timestamp=timestamp, pair=pair, rate=rate_value))

    db.bulk_save_objects(rates)
    db.commit()

    first_date = rates[0].timestamp.strftime("%Y-%m-%d") if rates else "N/A"
    last_date = rates[-1].timestamp.strftime("%Y-%m-%d") if rates else "N/A"
    logger.info(f"Seeded {len(rates)} historical rates from {first_date} to {last_date}.")
    return len(rates)


def get_recent_bounds(db: Session, lookback: int = 30) -> dict:
    """
    Derives dynamic min/max/base rate from the most recent `lookback` records.
    Returns a dict with base_rate, min_rate, max_rate for the MarketSimulator.
    """
    recent = db.query(Rate).order_by(Rate.timestamp.desc()).limit(lookback).all()
    if not recent:
        return {"base_rate": 91.00, "min_rate": 90.50, "max_rate": 93.00}

    rates = [r.rate for r in recent]
    min_val = min(rates)
    max_val = max(rates)
    base = recent[0].rate  # most recent

    return {
        "base_rate": round(base, 4),
        "min_rate": round(min_val - 0.5, 4),
        "max_rate": round(max_val + 0.5, 4),
    }
