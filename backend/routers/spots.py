from fastapi import APIRouter, Query
from typing import Optional
from database import get_db
from models.schemas import SpotOut, SpotStatusUpdate, FloorStateOut, NodeOut, EdgeOut

router = APIRouter(tags=["spots"])


@router.get("/spots", response_model=list[SpotOut])
async def list_spots(
    floor_id: Optional[int] = Query(None),
    zone_id: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
):
    db = await get_db()
    try:
        query = "SELECT * FROM spots WHERE 1=1"
        params = []
        if floor_id:
            query += " AND floor_id=?"
            params.append(floor_id)
        if zone_id:
            query += " AND zone_id=?"
            params.append(zone_id)
        if status:
            query += " AND status=?"
            params.append(status)
        rows = await db.execute_fetchall(query, params)
        return [SpotOut(**dict(r)) for r in rows]
    finally:
        await db.close()


@router.get("/spots/{spot_id}", response_model=SpotOut)
async def get_spot(spot_id: int):
    db = await get_db()
    try:
        row = await db.execute_fetchall("SELECT * FROM spots WHERE id=?", (spot_id,))
        return SpotOut(**dict(row[0]))
    finally:
        await db.close()


@router.patch("/spots/{spot_id}/status")
async def update_spot_status(spot_id: int, update: SpotStatusUpdate):
    db = await get_db()
    try:
        if update.status == "occupied" and update.license_plate:
            await db.execute(
                "UPDATE spots SET status=?, license_plate=?, occupied_since=datetime('now') WHERE id=?",
                (update.status, update.license_plate, spot_id),
            )
        elif update.status == "free":
            await db.execute(
                "UPDATE spots SET status='free', license_plate=NULL, reserved_until=NULL, occupied_since=NULL WHERE id=?",
                (spot_id,),
            )
        else:
            await db.execute("UPDATE spots SET status=? WHERE id=?", (update.status, spot_id))
        await db.commit()
        return {"ok": True}
    finally:
        await db.close()


@router.get("/floors/{floor_id}/state", response_model=FloorStateOut)
async def get_floor_state(floor_id: int):
    db = await get_db()
    try:
        floor_row = await db.execute_fetchall("SELECT * FROM floors WHERE id=?", (floor_id,))
        f = dict(floor_row[0])

        spot_rows = await db.execute_fetchall("SELECT * FROM spots WHERE floor_id=?", (floor_id,))
        spots = [SpotOut(**dict(r)) for r in spot_rows]

        node_rows = await db.execute_fetchall("SELECT * FROM nodes WHERE floor_id=?", (floor_id,))
        nodes = [NodeOut(**dict(r)) for r in node_rows]

        node_ids = [n.id for n in nodes]
        if node_ids:
            placeholders = ",".join("?" * len(node_ids))
            edge_rows = await db.execute_fetchall(
                f"SELECT * FROM edges WHERE from_node_id IN ({placeholders}) OR to_node_id IN ({placeholders})",
                node_ids + node_ids,
            )
            edges = [EdgeOut(**dict(r)) for r in edge_rows]
        else:
            edges = []

        return FloorStateOut(
            floor_id=floor_id,
            name=f["name"],
            width=f["svg_width"],
            height=f["svg_height"],
            spots=spots,
            nodes=nodes,
            edges=edges,
        )
    finally:
        await db.close()


@router.get("/topology/floors")
async def list_floors():
    db = await get_db()
    try:
        rows = await db.execute_fetchall("SELECT * FROM floors")
        return [dict(r) for r in rows]
    finally:
        await db.close()


@router.get("/topology/graph/{floor_id}")
async def get_floor_graph(floor_id: int):
    db = await get_db()
    try:
        nodes = await db.execute_fetchall("SELECT * FROM nodes WHERE floor_id=?", (floor_id,))
        node_ids = [dict(n)["id"] for n in nodes]
        edges = []
        if node_ids:
            ph = ",".join("?" * len(node_ids))
            edges = await db.execute_fetchall(
                f"SELECT * FROM edges WHERE from_node_id IN ({ph})", node_ids
            )
        return {"nodes": [dict(n) for n in nodes], "edges": [dict(e) for e in edges]}
    finally:
        await db.close()
