PYTHON ?= python3
CLI = $(PYTHON) -B -m token_rewind

.PHONY: list test demo
list:
	$(CLI) --list

test:
	$(PYTHON) -B -m unittest discover

demo:
	$(CLI) --from-summary examples/report.json --template all --terminal --out wrapped/demo

.PHONY: previews
previews:
	$(CLI) --from-summary examples/report.json --template all --out wrapped/previews
	$(CLI) --from-summary examples/report.json --template all --lang en --out wrapped/previews
	cp wrapped/previews/wrapped-2026-shell-pixel.png templates/shell_pixel/previews/overview.png
	cp wrapped/previews/wrapped-2026-shell-pixel-en.png templates/shell_pixel/previews/overview-en.png
	cp wrapped/previews/wrapped-2026-receipt.png templates/receipt/previews/overview.png
	cp wrapped/previews/wrapped-2026-receipt-en.png templates/receipt/previews/overview-en.png
	cp wrapped/previews/wrapped-2026-pixel-card.png templates/pixel_card/previews/overview.png
	cp wrapped/previews/wrapped-2026-pixel-card-en.png templates/pixel_card/previews/overview-en.png
