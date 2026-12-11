# Convenience targets for the local workflow.
PYTHON ?= python

.PHONY: help install test data sweep clean

help:
	@echo "install  create/refresh the editable environment"
	@echo "test     run the test suite"
	@echo "data     verify the packaged INE dataset against the census workbook"
	@echo "sweep    reproduce one fixed-cost sweep (n=50, 100-1000 t per farm)"
	@echo "clean    remove local artefacts"

install:
	$(PYTHON) -m pip install -e ".[dev]"

test:
	$(PYTHON) -m pytest

data:
	$(PYTHON) scripts/build_ine_dataset.py

sweep:
	farms-logistics-benchmark --n 50 --prod-min 100 --prod-max 1000

clean:
	rm -rf out .pytest_cache build dist *.egg-info src/*.egg-info
	find . -name "__pycache__" -type d -prune -exec rm -rf {} +
