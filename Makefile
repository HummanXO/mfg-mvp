DEV_COMPOSE=./infra/docker-compose.dev.yml
PROD_COMPOSE=./infra/docker-compose.prod.yml

.PHONY: dev prod migrate seed backup

dev:
	docker compose -f $(DEV_COMPOSE) up --build

prod:
	docker compose -f $(PROD_COMPOSE) up -d --build

migrate:
	docker compose -f $(DEV_COMPOSE) run --rm backend python manage.py migrate

seed:
	docker compose -f $(DEV_COMPOSE) run --rm backend python manage.py seed_demo

backup:
	bash ./infra/backup.sh
