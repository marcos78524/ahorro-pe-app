-include .env
export

DC_PROD = docker compose -f docker-compose.prod.yml --env-file .env.prod

# ---------- Desarrollo local ----------
up:
	docker compose up -d
down:
	docker compose down
migrate:
	docker compose exec -T postgres psql -U ahorro -d ahorro < apps/api/migrations/001_init.sql
api:
	cd apps/api && pip install -e . && uvicorn app.main:app --reload --port 8000
web:
	cd apps/web && npm install && npm run dev
scrape:
	cd services/scrapers && pip install -e . && python -m scrapers.run_job --retailer $(RETAILER)
normalize:
	cd services/normalizer && pip install -e . && python -m normalizer.batch --limit 50
index:
	cd apps/api && python -m app.core.catalog.indexer
test:
	cd apps/api && pytest -q

# ---------- Servidor (VPS) ----------
prod-up:
	$(DC_PROD) up -d --build
prod-pipeline:
	./deploy/pipeline.sh
prod-test:
	./deploy/smoke-test.sh
prod-logs:
	$(DC_PROD) logs --tail=100 -f
