PYTHON ?= python3
PORT ?= 8450
OPEN ?= xdg-open
BIND ?= 127.0.0.1
READER = PYTHON="$(PYTHON)" ./bin/book

.PHONY: all website book pdf open-pdf ebook dict check serve
all: website

website book dict check:
	$(READER) $@

pdf: book
	$(OPEN) "build/nsh.pdf"

open-pdf: pdf

serve: website
	$(PYTHON) -m http.server "$(PORT)" --bind "$(BIND)" --directory dist

include ../publish.mk
