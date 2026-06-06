import heapq
from services.graph import GarageGraph
from utils.geometry import euclidean_distance


def astar_pedestrian(
    graph: GarageGraph,
    from_node: int,
    to_node: int,
) -> tuple[list[int], float]:
    """
    A* on the pedestrian-only graph.
    Uses stair edges for cross-floor navigation (never ramps).
    All lane edges are bidirectional for pedestrians.
    Cost = pure distance (no turn penalties for walking).
    """
    if from_node == to_node:
        return [from_node], 0.0

    if to_node not in graph.nodes:
        return [], float("inf")

    goal = graph.nodes[to_node]

    open_set = []
    heapq.heappush(open_set, (0.0, from_node))

    g_scores: dict[int, float] = {from_node: 0.0}
    came_from: dict[int, int] = {}
    closed: set[int] = set()

    while open_set:
        f_score, current = heapq.heappop(open_set)

        if current == to_node:
            path = _reconstruct(came_from, current)
            return path, g_scores[current]

        if current in closed:
            continue
        closed.add(current)

        for edge in graph.get_pedestrian_neighbors(current):
            neighbor = edge.to_node
            # Walking speed ~1.2 m/s; cost is distance
            new_g = g_scores[current] + edge.distance

            if neighbor in closed:
                continue
            if new_g < g_scores.get(neighbor, float("inf")):
                g_scores[neighbor] = new_g
                came_from[neighbor] = current
                n = graph.nodes[neighbor]
                h = euclidean_distance(n.x, n.y, goal.x, goal.y)
                heapq.heappush(open_set, (new_g + h, neighbor))

    return [], float("inf")


def compute_walk_time_seconds(distance: float) -> float:
    """Estimate walking time. Average pedestrian speed 1.2 m/s in garage."""
    return distance / 1.2


def _reconstruct(came_from: dict[int, int], current: int) -> list[int]:
    path = [current]
    while current in came_from:
        current = came_from[current]
        path.append(current)
    path.reverse()
    return path
