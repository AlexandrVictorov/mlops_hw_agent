.PHONY: up down clean health logs ps

up:
	docker compose up -d --wait postgres jaeger
	docker compose exec -T postgres sh -c 'psql -v ON_ERROR_STOP=1 -U "$$POSTGRES_USER" -d "$$POSTGRES_DB" -v agent_user="$$AGENT_DB_USER" -v agent_password="$$AGENT_DB_PASSWORD" -v nimbus_user="$$NIMBUS_DB_USER" -v nimbus_password="$$NIMBUS_DB_PASSWORD"' < bootstrap.sql
	CONFIG=$(CONFIG) docker compose up --build -d agent nimbusdesk

down:
	docker compose down

clean:
	docker compose down --volumes --remove-orphans

health:
	curl --fail --silent --show-error --retry 10 --retry-all-errors --retry-delay 2 http://localhost:8000/health
	@echo
	curl --fail --silent --show-error --retry 10 --retry-all-errors --retry-delay 2 http://localhost:8001/health
	@echo

logs:
	docker compose logs -f

ps:
	docker compose ps

seed:
	docker compose exec -T nimbusdesk python -m mlops.nimbusdesk
	docker compose exec -T agent python -m mlops.api

cli:
	docker compose exec agent python -m mlops.cli

CONFIG ?= baseline
CONCURRENCY ?= 4

eval:
	docker compose exec -T agent python -m mlops.experiment eval $(CONFIG) > eval-$(CONFIG).jsonl

load:
	docker compose exec -T agent python -m mlops.experiment load $(CONFIG) $(CONCURRENCY) > load-$(CONFIG)-$(CONCURRENCY).jsonl

test:
	docker compose exec -T agent python -m unittest mlops.test_contracts
