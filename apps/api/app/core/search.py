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
    "unidad": "price_per_unit(missing_values: last):asc,price:asc",
    "descuento": "discount(missing_values: last):desc,price:asc",
}


def _quote(v: str) -> str:
    return "`" + v.replace("`", "") + "`"


def search(q: str, module: str | None, filters: dict[str, str | None], page: int = 1,
           sort: str = "relevancia", per_page: int = 24) -> dict:
    """Busca y junta en un grupo las ofertas del mismo producto en distintas tiendas.
    found = cantidad de productos (grupos); found_docs = cantidad de ofertas."""
    filter_by = [f"module:={_quote(module)}"] if module else []
    filter_by += [f"{k}:={_quote(v)}" for k, v in filters.items() if v]
    return client.collections[COLLECTION].documents.search({
        "q": q or "*",
        "query_by": "title,brand",
        "num_typos": 2,
        "filter_by": " && ".join(filter_by),
        "facet_by": "retailer,brand,category,module",
        "max_facet_values": 30,
        "sort_by": SORTS.get(sort, SORTS["relevancia"]),
        "group_by": "group",
        "group_limit": 10,
        "per_page": per_page,
        "page": page,
    })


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
