.PHONY: dev test lint up down smoke
dev:        ## run the API locally on SQLite
	cd backend && uvicorn app.main:app --reload
test:
	cd backend && python -m pytest -q
lint:
	cd backend && ruff check app tests
up:         ## full stack in Docker
	test -f .env || cp .env.example .env
	docker compose up --build -d
down:
	docker compose down -v
smoke:
	./scripts/smoke.sh http://localhost:8080
