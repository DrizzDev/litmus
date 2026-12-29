.PHONY: setup format check verify

PYTHON ?= python
SOURCES = src runner

# A local style checker runs when it is present and is skipped when it is not.
STYLE = $(wildcard tools/__main__.py)

setup:
	$(PYTHON) -m pip install -e ".[dev,runner]"
	$(PYTHON) -m pre_commit install

format:
	$(PYTHON) -m ruff check --fix $(SOURCES)
	$(if $(STYLE),$(PYTHON) -m tools --fix)
	$(PYTHON) -m ruff format $(SOURCES)

check:
	$(PYTHON) -m ruff check $(SOURCES)
	$(PYTHON) -m ruff format --check $(SOURCES)
	$(if $(STYLE),$(PYTHON) -m tools)
	$(PYTHON) -m pyright --pythonpath "$$($(PYTHON) -c 'import sys; print(sys.executable)')"

# Run every task's solution and foils through the real environment with a scripted agent. Costs nothing.
verify:
	$(PYTHON) -m litmus verify
