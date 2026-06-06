from datetime import datetime, timedelta
from database import get_db
from config import RESERVATION_TTL_SECONDS


async def create_reservation(spot_id: int, car_id: str) -> int:
    db = await get_db()
    try:
        now = datetime.utcnow()
        expires = now + timedelta(seconds=RESERVATION_TTL_SECONDS)
        cursor = await db.execute(
            "INSERT INTO reservations (spot_id, car_id, created_at, expires_at, status) VALUES (?,?,?,?,?)",
            (spot_id, car_id, now.isoformat(), expires.isoformat(), "active"),
        )
        await db.execute(
            "UPDATE spots SET status='reserved', reserved_until=? WHERE id=?",
            (expires.isoformat(), spot_id),
        )
        await db.commit()
        return cursor.lastrowid
    finally:
        await db.close()


async def fulfill_reservation(reservation_id: int, license_plate: str):
    db = await get_db()
    try:
        row = await db.execute_fetchall(
            "SELECT * FROM reservations WHERE id=?", (reservation_id,)
        )
        if not row:
            return
        res = dict(row[0])
        await db.execute(
            "UPDATE reservations SET status='fulfilled' WHERE id=?", (reservation_id,)
        )
        await db.execute(
            "UPDATE spots SET status='occupied', license_plate=?, occupied_since=datetime('now'), reserved_until=NULL WHERE id=?",
            (license_plate, res["spot_id"]),
        )
        await db.execute(
            "INSERT INTO parking_events (spot_id, license_plate, entry_time) VALUES (?,?,datetime('now'))",
            (res["spot_id"], license_plate),
        )
        await db.commit()
    finally:
        await db.close()


async def expire_stale_reservations() -> int:
    db = await get_db()
    try:
        now = datetime.utcnow().isoformat()
        expired = await db.execute_fetchall(
            "SELECT * FROM reservations WHERE status='active' AND expires_at < ?", (now,)
        )
        count = 0
        for r in expired:
            r = dict(r)
            await db.execute(
                "UPDATE reservations SET status='expired' WHERE id=?", (r["id"],)
            )
            await db.execute(
                "UPDATE spots SET status='free', reserved_until=NULL WHERE id=?",
                (r["spot_id"],),
            )
            count += 1
        if count:
            await db.commit()
        return count
    finally:
        await db.close()
