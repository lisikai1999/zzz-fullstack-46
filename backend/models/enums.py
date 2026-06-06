from enum import Enum


class SpotStatus(str, Enum):
    FREE = "free"
    OCCUPIED = "occupied"
    RESERVED = "reserved"


class NodeType(str, Enum):
    INTERSECTION = "intersection"
    SPOT_ENTRY = "spot_entry"
    RAMP = "ramp"
    ENTRANCE = "entrance"
    ELEVATOR = "elevator"


class EdgeType(str, Enum):
    LANE = "lane"
    RAMP_UP = "ramp_up"
    RAMP_DOWN = "ramp_down"
    PEDESTRIAN = "pedestrian"
