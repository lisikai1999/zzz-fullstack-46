import math


def bearing_between(x1: float, y1: float, x2: float, y2: float) -> float:
    dx = x2 - x1
    dy = y2 - y1
    angle = math.degrees(math.atan2(dx, -dy)) % 360
    return angle


def angular_difference(dir1: float, dir2: float) -> float:
    diff = abs(dir1 - dir2) % 360
    if diff > 180:
        diff = 360 - diff
    return diff


def turn_cost(incoming_dir: float, outgoing_dir: float) -> float:
    diff = angular_difference(incoming_dir, outgoing_dir)
    if diff <= 15:
        return 0.0
    elif diff <= 45:
        return 2.0
    elif diff <= 135:
        return 5.0
    elif diff <= 160:
        return 10.0
    else:
        return 20.0


def euclidean_distance(x1: float, y1: float, x2: float, y2: float) -> float:
    return math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)
