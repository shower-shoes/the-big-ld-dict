BOOK_RELEASE ?= $(or $(firstword $(wildcard $(ROOT)/bin/book-release ../../../../../bin/book-release)),../../src/root-enterprise/bin/book-release)
PUBLISH_EBOOK ?= 1
EDITION := $(notdir $(CURDIR))

.PHONY: publish ebook
../../src/root-enterprise/bin/book-release:
	$(MAKE) -C ../.. src/root-enterprise/bin/book-release

publish: book $(BOOK_RELEASE) $(if $(filter-out 0,$(PUBLISH_EBOOK)),ebook)
	"$(BOOK_RELEASE)" vectorize "build/$(EDITION).pdf" "build/publish/$(EDITION).pdf"

ebook:
	@set -eu; \
	mkdir -p build; \
	stage=$$(mktemp -d build/.ebook.XXXXXX); \
	trap 'rm -rf -- "$$stage"' EXIT; \
	$(READER) ebook --output "$$stage/$(EDITION).epub"; \
	epubcheck "$$stage/$(EDITION).epub"; \
	mv -f -- "$$stage/$(EDITION).epub" "build/$(EDITION).epub"
