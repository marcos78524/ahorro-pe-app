-- Borra los datos de prueba de Postgres. Después ejecuta el indexador para quitarlos
-- también del buscador:
--   docker compose -f docker-compose.prod.yml --env-file .env.prod run --rm indexer
DELETE FROM price_daily WHERE kid LIKE 'demo-_#%';
DELETE FROM listing     WHERE retailer_id IN ('demo-a', 'demo-b');
DELETE FROM retailer    WHERE id IN ('demo-a', 'demo-b');
