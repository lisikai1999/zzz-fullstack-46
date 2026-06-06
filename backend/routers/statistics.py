from fastapi import APIRouter
from database import get_db
from models.schemas import OccupancyOut, TurnoverOut, ZoneHeatmapOut

router = APIRouter(tags=["statistics"])


@router.get("/statistics/occupancy", response_model=list[OccupancyOut])
async def get_occupancy():
    db = await get_db()
    try:
        zones = await db.execute_fetchall("SELECT * FROM zones")
        results = []
        for z in zones:
            z = dict(z)
            stats = await db.execute_fetchall(
                """SELECT
                    COUNT(*) as total,
                    SUM(CASE WHEN status='occupied' THEN 1 ELSE 0 END) as occupied,
                    SUM(CASE WHEN status='reserved' THEN 1 ELSE 0 END) as reserved,
                    SUM(CASE WHEN status='free' THEN 1 ELSE 0 END) as free
                FROM spots WHERE zone_id=?""",
                (z["id"],),
            )
            s = dict(stats[0])
            total = s["total"] or 1
            results.append(OccupancyOut(
                floor_id=z["floor_id"],
                zone_id=z["id"],
                total=s["total"],
                occupied=s["occupied"] or 0,
                reserved=s["reserved"] or 0,
                free=s["free"] or 0,
                utilization=(s["occupied"] or 0) / total,
            ))
        return results
    finally:
        await db.close()


@router.get("/statistics/turnover", response_model=list[TurnoverOut])
async def get_turnover():
    """
    Turnover rate = completed_events / (observation_window_hours * spot_count_in_zone).
    This reflects how many times each spot "turns over" per hour on average.
    """
    db = await get_db()
    try:
        rows = await db.execute_fetchall(
            """SELECT s.zone_id,
                COUNT(pe.id) as event_count,
                AVG(pe.duration_minutes) as avg_dur,
                MIN(pe.entry_time) as first_entry,
                MAX(pe.exit_time) as last_exit
            FROM parking_events pe
            JOIN spots s ON pe.spot_id = s.id
            WHERE pe.exit_time IS NOT NULL
            GROUP BY s.zone_id"""
        )
        zones = await db.execute_fetchall("SELECT id, capacity FROM zones")
        zone_capacity = {dict(z)["id"]: dict(z)["capacity"] for z in zones}

        results = []
        for r in rows:
            r = dict(r)
            event_count = r["event_count"]
            first_entry = r["first_entry"]
            last_exit = r["last_exit"]
            zone_id = r["zone_id"]
            capacity = zone_capacity.get(zone_id, 1) or 1

            # Calculate observation window in hours
            if first_entry and last_exit:
                from datetime import datetime
                try:
                    t_start = datetime.fromisoformat(first_entry)
                    t_end = datetime.fromisoformat(last_exit)
                    window_hours = max((t_end - t_start).total_seconds() / 3600, 0.01)
                except (ValueError, TypeError):
                    window_hours = 1.0
            else:
                window_hours = 1.0

            # Turnover = events / (window_hours * spots_in_zone)
            turnover_rate = event_count / (window_hours * capacity)

            results.append(TurnoverOut(
                zone_id=zone_id,
                events_per_hour=turnover_rate,
                avg_duration_minutes=r["avg_dur"] or 0,
            ))
        return results
    finally:
        await db.close()


@router.get("/statistics/duration")
async def get_duration_distribution():
    db = await get_db()
    try:
        rows = await db.execute_fetchall(
            """SELECT
                CASE
                    WHEN duration_minutes < 30 THEN '0-30min'
                    WHEN duration_minutes < 60 THEN '30-60min'
                    WHEN duration_minutes < 120 THEN '1-2h'
                    WHEN duration_minutes < 240 THEN '2-4h'
                    ELSE '4h+'
                END as bucket,
                COUNT(*) as count
            FROM parking_events
            WHERE exit_time IS NOT NULL
            GROUP BY bucket
            ORDER BY MIN(duration_minutes)"""
        )
        return [dict(r) for r in rows]
    finally:
        await db.close()


@router.get("/statistics/heatmap/{floor_id}", response_model=list[ZoneHeatmapOut])
async def get_heatmap(floor_id: int):
    db = await get_db()
    try:
        zones = await db.execute_fetchall(
            "SELECT * FROM zones WHERE floor_id=?", (floor_id,)
        )
        results = []
        for z in zones:
            z = dict(z)
            stats = await db.execute_fetchall(
                "SELECT COUNT(*) as total, SUM(CASE WHEN status!='free' THEN 1 ELSE 0 END) as used FROM spots WHERE zone_id=?",
                (z["id"],),
            )
            s = dict(stats[0])
            total = s["total"] or 1
            results.append(ZoneHeatmapOut(
                zone_id=z["id"],
                utilization=(s["used"] or 0) / total,
                x=z["center_x"],
                y=z["center_y"],
                width=z["zone_width"],
                height=z["zone_height"],
            ))
        return results
    finally:
        await db.close()
