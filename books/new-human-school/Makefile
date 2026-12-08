PYTHON ?= python3
PORT ?= 8411
BIND ?= 127.0.0.1
OPEN ?= xdg-open
READER = PYTHON="$(PYTHON)" ./bin/book
PDF := build/new-human-school.pdf

.PHONY: all website book pdf open-pdf ebook dict check serve
all: website

website book dict check:
	$(READER) $@

pdf: book
	"$(OPEN)" "$(PDF)"

open-pdf: pdf

serve: website
	$(PYTHON) -m http.server "$(PORT)" --bind "$(BIND)" --directory dist

include ../publish.mk
