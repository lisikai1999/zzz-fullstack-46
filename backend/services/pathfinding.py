import heapq
from services.graph import GarageGraph, GraphEdge
from utils.geometry import turn_cost, euclidean_distance

RAMP_EXTRA_COST = 15.0


def astar_vehicle(
    graph: GarageGraph,
    start_node: int,
    start_direction: float,
    goal_node: int,
    zone_bias: dict[str, float] | None = None,
    spot_zones: dict[int, str] | None = None,
) -> tuple[list[int], float, float]:
    """
    A* with turn penalties on directed vehicle graph.
    Returns (path, total_cost, path_distance_meters).
    Only traverses edges present in the directed adjacency list — one-way
    constraints are enforced by graph structure (no reverse edges for one-way lanes).
    """
    if start_node == goal_node:
        return [start_node], 0.0, 0.0

    goal = graph.nodes[goal_node]

    open_set = []
    heapq.heappush(open_set, (0.0, start_node, start_direction))

    g_scores: dict[tuple[int, float], float] = {(start_node, start_direction): 0.0}
    dist_scores: dict[tuple[int, float], float] = {(start_node, start_direction): 0.0}
    came_from: dict[tuple[int, float], tuple[int, float]] = {}
    closed: set[tuple[int, float]] = set()

    while open_set:
        f_score, current_node, current_dir = heapq.heappop(open_set)
        state = (current_node, current_dir)

        if current_node == goal_node:
            path = _reconstruct_path(came_from, state, start_node, start_direction)
            return path, g_scores[state], dist_scores[state]

        if state in closed:
            continue
        closed.add(state)

        for edge in graph.get_neighbors(current_node):
            neighbor = edge.to_node
            t_cost = turn_cost(current_dir, edge.direction)
            edge_cost = edge.distance + t_cost

            if edge.edge_type in ("ramp_up", "ramp_down"):
                edge_cost += RAMP_EXTRA_COST

            if zone_bias and spot_zones:
                zone = spot_zones.get(neighbor)
                if zone and zone in zone_bias:
                    edge_cost *= zone_bias[zone]

            new_g = g_scores[state] + edge_cost
            new_dist = dist_scores[state] + edge.distance
            neighbor_state = (neighbor, edge.direction)

            if neighbor_state in closed:
                continue

            if new_g < g_scores.get(neighbor_state, float("inf")):
                g_scores[neighbor_state] = new_g
                dist_scores[neighbor_state] = new_dist
                came_from[neighbor_state] = state
                n_node = graph.nodes[neighbor]
                h = euclidean_distance(n_node.x, n_node.y, goal.x, goal.y)
                heapq.heappush(open_set, (new_g + h, neighbor, edge.direction))

    return [], float("inf"), 0.0


def compute_eta_seconds(graph: GarageGraph, path: list[int]) -> float:
    """
    Estimate arrival time based on path distance and per-edge speed limits.
    Accounts for acceleration/deceleration at turns and ramps.
    """
    if len(path) < 2:
        return 0.0

    total_time = 0.0
    TURN_DECEL_FACTOR = 0.6
    RAMP_DECEL_FACTOR = 0.4

    prev_dir = None
    for i in range(len(path) - 1):
        from_node = path[i]
        to_node = path[i + 1]
        edge_found = None
        for edge in graph.get_neighbors(from_node):
            if edge.to_node == to_node:
                edge_found = edge
                break
        if not edge_found:
            continue

        speed_ms = edge_found.speed_limit * 1000.0 / 3600.0

        # Deceleration for turns
        if prev_dir is not None:
            from utils.geometry import angular_difference
            angle_diff = angular_difference(prev_dir, edge_found.direction)
            if angle_diff > 45:
                speed_ms *= TURN_DECEL_FACTOR
            elif angle_diff > 15:
                speed_ms *= 0.8

        # Deceleration for ramps
        if edge_found.edge_type in ("ramp_up", "ramp_down"):
            speed_ms *= RAMP_DECEL_FACTOR

        segment_time = edge_found.distance / max(speed_ms, 0.5)
        total_time += segment_time
        prev_dir = edge_found.direction

    # Add startup delay (gear engagement, looking for path)
    total_time += 3.0
    return total_time


def validate_path_oneway(graph: GarageGraph, path: list[int]) -> bool:
    """Verify every edge in the path exists in the directed vehicle graph."""
    for i in range(len(path) - 1):
        if not graph.is_valid_vehicle_traversal(path[i], path[i + 1]):
            return False
    return True


def _reconstruct_path(
    came_from: dict, current: tuple, start_node: int, start_dir: float
) -> list[int]:
    path = [current[0]]
    while current in came_from:
        current = came_from[current]
        path.append(current[0])
    path.reverse()
    return path
