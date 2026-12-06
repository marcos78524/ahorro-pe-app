"""Worker de normalización: recibe mensajes de Pub/Sub (suscripción push) del tópico
'productos-nuevos', extrae atributos con IA y enlaza el listing a un producto canónico.

Respuesta 2xx = mensaje confirmado. Respuesta 5xx = Pub/Sub reintenta (con backoff).
"""
import base64
import json
import logging
import os

import psycopg
from fastapi import FastAPI, HTTPException, Request
from psycopg.rows import dict_row

from normalizer.llm import NormalizationRefused, extract
from normalizer.schema import ProductAttrs, per_unit_price

log = logging.getLogger("normalizer")
app = FastAPI(title="normalizer")


def _conn():
    return psycopg.connect(os.environ["DATABASE_URL"], autocommit=True, row_factory=dict_row)


def _cached_attrs(conn, title_hash: str) -> ProductAttrs | None:
    """Si otro listing con el mismo título ya fue normalizado, reutiliza su resultado (sin IA)."""
    row = conn.execute(
        """SELECT p.brand, p.name, p.content, p.unit, p.pack, p.attributes->>'category' AS category
           FROM listing l JOIN product p ON p.id = l.product_id
           WHERE l.title_hash = %s AND l.normalized_at IS NOT NULL LIMIT 1""",
        (title_hash,)).fetchone()
    if not row:
        return None
    row["content"] = float(row["content"]) if row["content"] is not None else None
    return ProductAttrs(**row)


def _upsert_product(conn, attrs: ProductAttrs, ean: str | None) -> int:
    if ean:
        row = conn.execute("SELECT id FROM product WHERE ean = %s", (ean,)).fetchone()
        if row:
            return row["id"]
    row = conn.execute(
        """SELECT id FROM product
           WHERE brand IS NOT DISTINCT FROM %s AND lower(name) = lower(%s)
             AND content IS NOT DISTINCT FROM %s AND unit IS NOT DISTINCT FROM %s AND pack = %s
           LIMIT 1""",
        (attrs.brand, attrs.name, attrs.content, attrs.unit, attrs.pack)).fetchone()
    if row:
        return row["id"]
    # TODO: emparejamiento difuso con embeddings (pgvector) antes de crear uno nuevo
    return conn.execute(
        """INSERT INTO product (ean, brand, name, content, unit, pack, attributes)
           VALUES (%s, %s, %s, %s, %s, %s, jsonb_build_object('category', %s::text))
           RETURNING id""",
        (ean, attrs.brand, attrs.name, attrs.content, attrs.unit, attrs.pack,
         attrs.category)).fetchone()["id"]


def normalize(msg: dict) -> dict:
    with _conn() as conn:
        listing = conn.execute(
            "SELECT kid, title_hash, current_price, ean FROM listing WHERE kid = %s",
            (msg["kid"],)).fetchone()
        if not listing:
            return {"skipped": "listing no existe"}
        attrs = _cached_attrs(conn, listing["title_hash"]) or extract(msg["title"])
        product_id = _upsert_product(conn, attrs, listing["ean"])
        ppu = (per_unit_price(float(listing["current_price"]), attrs)
               if listing["current_price"] is not None else None)
        conn.execute(
            """UPDATE listing SET product_id = %s, brand = COALESCE(brand, %s),
                      price_per_unit = %s, normalized_at = now()
               WHERE kid = %s""",
            (product_id, attrs.brand, ppu, listing["kid"]))
    return {"kid": msg["kid"], "product_id": product_id}


@app.post("/pubsub")
async def pubsub_push(request: Request):
    envelope = await request.json()
    try:
        msg = json.loads(base64.b64decode(envelope["message"]["data"]))
    except (KeyError, ValueError):
        return {"skipped": "mensaje inválido"}  # 2xx: no reintentar basura
    try:
        return normalize(msg)
    except NormalizationRefused:
        log.warning("rechazado, a revisión manual: %s", msg.get("kid"))
        return {"review": msg.get("kid")}
    except Exception as exc:  # 5xx -> Pub/Sub reintenta
        log.exception("error normalizando %s", msg.get("kid"))
        raise HTTPException(500, str(exc)) from exc


@app.get("/health")
def health():
    return {"ok": True}
