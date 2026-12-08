"""Destino de los datos extraídos: Postgres.

- listing: precio actual de cada producto en cada tienda.
- price_daily: mínimo/máximo/último precio por día (historial para gráficos).
Los productos nuevos o con título cambiado quedan con normalized_at = NULL y los
procesa después el normalizador por lotes (python -m normalizer.batch).
"""
import hashlib
import os

import psycopg

from scrapers.base import RetailerConfig, ScrapedItem

UPSERT = """
INSERT INTO listing (kid, retailer_id, module, title, title_hash, brand, ean, url, image,
                     current_price, list_price, card_price, in_stock, active, last_seen)
VALUES (%(kid)s, %(retailer_id)s, %(module)s, %(title)s, %(title_hash)s, %(brand)s, %(ean)s,
        %(url)s, %(image)s, %(price)s, %(list_price)s, %(card_price)s, %(in_stock)s, true, now())
ON CONFLICT (kid) DO UPDATE SET
  title = EXCLUDED.title, title_hash = EXCLUDED.title_hash, brand = EXCLUDED.brand,
  ean = COALESCE(EXCLUDED.ean, listing.ean), url = EXCLUDED.url, image = EXCLUDED.image,
  current_price = EXCLUDED.current_price, list_price = EXCLUDED.list_price,
  card_price = EXCLUDED.card_price, in_stock = EXCLUDED.in_stock,
  active = true, last_seen = now(),
  normalized_at = CASE WHEN listing.title_hash <> EXCLUDED.title_hash
                       THEN NULL ELSE listing.normalized_at END
"""

DAILY = """
INSERT INTO price_daily (kid, day, min_price, max_price, last_price)
VALUES (%(kid)s, current_date, %(price)s, %(price)s, %(price)s)
ON CONFLICT (kid, day) DO UPDATE SET
  min_price = LEAST(price_daily.min_price, EXCLUDED.min_price),
  max_price = GREATEST(price_daily.max_price, EXCLUDED.max_price),
  last_price = EXCLUDED.last_price
"""


class Sink:
    def __init__(self, cfg: RetailerConfig):
        self.cfg = cfg
        self.conn = psycopg.connect(os.environ["DATABASE_URL"], autocommit=True)
        self.started_at = self.conn.execute("SELECT now()").fetchone()[0]
        self.conn.execute(
            """INSERT INTO retailer (id, label, platform, base_url) VALUES (%s, %s, %s, %s)
               ON CONFLICT (id) DO UPDATE SET label = EXCLUDED.label, base_url = EXCLUDED.base_url""",
            (cfg.id, cfg.label, cfg.platform, cfg.base_url))

    def write(self, item: ScrapedItem) -> None:
        row = item.__dict__ | {
            "kid": item.kid,
            "module": self.cfg.module,
            "title_hash": hashlib.sha1(item.title.lower().encode()).hexdigest(),
        }
        self.conn.execute(UPSERT, row)
        if item.price is not None:
            self.conn.execute(DAILY, row)

    def deactivate_missing(self) -> int:
        """Marca inactivos los productos de esta tienda que no aparecieron en la ronda.
        Llamar solo si la extracción terminó sin errores (si no, se apagarían por error)."""
        cur = self.conn.execute(
            "UPDATE listing SET active = false WHERE retailer_id = %s AND active AND last_seen < %s",
            (self.cfg.id, self.started_at))
        return cur.rowcount

    def close(self) -> None:
        self.conn.close()
