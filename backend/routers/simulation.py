from fastapi import APIRouter
from models.schemas import SimulationConfig, SimulationStatus
from services.simulator import simulator

router = APIRouter(tags=["simulation"])


@router.post("/simulation/start")
async def start_simulation(config: SimulationConfig = SimulationConfig()):
    await simulator.start(config.speed_multiplier, config.arrival_rate)
    return {"ok": True, "message": "Simulation started"}


@router.post("/simulation/stop")
async def stop_simulation():
    await simulator.stop()
    return {"ok": True, "message": "Simulation stopped"}


@router.get("/simulation/status", response_model=SimulationStatus)
async def simulation_status():
    return SimulationStatus(
        running=simulator.running,
        tick_count=simulator.tick_count,
        active_cars=simulator.active_cars,
        speed_multiplier=simulator.speed_multiplier,
    )


@router.post("/simulation/step")
async def simulation_step():
    await simulator.step()
    return {
        "ok": True,
        "tick": simulator.tick_count,
        "new_cars": simulator.last_car_paths,
    }
