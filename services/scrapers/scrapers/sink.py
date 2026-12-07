"""Destino de los datos extraídos: Postgres (estado actual) + eventos opcionales.

EVENTS_BACKEND=pubsub -> además publica en Pub/Sub (historial en BigQuery y normalización push).
EVENTS_BACKEND=none   -> solo Postgres. El normalizador corre por lotes
                         (python -m normalizer.batch) sobre los listings sin normalizar.
"""
import hashlib
import json
import os
from datetime import datetime, timezone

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
RETURNING (xmax = 0) AS inserted,
          (listing.normalized_at IS NULL) AS needs_normalization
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
        self.pub = None
        if os.environ.get("EVENTS_BACKEND", "pubsub") == "pubsub":
            from google.cloud import pubsub_v1
            self.pub = pubsub_v1.PublisherClient()
            project = os.environ.get("GCP_PROJECT", "ahorro-pe-dev")
            self.topic_precios = self.pub.topic_path(
                project, os.environ.get("TOPIC_PRECIOS", "precios"))
            self.topic_nuevos = self.pub.topic_path(
                project, os.environ.get("TOPIC_PRODUCTOS_NUEVOS", "productos-nuevos"))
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
        res = self.conn.execute(UPSERT, row).fetchone()
        if item.price is not None:
            self.conn.execute(DAILY, row)
        if self.pub is None:
            return
        if item.price is not None:
            # Evento de precio -> suscripción BigQuery (tabla precios_raw)
            self.pub.publish(self.topic_precios, json.dumps({
                "kid": item.kid, "retailer": item.retailer_id, "price": item.price,
                "list_price": item.list_price, "card_price": item.card_price,
                "in_stock": item.in_stock,
                "ts": datetime.now(timezone.utc).isoformat(),
            }).encode())
        if res and res[1]:
            # Producto nuevo o aún sin normalizar -> worker de IA
            self.pub.publish(self.topic_nuevos, json.dumps({
                "kid": item.kid, "title": item.title, "brand": item.brand, "ean": item.ean,
                "module": self.cfg.module,
            }).encode())

    def close(self) -> None:
        self.conn.close()
