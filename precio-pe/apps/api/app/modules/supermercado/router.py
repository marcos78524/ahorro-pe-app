"""Lógica propia del módulo supermercado: optimizador de canasta."""
from fastapi import APIRouter
from pydantic import BaseModel

from app.db import get_conn

router = APIRouter()


class BasketItem(BaseModel):
    product_id: int  # producto canónico (tabla product)
    qty: int = 1


@router.post("/basket/optimize")
def optimize(items: list[BasketItem]):
    """Costo total de la canasta en cada tienda (MVP: una sola tienda por pedido)."""
    ids = [i.product_id for i in items]
    qty = {i.product_id: i.qty for i in items}
    with get_conn() as conn:
        rows = conn.execute(
            """SELECT DISTINCT ON (l.retailer_id, l.product_id)
                      l.retailer_id, l.product_id, l.current_price
               FROM listing l
               WHERE l.product_id = ANY(%s) AND l.active AND l.module = 'supermercado'
               ORDER BY l.retailer_id, l.product_id, l.current_price""",
            (ids,),
        ).fetchall()

    stores: dict[str, dict] = {}
    for r in rows:
        s = stores.setdefault(r["retailer_id"], {"total": 0.0, "found": 0})
        s["total"] += float(r["current_price"]) * qty[r["product_id"]]
        s["found"] += 1

    ranking = sorted(
        ({"retailer": k, "total": round(v["total"], 2), "faltantes": len(ids) - v["found"]}
         for k, v in stores.items()),
        key=lambda x: (x["faltantes"], x["total"]),
    )
    return {"ranking": ranking}
