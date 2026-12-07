include .env
export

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
normalizer:
	cd services/normalizer && pip install -e . && uvicorn normalizer.main:app --reload --port 8081
test:
	cd apps/api && pytest -q
