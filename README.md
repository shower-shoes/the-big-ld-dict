# Humans, Science, Nature

The Nameless · 0x0A P.A.

| Target | Output |
| --- | --- |
| `make website` | `dist/index.html` |
| `make book` | `build/humans-science-nature.pdf` |
| `make ebook` | `build/humans-science-nature.epub` |
| `make dict` | `etc/dict/` |
| `make check` | Validate term definitions and reading references |

All targets use this checkout's files. The site and dictionary need Python 3.9 or newer and Make. The ebook uses Pandoc for source notes. The PDF also uses LuaLaTeX with the packages in `src/print.tex`, Libertinus Serif and Sans, DejaVu Sans and Sans Mono, and the Noto CJK, Hebrew and Emoji fonts used by the edition.

Edit the linked reading in `etc/reading.txt`. Add each definition as a term ID, a tab and space-separated IDs that are already defined. Labels in `etc/labels.tsv` control the printed form. Headings and source apparatus carry editorial and navigation text. The reading and definitions are checked against the edition's vocabulary.

Open the generated `etc/dict` as a folder root in YHWH. Each extensionless note has one definition. The wiki links use the actual filenames, with aliases for display. Plain lowercase IDs keep their names. IDs containing punctuation or other nonportable characters use an underscore followed by the UTF-8 hexadecimal form. For example, the less-than mark lives in `_3c`.

`etc/imports` and the shared build tools are snapshots distributed with this edition. In the multi-repo workspace, refresh them using `make sync` from Alpha Omega. The edition's own reading and definitions stay in its local `etc`.

The website builds all seven readers into the same offline bundle. Its six entrance readings live in `etc/reading.txt`, and the portal layout lives in `src/portal.py` and `src/portal.css`.
