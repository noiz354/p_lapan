.PHONY: bootstrap dev test lint typecheck clean bench
.PHONY: test-regulatory-accuracy test-audit-integrity test-safe-rollout
.PHONY: test-unit test-integration test-adversarial

PYTHON ?= python
PYTEST ?= $(PYTHON) -m pytest

bootstrap:
	$(PYTHON) -m venv .venv
	.venv\Scripts\activate.bat && pip install -e ".[dev]"

dev:
	.venv\Scripts\activate.bat && $(PYTHON) -m api.routes --host 0.0.0.0 --port 8000

test:
	$(PYTEST) tests/ -v

test-regulatory-accuracy:
	$(PYTEST) tests/load_bearing/test_regulatory_accuracy.py -v -m regulatory_accuracy

test-audit-integrity:
	$(PYTEST) tests/load_bearing/test_audit_integrity.py -v -m audit_integrity

test-safe-rollout:
	$(PYTEST) tests/load_bearing/test_safe_rollout.py -v -m safe_rollout

test-unit:
	$(PYTEST) tests/unit/ -v

test-integration:
	$(PYTEST) tests/integration/ -v

test-adversarial:
	$(PYTEST) tests/adversarial/ -v

test-load-bearing: test-regulatory-accuracy test-audit-integrity test-safe-rollout

lint:
	$(PYTHON) -m ruff check .

typecheck:
	$(PYTHON) -m ruff check . --select F401

bench:
	$(PYTHON) -m pytest tests/ --benchmark

clean:
	if exist .venv rmdir /s /q .venv
	if exist *.egg-info rmdir /s /q *.egg-info
	if exist .pytest_cache rmdir /s /q .pytest_cache
	if exist htmlcov rmdir /s /q htmlcov
