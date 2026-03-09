from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .auth import require_auth
from .database import init_db
from .routers import assets, auth, dashboard, employees, stock


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="AssetFlow Desk API",
    version="0.5.0",
    description="API for AssetFlow Desk, covering IT asset and inventory management.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


protected_dependencies = [Depends(require_auth)]

app.include_router(auth.router, prefix="/api")
app.include_router(dashboard.router, prefix="/api", dependencies=protected_dependencies)
app.include_router(stock.router, prefix="/api", dependencies=protected_dependencies)
app.include_router(assets.router, prefix="/api", dependencies=protected_dependencies)
app.include_router(employees.router, prefix="/api", dependencies=protected_dependencies)
