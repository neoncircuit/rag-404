# Shortcuts for the usual commands. See AGENTS.md -> Commands.
.DEFAULT_GOAL := help
.PHONY: help dev demo check test

help: ## List the available commands
	@grep -E '^[a-z]+:.*##' $(MAKEFILE_LIST) | sed 's/:.*## /\t/'

dev: ## Start the API and the live page (8404 and 8405)
	@./run.sh --dev

demo: ## Start the finished app and get it ready to show
	@./run.sh --demo

check: ## Python checks and the same frontend checks as CI
	@cd apps/backend-py && .venv/bin/python scripts/check.py
	@cd apps/frontend-ts && pnpm lint
	@cd apps/frontend-ts && pnpm typecheck
	@cd apps/frontend-ts && pnpm test
	@cd apps/frontend-ts && pnpm build

test: ## Unit tests only for Python and frontend
	@cd apps/backend-py && .venv/bin/python -m pytest tests/ -m "not integration" -q
	@cd apps/frontend-ts && pnpm test
