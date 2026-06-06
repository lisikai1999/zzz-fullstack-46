import aiosqlite
from config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS floors (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    svg_width REAL NOT NULL,
    svg_height REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS nodes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    floor_id INTEGER NOT NULL REFERENCES floors(id),
    x REAL NOT NULL,
    y REAL NOT NULL,
    node_type TEXT NOT NULL,
    label TEXT
);

CREATE TABLE IF NOT EXISTS edges (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    from_node_id INTEGER NOT NULL REFERENCES nodes(id),
    to_node_id INTEGER NOT NULL REFERENCES nodes(id),
    distance REAL NOT NULL,
    direction REAL NOT NULL,
    edge_type TEXT NOT NULL,
    speed_limit REAL DEFAULT 10.0,
    is_pedestrian INTEGER DEFAULT 0,
    is_oneway INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS spots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    floor_id INTEGER NOT NULL REFERENCES floors(id),
    zone_id TEXT NOT NULL,
    spot_number TEXT NOT NULL UNIQUE,
    node_id INTEGER NOT NULL REFERENCES nodes(id),
    x REAL NOT NULL,
    y REAL NOT NULL,
    width REAL NOT NULL DEFAULT 2.5,
    height REAL NOT NULL DEFAULT 5.0,
    rotation REAL NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'free',
    license_plate TEXT,
    reserved_until TEXT,
    occupied_since TEXT
);

CREATE TABLE IF NOT EXISTS zones (
    id TEXT PRIMARY KEY,
    floor_id INTEGER NOT NULL REFERENCES floors(id),
    name TEXT NOT NULL,
    capacity INTEGER NOT NULL,
    center_x REAL NOT NULL DEFAULT 0,
    center_y REAL NOT NULL DEFAULT 0,
    zone_width REAL NOT NULL DEFAULT 0,
    zone_height REAL NOT NULL DEFAULT 0,
    target_utilization REAL DEFAULT 0.8
);

CREATE TABLE IF NOT EXISTS parking_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    spot_id INTEGER NOT NULL REFERENCES spots(id),
    license_plate TEXT,
    entry_time TEXT NOT NULL,
    exit_time TEXT,
    duration_minutes REAL
);

CREATE TABLE IF NOT EXISTS reservations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    spot_id INTEGER NOT NULL REFERENCES spots(id),
    car_id TEXT NOT NULL,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'active'
);
"""


async def get_db() -> aiosqlite.Connection:
    db = await aiosqlite.connect(str(DB_PATH))
    db.row_factory = aiosqlite.Row
    await db.execute("PRAGMA journal_mode=WAL")
    await db.execute("PRAGMA foreign_keys=ON")
    return db


async def init_db():
    db = await get_db()
    try:
        await db.executescript(SCHEMA)
        await db.commit()
    finally:
        await db.close()
