"""Sincroniza listings activos de Postgres hacia Typesense.

Se ejecuta al final de cada ronda (deploy/pipeline.sh):  python -m app.core.catalog.indexer
"""
from app.core import search as ts
from app.db import get_conn, pool

SQL = """
SELECT l.kid, l.title, l.brand, l.retailer_id AS retailer, l.module,
       l.category_id AS category, l.current_price AS price, l.price_per_unit,
       l.image, l.url
FROM listing l
WHERE l.active AND l.in_stock AND l.current_price IS NOT NULL
"""


def _doc(row: dict) -> dict:
    doc = {k: v for k, v in row.items() if v is not None}
    doc["id"] = row["kid"]
    doc["price"] = float(doc["price"])
    if "price_per_unit" in doc:
        doc["price_per_unit"] = float(doc["price_per_unit"])
    return doc


GONE = """
SELECT kid FROM listing
WHERE NOT (active AND coalesce(in_stock, false) AND current_price IS NOT NULL)
"""


def run(batch: int = 1000) -> tuple[int, int]:
    """Sube/actualiza los productos vigentes y quita del buscador los que ya no lo están
    (sin stock, sin precio o que la tienda dejó de mostrar)."""
    pool.open()
    ts.ensure_collection()
    docs = ts.client.collections[ts.COLLECTION].documents
    total = removed = 0
    with get_conn() as conn:
        with conn.cursor(name="idx") as cur:
            cur.execute(SQL)
            while rows := cur.fetchmany(batch):
                docs.import_([_doc(r) for r in rows], {"action": "upsert"})
                total += len(rows)
        gone = [r["kid"] for r in conn.execute(GONE).fetchall()]
    for i in range(0, len(gone), 100):
        chunk = ",".join(f"`{k}`" for k in gone[i:i + 100])
        res = docs.delete({"filter_by": f"kid:=[{chunk}]"})
        removed += res.get("num_deleted", 0)
    return total, removed


if __name__ == "__main__":
    total, removed = run()
    print(f"indexados: {total}  quitados: {removed}")
