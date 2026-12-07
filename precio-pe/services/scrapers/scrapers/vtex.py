"""Conector genérico para tiendas VTEX (API pública de catálogo, JSON).

Endpoint: {base_url}/api/catalog_system/pub/products/search{category_path}?_from=0&_to=49
VTEX limita cada página a 50 productos y la paginación a ~2500 resultados por consulta,
por eso conviene recorrer subcategorías.
"""
import time
from typing import Iterator

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from scrapers.base import RetailerConfig, ScrapedItem

PAGE = 50
MAX_OFFSET = 2500
HEADERS = {"User-Agent": "ahorro-pe-bot/0.1 (+https://tu-dominio.pe/bot)"}


@retry(stop=stop_after_attempt(4), wait=wait_exponential(min=2, max=30))
def _get(client: httpx.Client, url: str, params: dict) -> list[dict]:
    r = client.get(url, params=params)
    if r.status_code == 404:
        return []
    r.raise_for_status()
    return r.json()


def _parse(cfg: RetailerConfig, p: dict, category_path: str) -> ScrapedItem | None:
    items = p.get("items") or []
    if not items:
        return None
    sku = items[0]
    sellers = sku.get("sellers") or []
    offer = sellers[0].get("commertialOffer", {}) if sellers else {}
    images = sku.get("images") or []
    price = offer.get("Price")
    list_price = offer.get("ListPrice")
    return ScrapedItem(
        retailer_id=cfg.id,
        product_id=str(p["productId"]),
        title=p.get("productName", "").strip(),
        url=p.get("link", ""),
        price=float(price) if price else None,
        list_price=float(list_price) if list_price and list_price != price else None,
        brand=p.get("brand"),
        ean=sku.get("ean") or None,
        image=images[0].get("imageUrl") if images else None,
        in_stock=(offer.get("AvailableQuantity") or 0) > 0,
        category_path=category_path,
    )


class VtexConnector:
    def scrape(self, cfg: RetailerConfig) -> Iterator[ScrapedItem]:
        url_base = cfg.base_url.rstrip("/") + "/api/catalog_system/pub/products/search"
        with httpx.Client(headers=HEADERS, timeout=30, follow_redirects=True) as client:
            for cat in cfg.categories:
                for offset in range(0, MAX_OFFSET, PAGE):
                    data = _get(client, url_base + cat,
                                {"_from": offset, "_to": offset + PAGE - 1})
                    if not data:
                        break
                    for p in data:
                        item = _parse(cfg, p, cat)
                        if item and item.title:
                            yield item
                    time.sleep(cfg.delay_s)
