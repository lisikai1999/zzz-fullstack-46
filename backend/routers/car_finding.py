from fastapi import APIRouter, HTTPException
from models.schemas import CarFindRequest, CarFindResponse
from services.graph import garage_graph
from services.pedestrian import astar_pedestrian
from database import get_db

router = APIRouter(tags=["car-finding"])


@router.get("/car-finding/by-plate/{plate}")
async def find_by_plate(plate: str):
    db = await get_db()
    try:
        rows = await db.execute_fetchall(
            "SELECT * FROM spots WHERE license_plate=? AND status='occupied'", (plate,)
        )
        if not rows:
            raise HTTPException(status_code=404, detail="Car not found")
        spot = dict(rows[0])
        return {
            "spot_id": spot["id"],
            "spot_number": spot["spot_number"],
            "floor_id": spot["floor_id"],
            "node_id": spot["node_id"],
            "x": spot["x"],
            "y": spot["y"],
        }
    finally:
        await db.close()


@router.get("/car-finding/by-spot/{spot_number}")
async def find_by_spot_number(spot_number: str):
    db = await get_db()
    try:
        rows = await db.execute_fetchall(
            "SELECT * FROM spots WHERE spot_number=?", (spot_number,)
        )
        if not rows:
            raise HTTPException(status_code=404, detail="Spot not found")
        spot = dict(rows[0])
        return {
            "spot_id": spot["id"],
            "spot_number": spot["spot_number"],
            "floor_id": spot["floor_id"],
            "node_id": spot["node_id"],
            "x": spot["x"],
            "y": spot["y"],
            "status": spot["status"],
            "license_plate": spot["license_plate"],
        }
    finally:
        await db.close()


@router.post("/car-finding/navigate", response_model=CarFindResponse)
async def navigate_to_car(req: CarFindRequest):
    db = await get_db()
    try:
        rows = await db.execute_fetchall("SELECT * FROM spots WHERE id=?", (req.to_spot_id,))
        if not rows:
            raise HTTPException(status_code=404, detail="Spot not found")
        spot = dict(rows[0])
    finally:
        await db.close()

    path, distance = astar_pedestrian(garage_graph, req.from_node_id, spot["node_id"])
    path_coords = [
        {"x": garage_graph.nodes[nid].x, "y": garage_graph.nodes[nid].y}
        for nid in path
    ]
    return CarFindResponse(
        spot_id=spot["id"],
        spot_number=spot["spot_number"],
        floor_id=spot["floor_id"],
        path_nodes=path,
        path_coords=path_coords,
        distance=distance,
    )
