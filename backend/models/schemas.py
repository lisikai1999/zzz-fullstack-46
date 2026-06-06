from pydantic import BaseModel
from typing import Optional


class SpotOut(BaseModel):
    id: int
    floor_id: int
    zone_id: str
    spot_number: str
    node_id: int
    x: float
    y: float
    width: float
    height: float
    rotation: float
    status: str
    license_plate: Optional[str] = None
    occupied_since: Optional[str] = None


class SpotStatusUpdate(BaseModel):
    status: str
    license_plate: Optional[str] = None


class NodeOut(BaseModel):
    id: int
    floor_id: int
    x: float
    y: float
    node_type: str
    label: Optional[str] = None


class EdgeOut(BaseModel):
    id: int
    from_node_id: int
    to_node_id: int
    distance: float
    direction: float
    edge_type: str
    is_pedestrian: int
    is_oneway: int = 0


class FloorStateOut(BaseModel):
    floor_id: int
    name: str
    width: float
    height: float
    spots: list[SpotOut]
    nodes: list[NodeOut]
    edges: list[EdgeOut]


class GuidanceRequest(BaseModel):
    entry_node_id: int
    target_elevator_id: int


class GuidanceResponse(BaseModel):
    spot_id: int
    spot_number: str
    floor_id: int
    path_nodes: list[int]
    path_coords: list[dict]
    total_cost: float
    path_distance: float = 0.0
    eta_seconds: float
    reservation_id: Optional[int] = None


class BatchCarRequest(BaseModel):
    car_id: str
    entry_node_id: int
    target_elevator_id: int


class BatchAllocationRequest(BaseModel):
    cars: list[BatchCarRequest]


class CarFindRequest(BaseModel):
    from_node_id: int
    to_spot_id: int


class CarFindResponse(BaseModel):
    spot_id: int
    spot_number: str
    floor_id: int
    path_nodes: list[int]
    path_coords: list[dict]
    distance: float


class SimulationConfig(BaseModel):
    speed_multiplier: float = 10.0
    arrival_rate: float = 0.5


class SimulationStatus(BaseModel):
    running: bool
    tick_count: int
    active_cars: int
    speed_multiplier: float


class OccupancyOut(BaseModel):
    floor_id: int
    zone_id: str
    total: int
    occupied: int
    reserved: int
    free: int
    utilization: float


class TurnoverOut(BaseModel):
    zone_id: str
    events_per_hour: float
    avg_duration_minutes: float


class ZoneHeatmapOut(BaseModel):
    zone_id: str
    utilization: float
    x: float
    y: float
    width: float
    height: float
