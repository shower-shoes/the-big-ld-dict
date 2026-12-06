PYTHON ?= python3
PORT ?= 8000
BIND ?= 127.0.0.1
READER = PYTHON="$(PYTHON)" ./bin/book

.PHONY: all website book ebook dict check serve
all: website

website book ebook dict check:
	$(READER) $@

serve: website
	$(PYTHON) -m http.server "$(PORT)" --bind "$(BIND)" --directory dist

.PHONY: build
build: website
