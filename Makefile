PYTHON ?= python3
READER = PYTHON="$(PYTHON)" ./bin/book

.PHONY: all website book ebook dict check
all: website

website book ebook dict check:
	$(READER) $@

.PHONY: build
build: website
