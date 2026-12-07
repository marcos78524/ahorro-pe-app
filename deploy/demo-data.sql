-- Datos de prueba para verificar el despliegue SIN extraer tiendas reales.
-- Cargar:   docker compose -f docker-compose.prod.yml --env-file .env.prod exec -T postgres psql -U ahorro -d ahorro < deploy/demo-data.sql
-- Borrar:   ... < deploy/demo-clean.sql
-- normalized_at = now() para que la IA no gaste en ellos.

INSERT INTO retailer (id, label, platform, base_url) VALUES
  ('demo-a', 'Tienda Demo A', 'vtex', 'https://example.com'),
  ('demo-b', 'Tienda Demo B', 'vtex', 'https://example.com')
ON CONFLICT (id) DO NOTHING;

INSERT INTO listing (kid, retailer_id, module, title, title_hash, brand, url,
                     current_price, list_price, price_per_unit, in_stock, normalized_at)
VALUES
  ('demo-a#1', 'demo-a', 'supermercado', 'Leche evaporada Gloria lata 400 g x6', md5('demo1'), 'Gloria', 'https://example.com/leche-1', 22.90, 25.50, 9.5417, true, now()),
  ('demo-b#1', 'demo-b', 'supermercado', 'Leche evaporada Gloria lata 400 g x6', md5('demo1'), 'Gloria', 'https://example.com/leche-2', 21.50, NULL,  8.9583, true, now()),
  ('demo-a#2', 'demo-a', 'supermercado', 'Arroz extra Costeño bolsa 5 kg',       md5('demo2'), 'Costeño', 'https://example.com/arroz-1', 23.40, NULL, 4.6800, true, now()),
  ('demo-b#2', 'demo-b', 'supermercado', 'Arroz extra Costeño 5 kg',             md5('demo3'), 'Costeño', 'https://example.com/arroz-2', 24.90, 26.90, 4.9800, true, now()),
  ('demo-a#3', 'demo-a', 'supermercado', 'Aceite vegetal Primor 900 ml',          md5('demo4'), 'Primor', 'https://example.com/aceite-1', 10.20, NULL, 11.3333, true, now()),
  ('demo-a#4', 'demo-a', 'bebes',        'Pañales Huggies Natural Care talla G x52', md5('demo5'), 'Huggies', 'https://example.com/panal-1', 62.90, 69.90, 1.2096, true, now()),
  ('demo-b#4', 'demo-b', 'bebes',        'Pañales Huggies Natural Care G 52 un',  md5('demo6'), 'Huggies', 'https://example.com/panal-2', 59.90, NULL, 1.1519, true, now()),
  ('demo-a#5', 'demo-a', 'gas',          'Balón de gas 10 kg Solgas',             md5('demo7'), 'Solgas', 'https://example.com/gas-1', 46.00, NULL, 4.6000, true, now()),
  ('demo-b#5', 'demo-b', 'gas',          'Balón de gas Solgas 10 kg (recarga)',   md5('demo8'), 'Solgas', 'https://example.com/gas-2', 44.50, NULL, 4.4500, true, now()),
  ('demo-a#6', 'demo-a', 'tecnologia',   'Audífonos inalámbricos Bluetooth Xiaomi Redmi Buds', md5('demo9'), 'Xiaomi', 'https://example.com/audifonos-1', 79.00, 99.00, NULL, true, now())
ON CONFLICT (kid) DO UPDATE SET current_price = EXCLUDED.current_price, active = true;

INSERT INTO price_daily (kid, day, min_price, max_price, last_price)
SELECT kid, current_date - g, current_price + (g % 3), current_price + (g % 3), current_price + (g % 3)
FROM listing, generate_series(0, 13) AS g
WHERE retailer_id IN ('demo-a', 'demo-b')
ON CONFLICT DO NOTHING;
