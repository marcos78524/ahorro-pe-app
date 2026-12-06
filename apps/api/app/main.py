from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.catalog.router import router as catalog_router
from app.core.modules import load_modules
from app.db import pool
from app.orders.router import router as orders_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    pool.open()
    yield
    pool.close()


app = FastAPI(title="Ahorro PE API", lifespan=lifespan)
load_modules(app)
app.include_router(catalog_router)
app.include_router(orders_router)


@app.get("/health")
def health():
    return {"ok": True}
