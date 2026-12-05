SHELL := /bin/bash
LAB_02 := ../02_add-tool-calling

.PHONY: run setup start stop verify verify-live

run: setup
	@bash 05-smoke-test.sh
	@bash 06-run-agent.sh

setup:
	@set -euo pipefail; \
	for script in 00-check-host.sh 01-install-prerequisites.sh 02-install-ollama.sh 03-pull-models.sh; do \
		printf '\n==> Starting: %s (Lab 02)\n' "$$script"; \
		bash "$(LAB_02)/$$script"; \
	done
	@if [[ ! -x "$(LAB_02)/.venv/bin/python" ]]; then bash "$(LAB_02)/04-create-python-environment.sh"; fi

start:
	@bash 06-run-agent.sh

stop:
	@bash 99-stop-lab.sh

verify:
	@bash 05-smoke-test.sh

verify-live:
	@bash 05-smoke-test.sh --live
