# Logos Demos · α Ω

The Nameless · 0x0A P.A.

| Target | Output |
| --- | --- |
| `make website` | `dist/index.html` |
| `make serve` | Local preview at `http://127.0.0.1:8430/` |
| `make pdf` | `build/alpha-omega.pdf` |
| `make ebook` | `build/alpha-omega.epub` |
| `make dict` | `etc/dict/` |
| `make check` | Validate term definitions and reading references |

Run `make serve PORT=8080` to use a different port. Press Ctrl+C to stop the server.

All targets use this checkout's files. The site and dictionary need Python 3.9 or newer and Make. The ebook uses Pandoc for source notes. The PDF also uses LuaLaTeX with the packages in `src/print.tex`, Libertinus Serif and Sans, DejaVu Sans and Sans Mono, and the Noto CJK, Hebrew and Emoji fonts used by the edition.

Edit the linked reading in `etc/reading.txt`. Add each definition as a term ID, a tab and space-separated IDs that are already defined. IDs and printed labels in `etc/labels.tsv` are single words with no whitespace. Use separate links for a phrase. Headings and source apparatus carry editorial and navigation text. The reading and definitions are checked against the edition's vocabulary.

Open the generated `etc/dict` as a folder root in YHWH. Each extensionless note has one headword and one or more definition lines. The wiki links use the actual filenames, with aliases for display. Plain lowercase IDs keep their names. IDs containing punctuation or other nonportable characters use an underscore followed by the UTF-8 hexadecimal form. For example, the less-than mark lives in `_3c`.

Alpha Omega also uses Noto Sans Arabic, Coptic, Runic, Old Italic, Imperial Aramaic, Phoenician and Egyptian Hieroglyphs.

The alphabet and language layers, concordance, and three source witnesses live in `etc`. The source archive includes every original Big LD Dict text. The PDF attaches the complete archive. The EPUB includes each witness in a readable appendix. The website offers the source texts and concordance together.

The Alpha Omega `src` directory is the canonical shared builder. In the multi-repo workspace, `make sync` refreshes the shared build tools and imported vocabulary in all six companions. Commit those snapshots with a changed edition when publishing its source. Each companion can then rebuild from its own checkout.

Use `./bin/book trace before` to print the ordered definitions behind a single term.

## Definition lines and scopes

Kernel entries can repeat an ID on a later row in the same layer to add a sense. Each row uses the words already defined above it. The first sense supplies the base meaning. Alternate senses travel with the word.

A userspace book can append a sense to a word it imports. Put the same ID, a tab and the linked words in its `etc/terms.tsv`, then finish that row with the book's tag, such as `@ [hns]`. The kernel lines stay at the top of that word. The six built-in scopes are `shn`, `nhs`, `hns`, `nsh`, `snh`, and `hsn`.

A userspace checkout also reads `etc/packages/*.tsv` in filename order. Each row in a package gets its own tag, such as `@ [field.notes]`. Use a package name made of letters, digits, dots, underscores or hyphens. Packages can contribute words and append senses. A book sees its own packages and the scopes of the editions it imports.

The same lines appear in `make dict` and in the linked site, print book and ebook. To compare senses across all six built-in scopes, open `source` in Human Says Nonsense or Super Human Nonsense. `make sync` refreshes both websites from the shared graph.
