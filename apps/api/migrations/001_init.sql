CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS pg_trgm;

CREATE TABLE IF NOT EXISTS retailer (
  id                 text PRIMARY KEY,          -- 'plazavea'
  label              text NOT NULL,
  platform           text NOT NULL DEFAULT 'vtex',
  base_url           text NOT NULL,
  affiliate_template text,                      -- p. ej. 'https://red-afiliados/...?url={url}'
  verified           boolean NOT NULL DEFAULT false
);

CREATE TABLE IF NOT EXISTS category (
  id        text PRIMARY KEY,
  parent_id text REFERENCES category(id),
  module    text NOT NULL,
  slug      text NOT NULL,
  name      text NOT NULL
);

-- Producto canónico: el "mismo" producto entre tiendas (lo crea el normalizador)
CREATE TABLE IF NOT EXISTS product (
  id         bigserial PRIMARY KEY,
  ean        text UNIQUE,
  brand      text,
  name       text NOT NULL,
  content    numeric,                           -- 400
  unit       text,                              -- g | ml | un
  pack       int NOT NULL DEFAULT 1,
  attributes jsonb NOT NULL DEFAULT '{}'
);

-- Oferta de una tienda (kid = retailer#id_en_tienda)
CREATE TABLE IF NOT EXISTS listing (
  kid            text PRIMARY KEY,
  retailer_id    text NOT NULL REFERENCES retailer(id),
  module         text NOT NULL,
  product_id     bigint REFERENCES product(id),
  category_id    text REFERENCES category(id),
  title          text NOT NULL,
  title_hash     text NOT NULL,                 -- evita re-normalizar títulos ya vistos
  brand          text,
  ean            text,
  url            text NOT NULL,
  image          text,
  current_price  numeric(10,2),
  list_price     numeric(10,2),
  card_price     numeric(10,2),
  price_per_unit numeric(12,4),
  in_stock       boolean,
  active         boolean NOT NULL DEFAULT true,
  first_seen     timestamptz NOT NULL DEFAULT now(),
  last_seen      timestamptz NOT NULL DEFAULT now(),
  normalized_at  timestamptz
);
CREATE INDEX IF NOT EXISTS listing_product_idx ON listing(product_id);
CREATE INDEX IF NOT EXISTS listing_title_trgm ON listing USING gin (title gin_trgm_ops);

-- Historial diario de precios (mínimo, máximo y último del día) para los gráficos
CREATE TABLE IF NOT EXISTS price_daily (
  kid        text NOT NULL REFERENCES listing(kid),
  day        date NOT NULL,
  min_price  numeric(10,2) NOT NULL,
  max_price  numeric(10,2) NOT NULL,
  last_price numeric(10,2) NOT NULL,
  PRIMARY KEY (kid, day)
);

-- Delivery
CREATE TABLE IF NOT EXISTS delivery_zone (
  id     serial PRIMARY KEY,
  module text NOT NULL,
  name   text NOT NULL,
  area   geometry(MultiPolygon, 4326) NOT NULL
);
CREATE INDEX IF NOT EXISTS delivery_zone_gix ON delivery_zone USING gist(area);

CREATE TABLE IF NOT EXISTS orders (
  id             uuid PRIMARY KEY,
  user_id        text,
  module         text NOT NULL,
  status         text NOT NULL,   -- pendiente_pago|pagado|comprando|en_ruta|entregado|cancelado
  address        text NOT NULL,
  location       geometry(Point, 4326) NOT NULL,
  slot           text,
  payment_method text NOT NULL,
  subtotal       numeric(10,2) NOT NULL,
  service_fee    numeric(10,2) NOT NULL,
  delivery_fee   numeric(10,2) NOT NULL,
  total          numeric(10,2) NOT NULL,
  items          jsonb NOT NULL,
  created_at     timestamptz NOT NULL DEFAULT now()
);

-- Alertas de precio (WhatsApp / email)
CREATE TABLE IF NOT EXISTS price_alert (
  id           bigserial PRIMARY KEY,
  user_id      text NOT NULL,
  kid          text REFERENCES listing(kid),
  product_id   bigint REFERENCES product(id),
  target_price numeric(10,2) NOT NULL,
  channel      text NOT NULL DEFAULT 'whatsapp',
  active       boolean NOT NULL DEFAULT true
);

INSERT INTO retailer (id, label, platform, base_url)
VALUES ('demo', 'Tienda Demo', 'vtex', 'https://example.com')
ON CONFLICT DO NOTHING;
