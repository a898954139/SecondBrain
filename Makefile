# Docker Compose shortcuts

.PHONY: up down build logs shell test clean verify-compat verify-e2e verify-fast verify learn-correction learn-pattern learn-status learn-suggest

up:
	docker compose up -d

down:
	docker compose down

build:
	docker compose build

logs:
	docker compose logs -f

logs-backend:
	docker compose logs -f backend

logs-frontend:
	docker compose logs -f frontend

shell-backend:
	docker compose exec backend /bin/bash

shell-frontend:
	docker compose exec frontend /bin/sh

test:
	docker compose exec backend pytest tests/ -v

clean:
	docker compose down -v
	rm -rf backend/__pycache__ backend/**/__pycache__ backend/*.db

# Pull default Ollama model
pull-model:
	docker compose exec ollama ollama pull llama3.2

# Development without Docker
dev-backend:
	cd backend && source .venv/bin/activate && uvicorn app.main:app --reload

dev-frontend:
	cd frontend && npm run dev

verify-fast:
	./scripts/verify.sh fast

verify:
	./scripts/verify.sh full

verify-compat:
	./scripts/check-compat.sh

verify-e2e:
	./scripts/e2e-prototype-smoke.sh

learn-correction:
	./scripts/continuous-learning-lite.sh correction "$(MSG)"

learn-pattern:
	./scripts/continuous-learning-lite.sh pattern "$(TRIGGER)" "$(ACTION)"

learn-status:
	./scripts/continuous-learning-lite.sh status

learn-suggest:
	./scripts/continuous-learning-lite.sh suggest
