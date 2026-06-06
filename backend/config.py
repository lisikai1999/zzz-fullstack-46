from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "parking.db"
RESERVATION_TTL_SECONDS = 180
RESERVATION_CHECK_INTERVAL = 10
SIMULATION_TICK_INTERVAL = 1.0
