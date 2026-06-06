from fastapi import APIRouter
from models.schemas import GuidanceRequest, GuidanceResponse, BatchAllocationRequest
from services.recommendation import recommend_spot
from services.reservation import create_reservation
from services.allocation import allocate_batch

router = APIRouter(tags=["guidance"])


@router.post("/guidance/recommend", response_model=GuidanceResponse)
async def recommend(req: GuidanceRequest):
    result = await recommend_spot(req.entry_node_id, req.target_elevator_id)
    if not result:
        return GuidanceResponse(
            spot_id=0, spot_number="", floor_id=0,
            path_nodes=[], path_coords=[], total_cost=0, eta_seconds=0,
            path_distance=0,
        )
    # Reservation is created inside recommend_spot under the lock
    # to prevent race conditions
    return GuidanceResponse(
        spot_id=result["spot_id"],
        spot_number=result["spot_number"],
        floor_id=result["floor_id"],
        path_nodes=result["path_nodes"],
        path_coords=result["path_coords"],
        total_cost=result["total_cost"],
        eta_seconds=result["eta_seconds"],
        path_distance=result["path_distance"],
        reservation_id=result.get("reservation_id"),
    )


@router.post("/guidance/allocate-batch")
async def batch_allocate(req: BatchAllocationRequest):
    cars = [c.model_dump() for c in req.cars]
    results = await allocate_batch(cars)
    return results
