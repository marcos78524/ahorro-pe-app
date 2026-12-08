"""Conector genérico para tiendas VTEX (API pública de catálogo, JSON).

Endpoint: {base_url}/api/catalog_system/pub/products/search?fq=C:/1503/648/&_from=0&_to=49

Categorías en retailers.yaml:
  - "C:/1503/648/"      -> filtro por id de categoría (recomendado: no depende del nombre)
  - "/bebe/panales"     -> ruta de la categoría (forma antigua)

Límites de VTEX: 50 productos por página y ~2500 resultados por consulta. Si una
categoría tiene más, se recorre dos veces (precio ascendente y descendente), lo que
cubre hasta ~5000; para categorías más grandes, divídela en subcategorías.
"""
import logging
import time
from typing import Iterator

import httpx
from tenacity import (retry, retry_if_exception, stop_after_attempt,
                      wait_exponential)

from scrapers.base import RetailerConfig, ScrapedItem

PAGE = 50
MAX_OFFSET = 2500
HEADERS = {"User-Agent": "ahorro-pe-bot/0.1 (+https://tu-dominio.pe/bot)"}
log = logging.getLogger("vtex")


def _retryable(exc: BaseException) -> bool:
    if isinstance(exc, httpx.HTTPStatusError):
        return exc.response.status_code == 429 or exc.response.status_code >= 500
    return isinstance(exc, httpx.TransportError)


# 429 = la tienda pide bajar el ritmo: se espera cada vez más (hasta 2 minutos)
@retry(retry=retry_if_exception(_retryable), stop=stop_after_attempt(6),
       wait=wait_exponential(multiplier=5, min=10, max=120), reraise=True)
def _get(client: httpx.Client, url: str, params: dict) -> tuple[list[dict], int | None]:
    r = client.get(url, params=params)
    if r.status_code == 404:
        return [], 0
    if r.status_code == 429:
        log.warning("429 (demasiadas solicitudes), esperando…")
    r.raise_for_status()
    # Cabecera "resources: 0-49/3612" -> total de resultados
    total = None
    res = r.headers.get("resources", "")
    if "/" in res:
        total = int(res.rsplit("/", 1)[1])
    return r.json(), total


def _offer(sku: dict) -> dict:
    """Oferta del vendedor principal (en marketplaces hay varios vendedores)."""
    sellers = sku.get("sellers") or []
    default = next((s for s in sellers if s.get("sellerDefault")), None)
    chosen = default or (sellers[0] if sellers else {})
    return chosen.get("commertialOffer", {}) or {}


def _parse(cfg: RetailerConfig, p: dict, category: str) -> ScrapedItem | None:
    items = p.get("items") or []
    if not items:
        return None
    sku = items[0]
    offer = _offer(sku)
    images = sku.get("images") or []
    price = offer.get("Price") or None          # VTEX usa 0 cuando no hay precio
    list_price = offer.get("ListPrice") or None
    return ScrapedItem(
        retailer_id=cfg.id,
        product_id=str(p["productId"]),
        title=(p.get("productName") or "").strip(),
        url=p.get("link", ""),
        price=float(price) if price else None,
        list_price=float(list_price) if list_price and list_price != price else None,
        brand=p.get("brand"),
        ean=sku.get("ean") or None,
        image=images[0].get("imageUrl") if images else None,
        in_stock=(offer.get("AvailableQuantity") or 0) > 0,
        category_path=category,
    )


class VtexConnector:
    def scrape(self, cfg: RetailerConfig) -> Iterator[ScrapedItem]:
        url = cfg.base_url.rstrip("/") + "/api/catalog_system/pub/products/search"
        seen: set[str] = set()
        with httpx.Client(headers=HEADERS, timeout=30, follow_redirects=True) as client:
            for cat in cfg.categories:
                if cat.startswith("C:"):
                    cat_url, base = url, {"fq": cat}
                else:
                    cat_url, base = url + cat, {}
                _, total = _get(client, cat_url, base | {"_from": 0, "_to": 0})
                time.sleep(cfg.delay_s)
                log.info("%s %s: %s productos", cfg.id, cat, total)
                # Más de 2500: se recorre desde el más barato y desde el más caro
                orders = (["OrderByPriceASC", "OrderByPriceDESC"]
                          if total and total > MAX_OFFSET else [None])
                for order in orders:
                    params = base | ({"O": order} if order else {})
                    for offset in range(0, MAX_OFFSET, PAGE):
                        data, _ = _get(client, cat_url,
                                       params | {"_from": offset, "_to": offset + PAGE - 1})
                        for p in data:
                            item = _parse(cfg, p, cat)
                            if item and item.title and item.product_id not in seen:
                                seen.add(item.product_id)
                                yield item
                        time.sleep(cfg.delay_s)
                        if len(data) < PAGE:
                            break
