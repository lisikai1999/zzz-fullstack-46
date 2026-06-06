import asyncio
import numpy as np
from services.graph import garage_graph
from services.pathfinding import astar_vehicle, compute_eta_seconds, validate_path_oneway
from services.pedestrian import astar_pedestrian
from services.recommendation import get_zone_utilization, compute_zone_bias, get_spot_zone_map, _recommendation_lock
from services.reservation import create_reservation
from utils.geometry import euclidean_distance
from database import get_db


async def allocate_batch(cars: list[dict]) -> list[dict]:
    """
    Batch allocation with lock to prevent spot conflicts between concurrent requests.
    Uses Hungarian algorithm for small batches, greedy for larger ones.
    """
    async with _recommendation_lock:
        return await _do_allocate(cars)


async def _do_allocate(cars: list[dict]) -> list[dict]:
    db = await get_db()
    try:
        free_spots = await db.execute_fetchall("SELECT * FROM spots WHERE status='free'")
        free_spots = [dict(s) for s in free_spots]
    finally:
        await db.close()

    if not free_spots or not cars:
        return []

    utilization = await get_zone_utilization()
    zone_bias = compute_zone_bias(utilization)
    spot_zones = await get_spot_zone_map()

    n_cars = len(cars)
    n_spots = min(len(free_spots), n_cars * 5)
    candidates = free_spots[:n_spots]

    cost_matrix = np.full((n_cars, n_spots), 1e9)
    path_cache = {}

    for i, car in enumerate(cars):
        entry_node = car["entry_node_id"]
        elevator_node = car["target_elevator_id"]
        entry = garage_graph.nodes[entry_node]

        sorted_spots = sorted(
            enumerate(candidates),
            key=lambda s: euclidean_distance(entry.x, entry.y, s[1]["x"], s[1]["y"]),
        )[:10]

        for j, spot in sorted_spots:
            vehicle_path, vehicle_cost, path_dist = astar_vehicle(
                garage_graph, entry_node, 90.0, spot["node_id"], zone_bias, spot_zones
            )
            if not vehicle_path:
                continue
            if not validate_path_oneway(garage_graph, vehicle_path):
                continue
            ped_path, ped_dist = astar_pedestrian(garage_graph, spot["node_id"], elevator_node)
            score = 0.7 * vehicle_cost + 0.3 * ped_dist
            cost_matrix[i][j] = score
            path_cache[(i, j)] = (vehicle_path, vehicle_cost, path_dist)

    results = []
    assigned_spots = set()

    if n_cars <= 5:
        try:
            from scipy.optimize import linear_sum_assignment
            row_ind, col_ind = linear_sum_assignment(cost_matrix)
            for i, j in zip(row_ind, col_ind):
                if cost_matrix[i][j] >= 1e9:
                    continue
                assigned_spots.add(j)
                spot = candidates[j]
                path, cost, path_dist = path_cache.get((i, j), ([], 0, 0))
                reservation_id = await create_reservation(spot["id"], cars[i]["car_id"])
                eta = compute_eta_seconds(garage_graph, path)
                path_coords = [
                    {"x": garage_graph.nodes[nid].x, "y": garage_graph.nodes[nid].y}
                    for nid in path
                ]
                results.append({
                    "car_id": cars[i]["car_id"],
                    "spot_id": spot["id"],
                    "spot_number": spot["spot_number"],
                    "floor_id": spot["floor_id"],
                    "path_nodes": path,
                    "path_coords": path_coords,
                    "total_cost": cost,
                    "path_distance": path_dist,
                    "eta_seconds": eta,
                    "reservation_id": reservation_id,
                })
        except ImportError:
            pass

    if not results:
        pairs = []
        for i in range(n_cars):
            for j in range(n_spots):
                if cost_matrix[i][j] < 1e9:
                    pairs.append((cost_matrix[i][j], i, j))
        pairs.sort()

        assigned_cars = set()
        assigned_spots = set()
        for score, i, j in pairs:
            if i in assigned_cars or j in assigned_spots:
                continue
            assigned_cars.add(i)
            assigned_spots.add(j)
            spot = candidates[j]
            path, cost, path_dist = path_cache.get((i, j), ([], 0, 0))
            reservation_id = await create_reservation(spot["id"], cars[i]["car_id"])
            eta = compute_eta_seconds(garage_graph, path)
            path_coords = [
                {"x": garage_graph.nodes[nid].x, "y": garage_graph.nodes[nid].y}
                for nid in path
            ]
            results.append({
                "car_id": cars[i]["car_id"],
                "spot_id": spot["id"],
                "spot_number": spot["spot_number"],
                "floor_id": spot["floor_id"],
                "path_nodes": path,
                "path_coords": path_coords,
                "total_cost": cost,
                "path_distance": path_dist,
                "eta_seconds": eta,
                "reservation_id": reservation_id,
            })

    return results
