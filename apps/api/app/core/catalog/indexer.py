"""Sincroniza listings activos de Postgres hacia Typesense.

Se ejecuta al final de cada ronda (deploy/pipeline.sh):  python -m app.core.catalog.indexer
"""
import json

from app.core import search as ts
from app.core.catalog.categories import Classifier
from app.core.catalog.units import assign_groups, unit_price
from app.core.modules import load_configs
from app.db import get_conn, pool

SQL = """
SELECT l.kid, l.title, l.brand, l.retailer_id AS retailer, r.label AS retailer_label,
       l.module, l.category_id AS category, l.current_price AS price, l.list_price,
       l.price_per_unit, l.image, l.url, l.product_id, l.ean,
       extract(epoch FROM l.last_seen)::bigint AS updated_at,
       p.unit AS product_unit
FROM listing l
JOIN retailer r ON r.id = l.retailer_id
LEFT JOIN product p ON p.id = l.product_id
WHERE l.active AND l.in_stock AND l.current_price IS NOT NULL
"""

# Unidad del precio por unidad que calcula el normalizador (normalizer/schema.py)
_AI_UNIT = {"g": "kg", "kg": "kg", "ml": "l", "l": "l", "un": "un"}


def _doc(row: dict, group: str, classify: Classifier) -> dict:
    skip = {"product_id", "ean", "product_unit"}
    doc = {k: v for k, v in row.items() if v is not None and k not in skip}
    doc["id"] = row["kid"]
    doc["group"] = group
    product_unit = row["product_unit"]
    if doc.get("brand"):
        doc["brand"] = doc["brand"].strip().upper()  # "Huggies" y "HUGGIES" = una sola marca
    # Categoría por reglas del módulo (si el módulo las define)
    if category := classify(row["module"], row["title"]):
        doc["category"] = category
    doc["price"] = float(doc["price"])
    list_price = float(doc.pop("list_price", 0) or 0)
    if list_price > doc["price"]:
        doc["list_price"] = list_price
        doc["discount"] = round((1 - doc["price"] / list_price) * 100)
    # Precio por unidad: el de la IA si existe; si no, el que se lee del título
    ai_unit = _AI_UNIT.get(product_unit or "")
    if "price_per_unit" in doc and ai_unit:
        doc["price_per_unit"], doc["unit"] = float(doc["price_per_unit"]), ai_unit
    else:
        doc.pop("price_per_unit", None)
        if ppu := unit_price(doc["price"], row["title"]):
            doc["price_per_unit"], doc["unit"] = ppu
    return doc


def run(batch: int = 1000) -> tuple[int, int]:
    """Sube/actualiza los productos vigentes y quita del buscador todo lo demás
    (sin stock, sin precio, que la tienda dejó de mostrar o que se borró de la base)."""
    pool.open()
    ts.ensure_collection()
    docs = ts.client.collections[ts.COLLECTION].documents
    # Se leen todas las ofertas juntas para poder agruparlas entre tiendas
    with get_conn() as conn:
        rows = conn.execute(SQL).fetchall()
    groups = assign_groups(rows)
    classify = Classifier(load_configs())
    for i in range(0, len(rows), batch):
        chunk = rows[i:i + batch]
        docs.import_([_doc(r, groups[r["kid"]], classify) for r in chunk], {"action": "upsert"})
    valid = {r["kid"] for r in rows}
    indexed = {json.loads(line)["kid"]
               for line in docs.export({"include_fields": "kid"}).splitlines() if line}
    stale = sorted(indexed - valid)
    for i in range(0, len(stale), 100):
        chunk = ",".join(f"`{k}`" for k in stale[i:i + 100])
        docs.delete({"filter_by": f"kid:=[{chunk}]"})
    return len(valid), len(stale)


if __name__ == "__main__":
    total, removed = run()
    print(f"indexados: {total}  quitados: {removed}")
