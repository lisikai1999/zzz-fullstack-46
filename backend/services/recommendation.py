import asyncio
from database import get_db
from services.graph import garage_graph, GraphNode
from services.pathfinding import astar_vehicle, compute_eta_seconds, validate_path_oneway
from services.pedestrian import astar_pedestrian
from services.reservation import create_reservation
from utils.geometry import euclidean_distance, bearing_between

# Global lock to prevent concurrent recommendations from assigning the same spot
_recommendation_lock = asyncio.Lock()


async def get_zone_utilization() -> dict[str, float]:
    db = await get_db()
    try:
        zones = await db.execute_fetchall("SELECT * FROM zones")
        result = {}
        for z in zones:
            z = dict(z)
            count = await db.execute_fetchall(
                "SELECT COUNT(*) as c FROM spots WHERE zone_id=? AND status!='free'",
                (z["id"],),
            )
            occupied = dict(count[0])["c"]
            cap = z["capacity"] if z["capacity"] > 0 else 1
            result[z["id"]] = occupied / cap
        return result
    finally:
        await db.close()


def compute_zone_bias(utilization: dict[str, float], target: float = 0.8) -> dict[str, float]:
    bias = {}
    for zone_id, util in utilization.items():
        if util > target:
            bias[zone_id] = 1.0 + 2.0 * (util - target)
        else:
            bias[zone_id] = max(0.5, 1.0 - 0.5 * (target - util))
    return bias


async def get_spot_zone_map() -> dict[int, str]:
    db = await get_db()
    try:
        rows = await db.execute_fetchall("SELECT node_id, zone_id FROM spots")
        result = {}
        for r in rows:
            r = dict(r)
            result[r["node_id"]] = r["zone_id"]
        return result
    finally:
        await db.close()


async def recommend_spot(
    entry_node_id: int,
    target_elevator_id: int,
) -> dict | None:
    """
    Recommend a spot with pre-occupation lock to prevent race conditions.
    The lock ensures that between querying free spots and marking one as reserved,
    no other concurrent request can claim the same spot.
    """
    async with _recommendation_lock:
        return await _do_recommend(entry_node_id, target_elevator_id)


async def _do_recommend(
    entry_node_id: int,
    target_elevator_id: int,
) -> dict | None:
    db = await get_db()
    try:
        free_spots = await db.execute_fetchall(
            "SELECT * FROM spots WHERE status='free' ORDER BY RANDOM() LIMIT 50"
        )
        free_spots = [dict(s) for s in free_spots]
    finally:
        await db.close()

    if not free_spots:
        return None

    utilization = await get_zone_utilization()
    zone_bias = compute_zone_bias(utilization)
    spot_zones = await get_spot_zone_map()

    entry_node = garage_graph.nodes[entry_node_id]
    entry_dir = 90.0

    best_score = float("inf")
    best_result = None

    candidates = sorted(
        free_spots,
        key=lambda s: euclidean_distance(entry_node.x, entry_node.y, s["x"], s["y"]),
    )[:20]

    for spot in candidates:
        spot_node_id = spot["node_id"]
        vehicle_path, vehicle_cost, path_distance = astar_vehicle(
            garage_graph, entry_node_id, entry_dir, spot_node_id, zone_bias, spot_zones
        )
        if not vehicle_path:
            continue

        # Validate that path doesn't violate one-way constraints
        if not validate_path_oneway(garage_graph, vehicle_path):
            continue

        ped_path, ped_dist = astar_pedestrian(garage_graph, spot_node_id, target_elevator_id)

        score = 0.7 * vehicle_cost + 0.3 * ped_dist

        zone_util = utilization.get(spot["zone_id"], 0)
        if zone_util > 0.9:
            score *= 1.5

        if score < best_score:
            best_score = score
            # Compute realistic ETA based on path distance and speed model
            eta = compute_eta_seconds(garage_graph, vehicle_path)
            path_coords = [
                {"x": garage_graph.nodes[nid].x, "y": garage_graph.nodes[nid].y}
                for nid in vehicle_path
            ]
            best_result = {
                "spot_id": spot["id"],
                "spot_number": spot["spot_number"],
                "floor_id": spot["floor_id"],
                "path_nodes": vehicle_path,
                "path_coords": path_coords,
                "total_cost": vehicle_cost,
                "path_distance": path_distance,
                "eta_seconds": eta,
            }

    # Create reservation inside the lock to guarantee atomicity
    if best_result:
        reservation_id = await create_reservation(best_result["spot_id"], "guest")
        best_result["reservation_id"] = reservation_id

    return best_result
