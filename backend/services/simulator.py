import asyncio
import random
import string
from datetime import datetime
from database import get_db
from services.recommendation import recommend_spot
from services.reservation import fulfill_reservation, expire_stale_reservations
from services.graph import garage_graph


class SimulationEngine:
    def __init__(self):
        self.running = False
        self.tick_count = 0
        self.speed_multiplier = 10.0
        self.arrival_rate = 0.5
        self.active_cars = 0
        self._task: asyncio.Task | None = None
        self._entry_nodes: list[int] = []
        self._elevator_nodes: list[int] = []
        self.last_car_paths: list[dict] = []

    def _find_special_nodes(self):
        self._entry_nodes = [
            nid for nid, n in garage_graph.nodes.items() if n.node_type == "entrance"
        ]
        self._elevator_nodes = [
            nid for nid, n in garage_graph.nodes.items() if n.node_type == "elevator"
        ]

    async def start(self, speed_multiplier: float = 10.0, arrival_rate: float = 0.5):
        if self.running:
            return
        self.running = True
        self.speed_multiplier = speed_multiplier
        self.arrival_rate = arrival_rate
        self._find_special_nodes()
        self._task = asyncio.create_task(self._run_loop())

    async def stop(self):
        self.running = False
        if self._task:
            self._task.cancel()
            self._task = None

    async def step(self):
        self._find_special_nodes()
        await self._tick()

    async def _run_loop(self):
        while self.running:
            await self._tick()
            await asyncio.sleep(1.0 / self.speed_multiplier)

    async def _tick(self):
        self.tick_count += 1
        self.last_car_paths = []
        await expire_stale_reservations()

        if random.random() < self.arrival_rate:
            await self._car_arrives()

        if random.random() < 0.3:
            await self._car_leaves()

        db = await get_db()
        try:
            rows = await db.execute_fetchall(
                "SELECT COUNT(*) as c FROM spots WHERE status='occupied'"
            )
            self.active_cars = dict(rows[0])["c"]
        finally:
            await db.close()

    async def _car_arrives(self):
        if not self._entry_nodes or not self._elevator_nodes:
            return

        entry = random.choice(self._entry_nodes)
        elevator = random.choice(self._elevator_nodes)

        # recommend_spot now creates reservation internally under lock
        result = await recommend_spot(entry, elevator)
        if not result:
            return

        plate = self._random_plate()
        # Fulfill the reservation that was created by recommend_spot
        reservation_id = result.get("reservation_id")
        if reservation_id:
            await fulfill_reservation(reservation_id, plate)

        # Store path for frontend animation
        self.last_car_paths.append({
            "path_coords": result["path_coords"],
            "eta_seconds": result["eta_seconds"],
            "spot_number": result["spot_number"],
        })

    async def _car_leaves(self):
        db = await get_db()
        try:
            occupied = await db.execute_fetchall(
                "SELECT * FROM spots WHERE status='occupied' ORDER BY RANDOM() LIMIT 1"
            )
            if not occupied:
                return
            spot = dict(occupied[0])
            await db.execute(
                "UPDATE spots SET status='free', license_plate=NULL, occupied_since=NULL WHERE id=?",
                (spot["id"],),
            )
            if spot["license_plate"]:
                await db.execute(
                    "UPDATE parking_events SET exit_time=datetime('now'), "
                    "duration_minutes=(julianday(datetime('now'))-julianday(entry_time))*1440 "
                    "WHERE spot_id=? AND license_plate=? AND exit_time IS NULL",
                    (spot["id"], spot["license_plate"]),
                )
            await db.commit()
        finally:
            await db.close()

    def _random_plate(self) -> str:
        letters = "".join(random.choices(string.ascii_uppercase, k=3))
        nums = "".join(random.choices(string.digits, k=4))
        return f"{letters}{nums}"


simulator = SimulationEngine()
