PYTHON ?= python3
CLI = $(PYTHON) -B -m token_rewind

.PHONY: list test demo
list:
	$(CLI) --list

test:
	$(PYTHON) -B -m unittest discover

demo:
	$(CLI) --from-summary examples/report.json --out wrapped/demo
