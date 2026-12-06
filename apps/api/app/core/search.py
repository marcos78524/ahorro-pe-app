import typesense

from app.config import settings

COLLECTION = "listings"

SCHEMA = {
    "name": COLLECTION,
    "fields": [
        {"name": "kid", "type": "string"},
        {"name": "title", "type": "string"},
        {"name": "brand", "type": "string", "facet": True, "optional": True},
        {"name": "retailer", "type": "string", "facet": True},
        {"name": "module", "type": "string", "facet": True},
        {"name": "category", "type": "string", "facet": True, "optional": True},
        {"name": "price", "type": "float", "facet": True},
        {"name": "price_per_unit", "type": "float", "optional": True},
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
    try:
        client.collections[COLLECTION].retrieve()
    except typesense.exceptions.ObjectNotFound:
        client.collections.create(SCHEMA)


def search(q: str, module: str | None, filters: dict[str, str | None], page: int = 1) -> dict:
    filter_by = [f"module:={module}"] if module else []
    filter_by += [f"{k}:={v}" for k, v in filters.items() if v]
    return client.collections[COLLECTION].documents.search({
        "q": q or "*",
        "query_by": "title,brand",
        "filter_by": " && ".join(filter_by),
        "facet_by": "retailer,brand,category",
        "sort_by": "_text_match:desc,price:asc",
        "per_page": 32,
        "page": page,
    })
