PYTHON ?= python3
PORT ?= 8431
BIND ?= 127.0.0.1
OPEN ?= xdg-open
READER = PYTHON="$(PYTHON)" ./bin/book

.PHONY: all website book pdf open-pdf ebook dict check serve
all: website

website book dict check:
	$(READER) $@

pdf: book
	$(OPEN) "build/standard-human-nature.pdf"

open-pdf: pdf

serve: website
	$(PYTHON) -m http.server "$(PORT)" --bind "$(BIND)" --directory dist

include ../publish.mk
