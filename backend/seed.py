import math
import aiosqlite
from config import DB_PATH


async def seed_garage():
    db = await aiosqlite.connect(str(DB_PATH))
    db.row_factory = aiosqlite.Row
    try:
        existing = await db.execute_fetchall("SELECT id FROM floors")
        if existing:
            return
        await _seed_floors(db)
        await _seed_topology(db)
        await db.commit()
    finally:
        await db.close()


async def _seed_floors(db: aiosqlite.Connection):
    floors = [(1, "B1", 200.0, 120.0), (2, "B2", 200.0, 120.0), (3, "B3", 200.0, 120.0)]
    await db.executemany("INSERT INTO floors VALUES (?,?,?,?)", floors)


async def _seed_topology(db: aiosqlite.Connection):
    node_id_counter = [0]

    async def add_node(floor_id, x, y, node_type, label=None):
        node_id_counter[0] += 1
        nid = node_id_counter[0]
        await db.execute(
            "INSERT INTO nodes (id, floor_id, x, y, node_type, label) VALUES (?,?,?,?,?,?)",
            (nid, floor_id, x, y, node_type, label),
        )
        return nid

    edge_id_counter = [0]

    async def add_edge(from_id, to_id, distance, direction, edge_type, is_ped=0, is_oneway=0, speed=10.0):
        edge_id_counter[0] += 1
        await db.execute(
            "INSERT INTO edges (id, from_node_id, to_node_id, distance, direction, edge_type, speed_limit, is_pedestrian, is_oneway) "
            "VALUES (?,?,?,?,?,?,?,?,?)",
            (edge_id_counter[0], from_id, to_id, distance, direction, edge_type, speed, is_ped, is_oneway),
        )

    def bearing(x1, y1, x2, y2):
        dx = x2 - x1
        dy = y2 - y1
        angle = math.degrees(math.atan2(dx, -dy)) % 360
        return angle

    def dist(x1, y1, x2, y2):
        return math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)

    ramp_nodes = {}
    elevator_nodes = {}
    entrance_nodes = {}
    stair_nodes = {}

    for floor_id in [1, 2, 3]:
        floor_name = f"B{floor_id}"
        main_y_top = 20.0
        main_y_bot = 100.0
        num_cols = 8
        col_spacing = 22.0
        start_x = 15.0

        col_nodes_top = []
        col_nodes_bot = []

        for c in range(num_cols):
            x = start_x + c * col_spacing
            nt = await add_node(floor_id, x, main_y_top, "intersection", f"{floor_name}-T{c}")
            nb = await add_node(floor_id, x, main_y_bot, "intersection", f"{floor_name}-B{c}")
            col_nodes_top.append(nt)
            col_nodes_bot.append(nb)

        # Main aisles: STRICTLY one-way, no reverse edge
        # Top aisle: east-bound only (left to right)
        for c in range(num_cols - 1):
            await add_edge(
                col_nodes_top[c], col_nodes_top[c + 1],
                col_spacing, 90.0, "lane", is_oneway=1, speed=15.0,
            )
        # Bottom aisle: west-bound only (right to left)
        for c in range(num_cols - 1):
            await add_edge(
                col_nodes_bot[c + 1], col_nodes_bot[c],
                col_spacing, 270.0, "lane", is_oneway=1, speed=15.0,
            )

        # Cross-aisles (vertical): bidirectional for vehicles, lower speed
        for c in range(num_cols):
            x = start_x + c * col_spacing
            d = dist(x, main_y_top, x, main_y_bot)
            await add_edge(col_nodes_top[c], col_nodes_bot[c], d, 180.0, "lane", speed=8.0)
            await add_edge(col_nodes_bot[c], col_nodes_top[c], d, 0.0, "lane", speed=8.0)

        zones_config = [
            (f"{floor_name}-A", 0, 2),
            (f"{floor_name}-B", 2, 4),
            (f"{floor_name}-C", 4, 6),
            (f"{floor_name}-D", 6, 8),
        ]

        spot_counter = 0
        for zone_id, col_start, col_end in zones_config:
            zone_spots = []
            for c in range(col_start, col_end):
                x_base = start_x + c * col_spacing
                for row in range(6):
                    for side in [0, 1]:
                        spot_counter += 1
                        spot_y = main_y_top + 10 + row * 12
                        spot_x = x_base + (3.5 if side == 0 else -3.5)
                        rotation = 0.0

                        closest_top = col_nodes_top[c]
                        closest_bot = col_nodes_bot[c]
                        if spot_y < (main_y_top + main_y_bot) / 2:
                            nearest_node = closest_top
                        else:
                            nearest_node = closest_bot

                        spot_num = f"{floor_name}-{zone_id[-1]}-{spot_counter:03d}"
                        await db.execute(
                            "INSERT INTO spots (floor_id, zone_id, spot_number, node_id, x, y, width, height, rotation, status) "
                            "VALUES (?,?,?,?,?,?,?,?,?,?)",
                            (floor_id, zone_id, spot_num, nearest_node, spot_x, spot_y, 2.5, 5.0, rotation, "free"),
                        )
                        zone_spots.append((spot_x, spot_y))

            if zone_spots:
                cx = sum(s[0] for s in zone_spots) / len(zone_spots)
                cy = sum(s[1] for s in zone_spots) / len(zone_spots)
                zw = max(s[0] for s in zone_spots) - min(s[0] for s in zone_spots) + 5
                zh = max(s[1] for s in zone_spots) - min(s[1] for s in zone_spots) + 5
            else:
                cx, cy, zw, zh = 0, 0, 0, 0
            await db.execute(
                "INSERT INTO zones (id, floor_id, name, capacity, center_x, center_y, zone_width, zone_height) VALUES (?,?,?,?,?,?,?,?)",
                (zone_id, floor_id, f"Zone {zone_id[-1]}", len(zone_spots), cx, cy, zw, zh),
            )

        # Elevators: connect with both vehicle access lane and pedestrian walkway
        elev_positions = [(45.0, 10.0), (110.0, 10.0), (170.0, 10.0)]
        for i, (ex, ey) in enumerate(elev_positions):
            en = await add_node(floor_id, ex, ey, "elevator", f"{floor_name}-Elev{i+1}")
            elevator_nodes.setdefault(floor_id, []).append(en)
            closest_col = min(range(num_cols), key=lambda c: abs(start_x + c * col_spacing - ex))
            d = dist(ex, ey, start_x + closest_col * col_spacing, main_y_top)
            b = bearing(start_x + closest_col * col_spacing, main_y_top, ex, ey)
            b2 = bearing(ex, ey, start_x + closest_col * col_spacing, main_y_top)
            # Vehicle can drive to elevator drop-off area (low speed)
            await add_edge(col_nodes_top[closest_col], en, d, b, "lane", speed=5.0)
            await add_edge(en, col_nodes_top[closest_col], d, b2, "lane", speed=5.0)
            # Pedestrian connection (for walking navigation)
            await add_edge(col_nodes_top[closest_col], en, d, b, "pedestrian", is_ped=1)
            await add_edge(en, col_nodes_top[closest_col], d, b2, "pedestrian", is_ped=1)

        # Stairs: pedestrian cross-floor connection (near elevators)
        stair_positions = [(48.0, 12.0), (113.0, 12.0), (173.0, 12.0)]
        for i, (sx, sy) in enumerate(stair_positions):
            sn = await add_node(floor_id, sx, sy, "stair", f"{floor_name}-Stair{i+1}")
            stair_nodes.setdefault(floor_id, []).append(sn)
            # Connect stair to nearest elevator node on same floor
            elev_node = elevator_nodes[floor_id][i]
            d = dist(sx, sy, ex, ey)
            await add_edge(sn, elev_node, 3.0, 0.0, "pedestrian", is_ped=1)
            await add_edge(elev_node, sn, 3.0, 180.0, "pedestrian", is_ped=1)

        # Ramps: vehicle-only, one-way per direction
        ramp_x_1 = 30.0
        ramp_x_2 = 160.0
        rn1 = await add_node(floor_id, ramp_x_1, 110.0, "ramp", f"{floor_name}-Ramp1")
        rn2 = await add_node(floor_id, ramp_x_2, 110.0, "ramp", f"{floor_name}-Ramp2")
        ramp_nodes.setdefault(floor_id, []).append(rn1)
        ramp_nodes.setdefault(floor_id, []).append(rn2)

        closest_col_r1 = min(range(num_cols), key=lambda c: abs(start_x + c * col_spacing - ramp_x_1))
        closest_col_r2 = min(range(num_cols), key=lambda c: abs(start_x + c * col_spacing - ramp_x_2))
        d1 = dist(start_x + closest_col_r1 * col_spacing, main_y_bot, ramp_x_1, 110.0)
        d2 = dist(start_x + closest_col_r2 * col_spacing, main_y_bot, ramp_x_2, 110.0)
        await add_edge(col_nodes_bot[closest_col_r1], rn1, d1, 180.0, "lane", speed=5.0)
        await add_edge(rn1, col_nodes_bot[closest_col_r1], d1, 0.0, "lane", speed=5.0)
        await add_edge(col_nodes_bot[closest_col_r2], rn2, d2, 180.0, "lane", speed=5.0)
        await add_edge(rn2, col_nodes_bot[closest_col_r2], d2, 0.0, "lane", speed=5.0)

        # Entrances on B1 only: vehicle access edges
        if floor_id == 1:
            en1 = await add_node(floor_id, 5.0, 60.0, "entrance", "Entrance-1")
            en2 = await add_node(floor_id, 195.0, 60.0, "entrance", "Entrance-2")
            entrance_nodes[1] = en1
            entrance_nodes[2] = en2
            d = dist(5.0, 60.0, start_x, main_y_top)
            # Entry is one-way in, exit is one-way out
            await add_edge(en1, col_nodes_top[0], d, bearing(5.0, 60.0, start_x, main_y_top), "lane", is_oneway=1, speed=10.0)
            await add_edge(col_nodes_bot[0], en1, d, bearing(start_x, main_y_bot, 5.0, 60.0), "lane", is_oneway=1, speed=10.0)
            d2 = dist(195.0, 60.0, start_x + (num_cols - 1) * col_spacing, main_y_top)
            await add_edge(en2, col_nodes_top[-1], d2, bearing(195.0, 60.0, start_x + (num_cols - 1) * col_spacing, main_y_top), "lane", is_oneway=1, speed=10.0)
            await add_edge(col_nodes_bot[-1], en2, d2, bearing(start_x + (num_cols - 1) * col_spacing, main_y_bot, 195.0, 60.0), "lane", is_oneway=1, speed=10.0)

    # Inter-floor connections: ramps for vehicles, stairs for pedestrians
    for floor_id in [1, 2]:
        next_floor = floor_id + 1
        ramps_current = ramp_nodes[floor_id]
        ramps_next = ramp_nodes[next_floor]
        # Ramp1: down only, Ramp2: up only (one-way ramps)
        await add_edge(ramps_current[0], ramps_next[0], 25.0, 180.0, "ramp_down", is_oneway=1, speed=5.0)
        await add_edge(ramps_next[1], ramps_current[1], 25.0, 0.0, "ramp_up", is_oneway=1, speed=5.0)

        # Stairs: pedestrian connections between floors
        stairs_current = stair_nodes[floor_id]
        stairs_next = stair_nodes[next_floor]
        for sc, sn in zip(stairs_current, stairs_next):
            await add_edge(sc, sn, 8.0, 180.0, "stair", is_ped=1)
            await add_edge(sn, sc, 8.0, 0.0, "stair", is_ped=1)
