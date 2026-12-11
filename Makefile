.DEFAULT_GOAL := open

PREFIX ?= $(HOME)/.global
prefix := $(DESTDIR)$(PREFIX)
SUDOCODE_REMOTE ?= https://github.com/thedynamiclinker/the-book-of-users.git
DICT_SOURCE ?= $(firstword $(wildcard \
	../the-book-of-users/usr/share/dict \
	../../thedynamiclinker/the-book-of-users/usr/share/dict \
	../../logos-demos/sudocode/mnt/user/usr/share/dict))
OPEN ?= xdg-open
PYTHON ?= python3
PANDOC ?= pandoc
LATEXMK ?= latexmk
BOOK_RELEASE ?= $(or $(firstword $(wildcard $(ROOT)/src/logos-demos/logos-demos/bin/book-release ../../logos-demos/logos-demos/bin/book-release)),src/logos-demos/bin/book-release)
PUBLISH_EBOOK ?= 1
PDF := build/dictionary.pdf
ROOT_PDF := $(CURDIR)/the-big-ld-dict.pdf
install_dir := $(prefix)/share/the-big-ld-dict
install_pdf := $(install_dir)/$(notdir $(PDF))
EDITIONS := alpha-omega standard-human-nature new-human-school human-nature-slang \
	nsh seneh-nahas-hasen human-says-nonsense
edition_target_books := book
edition_target_ebooks := ebook
edition_target_check := check
edition_target_dict := dict

.PHONY: compilation build pdf open open-pdf install develop clean uninstall \
	books ebooks check dict website sync manuscript publish ebook
compilation:
	@set -eu; \
	if [ -d compilation ]; then exit 0; fi; \
	temporary=$$(mktemp -d compilation.tmp.XXXXXX); \
	trap 'rm -rf -- "$$temporary"' EXIT; \
	trap 'exit 1' HUP INT TERM; \
	source="$(DICT_SOURCE)"; \
	if [ -z "$$source" ]; then \
		GIT_TERMINAL_PROMPT=$${GIT_TERMINAL_PROMPT:-0} git clone --depth=1 --filter=blob:none --sparse -- "$(SUDOCODE_REMOTE)" "$$temporary/users"; \
		git -C "$$temporary/users" sparse-checkout set usr/share/dict compilation/usr/share/dict; \
		source="$$temporary/users/usr/share/dict"; \
		if [ ! -d "$$source" ]; then source="$$temporary/users/compilation/usr/share/dict"; fi; \
	fi; \
	if [ ! -d "$$source" ]; then printf 'Dictionary source directory missing: %s\n' "$$source" >&2; exit 1; fi; \
	cp -a -- "$$source" "$$temporary/dict"; \
	mv -nT -- "$$temporary/dict" compilation; \
	test -d compilation

manuscript: compilation
	@mkdir -p build
	$(PYTHON) assemble.py compilation build/entries.md build/unresolved-links.md

build: manuscript
	$(PANDOC) --from=markdown-raw_html --to=latex --top-level-division=chapter --lua-filter=atomic.lua --output=build/entries.tex build/entries.md
	$(LATEXMK) -lualatex -interaction=nonstopmode -halt-on-error -outdir=build dictionary.tex

src/logos-demos/bin/book-release:
	git clone --depth=1 --branch master https://github.com/logos-demos/logos-demos.git src/logos-demos

publish: build $(BOOK_RELEASE) $(if $(filter-out 0,$(PUBLISH_EBOOK)),ebook)
	"$(BOOK_RELEASE)" vectorize "$(PDF)" build/publish/dictionary.pdf

ebook: manuscript $(BOOK_RELEASE)
	{ printf '# Preface\n\n'; cat build/entries.md; } > build/ebook.md
	"$(BOOK_RELEASE)" ebook build/ebook.md build/publish/dictionary.epub --metadata 'title=The Big LD Dict' --metadata lang=en

pdf: build
	cp -- "$(PDF)" "$(ROOT_PDF)"
	@$(OPEN) "$(ROOT_PDF)"

open open-pdf: pdf

books ebooks check dict:
	@set -e; for edition in $(EDITIONS); do \
		$(MAKE) -C "books/$$edition" $(edition_target_$@); \
	done

website:
	$(MAKE) -C books/human-says-nonsense website

sync:
	$(MAKE) -C books/alpha-omega sync

install: build
	install -DT -m 644 "$(PDF)" "$(install_pdf)"

develop: build
	install -d "$(install_dir)"
	ln -sfnT "$(abspath $(PDF))" "$(install_pdf)"

clean:
	rm -rf -- build

uninstall:
	rm -f -- "$(install_pdf)"
