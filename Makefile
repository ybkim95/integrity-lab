.PHONY: test verify stats figures site

PYTHON ?= python3

test:
	@for t in scripts/test_*.py; do echo "=== $$t ==="; $(PYTHON) "$$t" || exit 1; done

verify:
	PYTHONPATH=python $(PYTHON) -m integrity_lab.cli verify --full

stats:
	$(PYTHON) scripts/compute_v75_statistics.py

figures:
	$(PYTHON) scripts/generate_v75_nature_figures.py

site:
	$(PYTHON) scripts/build-ecosystem.py
