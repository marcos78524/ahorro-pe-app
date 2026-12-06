"""Sincroniza listings activos de Postgres hacia Typesense.

Ejecutar como Cloud Run Job tras cada ronda de extracción:  python -m app.core.catalog.indexer
"""
from app.core import search as ts
from app.db import get_conn, pool

SQL = """
SELECT l.kid, l.title, l.brand, l.retailer_id AS retailer, l.module,
       l.category_id AS category, l.current_price AS price, l.price_per_unit,
       l.image, l.url
FROM listing l
WHERE l.active AND l.current_price IS NOT NULL
"""


def _doc(row: dict) -> dict:
    doc = {k: v for k, v in row.items() if v is not None}
    doc["id"] = row["kid"]
    doc["price"] = float(doc["price"])
    if "price_per_unit" in doc:
        doc["price_per_unit"] = float(doc["price_per_unit"])
    return doc


def run(batch: int = 1000) -> int:
    pool.open()
    ts.ensure_collection()
    total = 0
    with get_conn() as conn, conn.cursor(name="idx") as cur:
        cur.execute(SQL)
        while rows := cur.fetchmany(batch):
            ts.client.collections[ts.COLLECTION].documents.import_(
                [_doc(r) for r in rows], {"action": "upsert"}
            )
            total += len(rows)
    return total


if __name__ == "__main__":
    print(f"indexados: {run()}")
