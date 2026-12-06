PYTHON ?= python3
BOOK := ../../logos-demos/alpha-omega/book.py

.PHONY: build check
build:
	$(PYTHON) $(BOOK) build --output dist

check:
	$(PYTHON) $(BOOK) check
