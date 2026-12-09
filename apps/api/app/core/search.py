import typesense

from app.config import settings

COLLECTION = "listings"

SCHEMA = {
    "name": COLLECTION,
    "fields": [
        {"name": "kid", "type": "string"},
        {"name": "group", "type": "string", "facet": True, "optional": True},
        {"name": "title", "type": "string"},
        {"name": "brand", "type": "string", "facet": True, "optional": True},
        {"name": "retailer", "type": "string", "facet": True},
        {"name": "retailer_label", "type": "string", "index": False, "optional": True},
        {"name": "module", "type": "string", "facet": True},
        {"name": "category", "type": "string", "facet": True, "optional": True},
        {"name": "price", "type": "float", "facet": True},
        {"name": "list_price", "type": "float", "index": False, "optional": True},
        {"name": "discount", "type": "int32", "optional": True},
        {"name": "price_per_unit", "type": "float", "optional": True},
        {"name": "unit", "type": "string", "index": False, "optional": True},
        {"name": "updated_at", "type": "int64", "index": False, "optional": True},
        {"name": "image", "type": "string", "index": False, "optional": True},
        {"name": "url", "type": "string", "index": False},
    ],
    "default_sorting_field": "price",
}

client = typesense.Client({
    "nodes": [{
        "host": settings.typesense_host,
        "port": settings.typesense_port,
        "protocol": settings.typesense_protocol,
    }],
    "api_key": settings.typesense_api_key,
    "connection_timeout_seconds": 3,
})


def ensure_collection() -> None:
    """Crea la colección o le agrega los campos nuevos del esquema (sin reindexar desde cero)."""
    try:
        current = client.collections[COLLECTION].retrieve()
    except typesense.exceptions.ObjectNotFound:
        client.collections.create(SCHEMA)
        return
    have = {f["name"] for f in current["fields"]}
    missing = [f for f in SCHEMA["fields"] if f["name"] not in have]
    if missing:
        client.collections[COLLECTION].update({"fields": missing})


# Orden de las tarjetas. Dentro de cada tarjeta las tiendas van de menor a mayor precio.
SORTS = {
    "relevancia": "_text_match:desc,price:asc",
    "precio": "price:asc,_text_match:desc",
    "precio_desc": "price:desc,_text_match:desc",
    "descuento": "discount(missing_values: last):desc,price:asc",
    "unidad": "price_per_unit(missing_values: last):asc,price:asc",
}


def _quote(v: str) -> str:
    return "`" + v.replace("`", "") + "`"


def _filters(module: str | None, filters: dict[str, str | None],
             price_min: float | None = None, price_max: float | None = None) -> str:
    parts = [f"module:={_quote(module)}"] if module else []
    parts += [f"{k}:={_quote(v)}" for k, v in filters.items() if v]
    if price_min is not None:
        parts.append(f"price:>={price_min}")
    if price_max is not None:
        parts.append(f"price:<={price_max}")
    return " && ".join(parts)


def _price_stats(res: dict) -> dict | None:
    stats = next((f.get("stats") for f in res.get("facet_counts", []) if f["field_name"] == "price"), None)
    return {"min": stats["min"], "max": stats["max"]} if stats and "min" in stats else None


def search(q: str, module: str | None, filters: dict[str, str | None], page: int = 1,
           sort: str = "relevancia", per_page: int = 24,
           price_min: float | None = None, price_max: float | None = None) -> dict:
    """Busca y junta en un grupo las ofertas del mismo producto en distintas tiendas.
    found = cantidad de productos (grupos); found_docs = cantidad de ofertas.
    price_range = precio mínimo y máximo SIN el filtro de precio (límites del slider)."""
    docs = client.collections[COLLECTION].documents
    res = docs.search({
        "q": q or "*",
        "query_by": "title,brand",
        "num_typos": 2,
        "filter_by": _filters(module, filters, price_min, price_max),
        "facet_by": "retailer,brand,category,module,price",
        "max_facet_values": 30,
        "sort_by": SORTS.get(sort, SORTS["relevancia"]),
        "group_by": "group",
        "group_limit": 10,
        "per_page": per_page,
        "page": page,
    })
    # Facetas "disyuntivas": con un filtro activo (p. ej. Pañales) se siguen mostrando las otras
    # opciones de ese mismo filtro, y el slider conserva su rango completo. Para eso se repite la
    # búsqueda sin ese filtro, solo para contar (todo en una sola llamada a Typesense).
    base = {"collection": COLLECTION, "q": q or "*", "query_by": "title,brand", "num_typos": 2,
            # Agrupado igual que la búsqueda principal: se cuentan productos, no ofertas
            "group_by": "group", "group_limit": 1, "per_page": 0}
    extra = [(f, {**base, "facet_by": f, "max_facet_values": 30,
                  "filter_by": _filters(module, {**filters, f: None}, price_min, price_max)})
             for f, v in filters.items() if v]
    if price_min is not None or price_max is not None:
        extra.append(("price", {**base, "facet_by": "price", "filter_by": _filters(module, filters)}))
    counts = {}
    if extra:
        results = client.multi_search.perform({"searches": [s for _, s in extra]}, {})["results"]
        counts = {f: r for (f, _), r in zip(extra, results)}
    res["price_range"] = _price_stats(counts.get("price", res))
    for field, r in counts.items():
        if field == "price":
            continue
        new = next((fc for fc in r.get("facet_counts", []) if fc["field_name"] == field), None)
        if new:
            res["facet_counts"] = [new if fc["field_name"] == field else fc for fc in res["facet_counts"]]
    # Los conteos por precio no se usan (solo sus estadísticas): no se envían
    res["facet_counts"] = [f for f in res["facet_counts"] if f["field_name"] != "price"]
    return res


def product(group: str) -> list[dict]:
    """Todas las ofertas de un producto (un grupo), de menor a mayor precio."""
    res = client.collections[COLLECTION].documents.search({
        "q": "*",
        "query_by": "title",
        "filter_by": f"group:={_quote(group)}",
        "sort_by": "price:asc",
        "per_page": 100,
    })
    return [h["document"] for h in res["hits"]]
