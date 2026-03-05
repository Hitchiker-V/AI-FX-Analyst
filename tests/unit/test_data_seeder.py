import pytest
import os
import tempfile
from datetime import datetime
from app.services.data_seeder import seed_historical_data, get_recent_bounds
from app.models import Rate


CSV_CONTENT = """Date,Close
01/01/2015 23:58:00,63.028
02/01/2015 23:58:00,63.278
03/01/2015 23:58:00,63.17
04/01/2015 23:58:00,63.17
05/01/2015 23:58:00,63.44
"""


@pytest.fixture
def csv_path():
    """Creates a temporary CSV file for testing."""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
        f.write(CSV_CONTENT)
        path = f.name
    yield path
    os.unlink(path)


def test_seed_historical_data(db_session, csv_path):
    """Seeds from CSV and verifies correct row count."""
    count = seed_historical_data(db_session, csv_path)
    assert count == 5
    assert db_session.query(Rate).count() == 5


def test_seed_idempotent(db_session, csv_path):
    """Calling seed twice should not insert duplicate rows."""
    first = seed_historical_data(db_session, csv_path)
    second = seed_historical_data(db_session, csv_path)
    assert first == 5
    assert second == 0  # Guard check prevents re-insert
    assert db_session.query(Rate).count() == 5


def test_seed_timestamps_preserved(db_session, csv_path):
    """Verifies that timestamps from the CSV are correctly parsed and stored."""
    seed_historical_data(db_session, csv_path)
    first = db_session.query(Rate).order_by(Rate.timestamp.asc()).first()
    last = db_session.query(Rate).order_by(Rate.timestamp.desc()).first()

    assert first.timestamp.year == 2015
    assert first.timestamp.month == 1
    assert first.timestamp.day == 1
    assert first.rate == 63.028

    assert last.timestamp.day == 5
    assert last.rate == 63.44


def test_get_recent_bounds_empty(db_session):
    """Returns sensible defaults when no data exists."""
    bounds = get_recent_bounds(db_session)
    assert bounds["base_rate"] == 91.00
    assert bounds["min_rate"] == 90.50
    assert bounds["max_rate"] == 93.00


def test_get_recent_bounds_with_data(db_session, csv_path):
    """Derives bounds from seeded data."""
    seed_historical_data(db_session, csv_path)
    bounds = get_recent_bounds(db_session, lookback=5)

    # Last rate is 63.44 (most recent by timestamp)
    assert bounds["base_rate"] == 63.44
    # min of [63.028, 63.278, 63.17, 63.17, 63.44] = 63.028 → 63.028 - 0.5 = 62.528
    assert bounds["min_rate"] == 62.528
    # max of those = 63.44 → 63.44 + 0.5 = 63.94
    assert bounds["max_rate"] == 63.94
