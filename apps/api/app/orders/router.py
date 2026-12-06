"""Pedidos para módulos con delivery. Pagos, despacho y facturación se agregan como adaptadores."""
import uuid

from fastapi import APIRouter, HTTPException

from app.config import settings
from app.core import events
from app.core.modules import REGISTRY
from app.db import get_conn
from app.orders.models import OrderCreate, OrderQuote

router = APIRouter(prefix="/orders", tags=["pedidos"])


def _quote(order: OrderCreate) -> OrderQuote:
    cfg = REGISTRY.get(order.module)
    if not cfg or not cfg.delivery.enabled:
        raise HTTPException(400, "Este módulo no tiene delivery")

    kids = [i.kid for i in order.items]
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT kid, current_price FROM listing WHERE kid = ANY(%s) AND active",
            (kids,),
        ).fetchall()
        in_zone = conn.execute(
            """SELECT 1 FROM delivery_zone
               WHERE module = %s
                 AND ST_Contains(area, ST_SetSRID(ST_MakePoint(%s, %s), 4326))""",
            (order.module, order.lng, order.lat),
        ).fetchone()

    prices = {r["kid"]: float(r["current_price"]) for r in rows}
    missing = set(kids) - prices.keys()
    if missing:
        raise HTTPException(409, f"Productos no disponibles: {sorted(missing)}")
    if not in_zone:
        raise HTTPException(400, "Dirección fuera de cobertura")

    subtotal = sum(prices[i.kid] * i.qty for i in order.items)
    if subtotal < cfg.delivery.min_order:
        raise HTTPException(400, f"Pedido mínimo S/ {cfg.delivery.min_order:.2f}")

    service = round(subtotal * cfg.delivery.service_fee_pct / 100, 2)
    return OrderQuote(
        subtotal=round(subtotal, 2),
        service_fee=service,
        delivery_fee=cfg.delivery.fee,
        total=round(subtotal + service + cfg.delivery.fee, 2),
    )


@router.post("/quote", response_model=OrderQuote)
def quote(order: OrderCreate):
    return _quote(order)


@router.post("")
def create(order: OrderCreate):
    q = _quote(order)
    order_id = str(uuid.uuid4())
    with get_conn() as conn:
        conn.execute(
            """INSERT INTO orders (id, module, status, address, location, slot, payment_method,
                                   subtotal, service_fee, delivery_fee, total, items)
               VALUES (%s, %s, 'pendiente_pago', %s,
                       ST_SetSRID(ST_MakePoint(%s, %s), 4326),
                       %s, %s, %s, %s, %s, %s, %s)""",
            (order_id, order.module, order.address, order.lng, order.lat, order.slot,
             order.payment_method, q.subtotal, q.service_fee, q.delivery_fee, q.total,
             order.model_dump_json(include={"items"})),
        )
    events.publish(settings.topic_pedidos, {"id": order_id, **q.model_dump()},
                   type="pedido.creado")
    # TODO: crear el cargo en la pasarela (Izipay / Niubiz / Culqi) o el QR de Yape
    return {"id": order_id, "status": "pendiente_pago", **q.model_dump()}
