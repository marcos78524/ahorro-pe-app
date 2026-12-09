from typing import Literal

from fastapi import APIRouter, HTTPException, Query

from app.core import search as ts
from app.core.modules import REGISTRY
from app.db import get_conn

router = APIRouter(tags=["catalogo"])


@router.get("/modules")
def list_modules():
    return [
        {"module": m.module, "title": m.title, "delivery": m.delivery.enabled}
        for m in REGISTRY.values()
    ]


@router.get("/search")
def search(
    q: str = "",
    module: str | None = None,
    retailer: str | None = None,
    brand: str | None = None,
    category: str | None = None,
    page: int = Query(1, ge=1),
    sort: Literal["relevancia", "precio", "precio_desc", "descuento", "unidad"] = "relevancia",
    per_page: int = Query(24, ge=1, le=48),
    price_min: float | None = Query(None, ge=0),
    price_max: float | None = Query(None, ge=0),
):
    if module and module not in REGISTRY:
        raise HTTPException(404, "Módulo no existe")
    filters = {"retailer": retailer, "brand": brand, "category": category}
    return ts.search(q, module, filters, page, sort, per_page, price_min, price_max)


@router.get("/products/{group}")
def product(group: str):
    """Ficha de producto: las ofertas de todas las tiendas, de menor a mayor precio."""
    offers = ts.product(group)
    if not offers:
        raise HTTPException(404, "Producto no existe")
    return {"group": group, "offers": offers}


@router.get("/retailers")
def list_retailers():
    with get_conn() as conn:
        return conn.execute("SELECT id, label FROM retailer ORDER BY label").fetchall()


@router.get("/listings/{kid}/history")
def price_history(kid: str, days: int = Query(90, le=365)):
    with get_conn() as conn:
        return conn.execute(
            """SELECT day, min_price, max_price, last_price
               FROM price_daily
               WHERE kid = %s AND day >= current_date - %s::int
               ORDER BY day""",
            (kid, days),
        ).fetchall()
