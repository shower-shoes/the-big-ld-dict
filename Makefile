PYTHON ?= python3
PORT ?= 8410
BIND ?= 127.0.0.1
OPEN ?= xdg-open
READER = PYTHON="$(PYTHON)" ./bin/book
PDF := build/seneh-nahas-hasen.pdf

.PHONY: all website book pdf open-pdf ebook dict check serve
all: website

website book ebook dict check:
	$(READER) $@

pdf: book

open-pdf: pdf
	"$(OPEN)" "$(PDF)"

serve: website
	$(PYTHON) -m http.server "$(PORT)" --bind "$(BIND)" --directory dist
