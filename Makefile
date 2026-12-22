# Shortcuts for the usual commands. See AGENTS.md -> Commands.
.DEFAULT_GOAL := help
.PHONY: help dev check test

help: ## List the available commands
	@grep -E '^[a-z]+:.*##' $(MAKEFILE_LIST) | sed 's/:.*## /\t/'

dev: ## Repair the environment and start the app
	@./run.sh

check: ## Format check, lint and unit tests, same as CI
	@cd apps/backend-py && .venv/bin/python scripts/check.py

test: ## Unit tests only
	@cd apps/backend-py && .venv/bin/python -m pytest tests/ -m "not integration" -q
