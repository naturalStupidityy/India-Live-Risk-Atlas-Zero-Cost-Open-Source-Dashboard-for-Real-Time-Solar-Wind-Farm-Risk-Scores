# India Renewable Energy Risk Analytics - Makefile

.PHONY: help install dev build test lint format clean deploy registry docs

# Default target
.DEFAULT_GOAL := help

# Variables
PYTHON := python3.11
PIP := pip
DOCKER := docker
DOCKER_COMPOSE := docker-compose
PROJECT_NAME := india-risk-analytics
API_PORT := 8000

# Help target
help: ## Show this help message
	@echo 'Usage: make [target]'
	@echo ''
	@echo 'Targets:'
	@awk 'BEGIN {FS = ":.*##"; printf "\n"} /^[a-zA-Z_-]+:.*?##/ { printf "  %-20s %s\n", $$1, $$2 }' $(MAKEFILE_LIST)

# Installation targets
install: ## Install Python dependencies
	$(PIP) install -r requirements.txt

dev-install: ## Install development dependencies
	$(PIP) install -r requirements-dev.txt
	$(PIP) install -e .

# Development targets
dev: ## Start development environment
	$(DOCKER_COMPOSE) -f docker-compose.yml -f docker-compose.dev.yml up -d

dev-logs: ## View development logs
	$(DOCKER_COMPOSE) -f docker-compose.yml -f docker-compose.dev.yml logs -f

dev-stop: ## Stop development environment
	$(DOCKER_COMPOSE) -f docker-compose.yml -f docker-compose.dev.yml down

# Build targets
build: ## Build Docker images
	$(DOCKER_COMPOSE) build

build-no-cache: ## Build Docker images without cache
	$(DOCKER_COMPOSE) build --no-cache

# Testing targets
test: ## Run tests
	$(PYTHON) -m pytest tests/ -v --cov=models --cov=api --cov-report=html

test-unit: ## Run unit tests only
	$(PYTHON) -m pytest tests/unit/ -v

test-integration: ## Run integration tests only
	$(PYTHON) -m pytest tests/integration/ -v

test-coverage: ## Generate coverage report
	$(PYTHON) -m pytest tests/ --cov=models --cov=api --cov-report=term-missing --cov-report=html

# Code quality targets
lint: ## Run linting
	$(PYTHON) -m flake8 models/ api/ ingestion/
	$(PYTHON) -m mypy models/ api/ ingestion/

format: ## Format code
	$(PYTHON) -m black models/ api/ ingestion/
	$(PYTHON) -m isort models/ api/ ingestion/

check-format: ## Check code formatting
	$(PYTHON) -m black --check models/ api/ ingestion/
	$(PYTHON) -m isort --check-only models/ api/ ingestion/

# Model targets
models-train: ## Train all risk models
	$(PYTHON) -m models.train_all

models-validate: ## Validate all risk models
	$(PYTHON) -m models.validate_all

models-test: ## Test model predictions
	$(PYTHON) -m models.test_predictions

# Data targets
data-ingest: ## Run data ingestion pipeline
	$(PYTHON) -m ingestion.main

data-process: ## Process ingested data
	$(PYTHON) -m ingestion.processor

data-validate: ## Validate data quality
	$(PYTHON) -m ingestion.validator

# API targets
api-run: ## Run API server
	$(PYTHON) -m uvicorn api.server:app --host 0.0.0.0 --port $(API_PORT) --reload

api-test: ## Test API endpoints
	$(PYTHON) -m pytest tests/api/ -v

# Dashboard targets
dashboard-install: ## Install dashboard dependencies
	cd dashboard && npm install

dashboard-dev: ## Start dashboard development server
	cd dashboard && npm start

dashboard-build: ## Build dashboard for production
	cd dashboard && npm run build

# Registry targets
registry: ## Generate model and data registry
	$(PYTHON) registry/generate_registry.py

registry-validate: ## Validate registry files
	$(PYTHON) -c "import json; json.load(open('registry/models.json')); json.load(open('registry/data_sources.json')); print('Registry files are valid')"

# Documentation targets
docs: ## Generate documentation
	$(PYTHON) -m sphinx.cmd.build -b html docs/ docs/_build/html

docs-serve: ## Serve documentation locally
	cd docs/_build/html && $(PYTHON) -m http.server 8080

# Deployment targets
deploy-local: ## Deploy locally with Docker
	$(DOCKER_COMPOSE) up -d

deploy-prod: ## Deploy to production
	$(DOCKER_COMPOSE) -f docker-compose.yml -f docker-compose.prod.yml up -d

deploy-staging: ## Deploy to staging
	$(DOCKER_COMPOSE) -f docker-compose.yml -f docker-compose.staging.yml up -d

# Utility targets
clean: ## Clean up build artifacts and caches
	rm -rf build/ dist/ *.egg-info/
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete
	find . -type d -name ".pytest_cache" -delete
	find . -type d -name ".mypy_cache" -delete

clean-docker: ## Clean up Docker containers and images
	$(DOCKER_COMPOSE) down --rmi all --volumes --remove-orphans
	$(DOCKER) system prune -f

logs: ## View all service logs
	$(DOCKER_COMPOSE) logs -f

logs-api: ## View API logs only
	$(DOCKER_COMPOSE) logs -f api

logs-worker: ## View worker logs only
	$(DOCKER_COMPOSE) logs -f worker

status: ## Check service status
	$(DOCKER_COMPOSE) ps

# Database targets
db-migrate: ## Run database migrations
	$(PYTHON) -m db.migrate

db-backup: ## Backup database
	docker exec $(PROJECT_NAME)-api-1 cp /app/data/risk_analytics.duckdb /backup/risk_analytics_$(shell date +%Y%m%d_%H%M%S).duckdb

db-restore: ## Restore database (specify BACKUP_FILE)
	docker exec $(PROJECT_NAME)-api-1 cp $(BACKUP_FILE) /app/data/risk_analytics.duckdb

# Monitoring targets
monitor: ## Start monitoring stack
	$(DOCKER_COMPOSE) -f docker-compose.monitoring.yml up -d

monitor-stop: ## Stop monitoring stack
	$(DOCKER_COMPOSE) -f docker-compose.monitoring.yml down

# Google Sheets integration targets
sheets-setup: ## Setup Google Sheets integration
	$(PYTHON) integrations/google_sheets_bridge.py

sheets-test: ## Test Google Sheets connection
	$(PYTHON) -c "from integrations.google_sheets_bridge import GoogleSheetsBridge; bridge = GoogleSheetsBridge('test'); print('Google Sheets integration working')"

# Tableau integration targets
tableau-config: ## Generate Tableau configuration
	$(PYTHON) scripts/generate_tableau_config.py

# Development utilities
jupyter: ## Start Jupyter notebook server
	$(PYTHON) -m jupyter notebook --ip=0.0.0.0 --port=8888 --no-browser --allow-root

shell: ## Open Python shell with project context
	$(PYTHON) -c "import IPython; IPython.embed()"

env-check: ## Check environment setup
	@echo "Python version: $(shell $(PYTHON) --version)"
	@echo "Docker version: $(shell $(DOCKER) --version)"
	@echo "Docker Compose version: $(shell $(DOCKER_COMPOSE) --version)"
	@echo "Project root: $(PROJECT_ROOT)"

# CI/CD targets
ci-test: ## Run CI tests
	$(MAKE) lint
	$(MAKE) check-format
	$(MAKE) test-coverage
	$(MAKE) registry-validate

ci-build: ## Build for CI
	$(MAKE) build
	$(MAKE) test
	$(MAKE) registry

ci-deploy: ## Deploy from CI
	$(MAKE) deploy-prod
	$(MAKE) sheets-setup

# Release targets
release-patch: ## Create patch release
	$(PYTHON) scripts/bump_version.py patch
	$(MAKE) registry
	$(MAKE) docs

release-minor: ## Create minor release
	$(PYTHON) scripts/bump_version.py minor
	$(MAKE) registry
	$(MAKE) docs

release-major: ## Create major release
	$(PYTHON) scripts/bump_version.py major
	$(MAKE) registry
	$(MAKE) docs

# Helpful aliases
up: deploy-local ## Alias for deploy-local
down: clean-docker ## Alias for clean-docker
restart: ## Restart all services
	$(DOCKER_COMPOSE) restart

# Print environment info
env-info: ## Print environment information
	@echo "=== Environment Information ==="
	@echo "Project: $(PROJECT_NAME)"
	@echo "Python: $(PYTHON)"
	@echo "Docker: $(DOCKER)"
	@echo "API Port: $(API_PORT)"
	@echo "==============================="

# Interactive targets
menu: ## Show interactive menu
	@echo "Select a target:"
	@echo "1. Development setup"
	@echo "2. Production deployment"
	@echo "3. Run tests"
	@echo "4. Generate documentation"
	@echo "5. Clean up"
	@read -p "Enter choice [1-5]: " choice; \
	case $$choice in \
		1) $(MAKE) dev-install && $(MAKE) dev ;; \
		2) $(MAKE) deploy-prod ;; \
		3) $(MAKE) test ;; \
		4) $(MAKE) docs ;; \
		5) $(MAKE) clean ;; \
		*) echo "Invalid choice" ;; \
	esac