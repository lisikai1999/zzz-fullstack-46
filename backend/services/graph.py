from dataclasses import dataclass, field
from database import get_db


@dataclass
class GraphNode:
    id: int
    floor_id: int
    x: float
    y: float
    node_type: str
    label: str = ""


@dataclass
class GraphEdge:
    id: int
    from_node: int
    to_node: int
    distance: float
    direction: float
    edge_type: str
    speed_limit: float = 10.0
    is_pedestrian: int = 0
    is_oneway: int = 0


@dataclass
class GarageGraph:
    nodes: dict[int, GraphNode] = field(default_factory=dict)
    adjacency: dict[int, list[GraphEdge]] = field(default_factory=dict)
    pedestrian_adjacency: dict[int, list[GraphEdge]] = field(default_factory=dict)
    _edge_set: set = field(default_factory=set)

    async def load_from_db(self):
        self.nodes.clear()
        self.adjacency.clear()
        self.pedestrian_adjacency.clear()
        self._edge_set.clear()

        db = await get_db()
        try:
            node_rows = await db.execute_fetchall("SELECT * FROM nodes")
            for r in node_rows:
                n = dict(r)
                self.nodes[n["id"]] = GraphNode(
                    id=n["id"],
                    floor_id=n["floor_id"],
                    x=n["x"],
                    y=n["y"],
                    node_type=n["node_type"],
                    label=n["label"] or "",
                )
                self.adjacency.setdefault(n["id"], [])
                self.pedestrian_adjacency.setdefault(n["id"], [])

            edge_rows = await db.execute_fetchall("SELECT * FROM edges")
            for r in edge_rows:
                e = dict(r)
                edge = GraphEdge(
                    id=e["id"],
                    from_node=e["from_node_id"],
                    to_node=e["to_node_id"],
                    distance=e["distance"],
                    direction=e["direction"],
                    edge_type=e["edge_type"],
                    speed_limit=e["speed_limit"],
                    is_pedestrian=e["is_pedestrian"],
                    is_oneway=e.get("is_oneway", 0),
                )

                # Vehicle graph: strictly directed, only add the forward edge
                if edge.edge_type not in ("pedestrian", "stair"):
                    self.adjacency[edge.from_node].append(edge)
                    self._edge_set.add((edge.from_node, edge.to_node))

                # Pedestrian graph: exclude ramps (pedestrians use stairs)
                if edge.edge_type in ("ramp_up", "ramp_down"):
                    continue

                # Pedestrian edges: bidirectional for all walkable edges
                if edge.edge_type in ("pedestrian", "stair"):
                    self.pedestrian_adjacency[edge.from_node].append(edge)
                    reverse = GraphEdge(
                        id=edge.id,
                        from_node=edge.to_node,
                        to_node=edge.from_node,
                        distance=edge.distance,
                        direction=(edge.direction + 180) % 360,
                        edge_type=edge.edge_type,
                        speed_limit=edge.speed_limit,
                        is_pedestrian=1,
                        is_oneway=0,
                    )
                    self.pedestrian_adjacency[edge.to_node].append(reverse)
                else:
                    # Lanes: pedestrians can walk both ways
                    self.pedestrian_adjacency[edge.from_node].append(edge)
                    reverse = GraphEdge(
                        id=edge.id,
                        from_node=edge.to_node,
                        to_node=edge.from_node,
                        distance=edge.distance,
                        direction=(edge.direction + 180) % 360,
                        edge_type=edge.edge_type,
                        speed_limit=edge.speed_limit,
                        is_pedestrian=1,
                        is_oneway=0,
                    )
                    self.pedestrian_adjacency[edge.to_node].append(reverse)
        finally:
            await db.close()

    def get_neighbors(self, node_id: int) -> list[GraphEdge]:
        return self.adjacency.get(node_id, [])

    def get_pedestrian_neighbors(self, node_id: int) -> list[GraphEdge]:
        return self.pedestrian_adjacency.get(node_id, [])

    def is_valid_vehicle_traversal(self, from_node: int, to_node: int) -> bool:
        return (from_node, to_node) in self._edge_set

    def get_path_distance(self, path: list[int]) -> float:
        """Sum actual edge distances along path, excluding penalties."""
        total = 0.0
        for i in range(len(path) - 1):
            for edge in self.adjacency.get(path[i], []):
                if edge.to_node == path[i + 1]:
                    total += edge.distance
                    break
        return total

    def get_path_speed_estimate(self, path: list[int]) -> float:
        """Weighted average speed along path in m/s."""
        total_dist = 0.0
        total_time = 0.0
        for i in range(len(path) - 1):
            for edge in self.adjacency.get(path[i], []):
                if edge.to_node == path[i + 1]:
                    total_dist += edge.distance
                    speed_ms = edge.speed_limit * 1000 / 3600
                    total_time += edge.distance / speed_ms
                    break
        return total_time


garage_graph = GarageGraph()
