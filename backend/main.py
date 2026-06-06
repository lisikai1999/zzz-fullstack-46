from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database import init_db
from seed import seed_garage
from services.graph import garage_graph
from routers import spots, guidance, car_finding, simulation, statistics


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    await seed_garage()
    await garage_graph.load_from_db()
    yield


app = FastAPI(title="Smart Parking Guidance System", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(spots.router, prefix="/api")
app.include_router(guidance.router, prefix="/api")
app.include_router(car_finding.router, prefix="/api")
app.include_router(simulation.router, prefix="/api")
app.include_router(statistics.router, prefix="/api")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8001, reload=True)
