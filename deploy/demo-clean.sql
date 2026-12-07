-- Borra los datos de prueba de Postgres.
-- El indexador solo agrega/actualiza, así que después vacía el buscador y reindexa:
--   docker compose -f docker-compose.prod.yml --env-file .env.prod exec -T api \
--     python -c "from app.core import search as ts; ts.client.collections[ts.COLLECTION].delete()"
--   docker compose -f docker-compose.prod.yml --env-file .env.prod run --rm indexer
DELETE FROM price_daily WHERE kid LIKE 'demo-_#%';
DELETE FROM listing     WHERE retailer_id IN ('demo-a', 'demo-b');
DELETE FROM retailer    WHERE id IN ('demo-a', 'demo-b');
