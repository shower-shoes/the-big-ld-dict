# The Big LD Dict

Run `make build` to produce `build/dictionary.pdf` with Python, Pandoc,
LuaLaTeX, and latexmk. `make` also opens the PDF.

The dictionary entries come from `usr/share/dict` in The Book of Users.
`make compilation` uses a nearby vault checkout or Sudocode's `mnt/user`
clone when available. Otherwise it fetches the directory from GitHub.
Set `DICT_SOURCE` to use a different dictionary directory or
`SUDOCODE_REMOTE` to select a different Git remote. An existing `compilation/`
directory is reused as a local snapshot.

`make publish` builds a print proof with outlined fonts and a validated EPUB
under `build/publish/`. Use `make ebook` for the EPUB or
`make publish PUBLISH_EBOOK=0` for the print proof. The print proof requires
Ghostscript, qpdf and Poppler. The ebook requires Pandoc and EPUBCheck.

`make install` copies the PDF to `$PREFIX/share/the-big-ld-dict`.
`make develop` links the PDF from the checkout. `make uninstall` removes
the installed PDF, and `make clean` removes the local build outputs.
The prefix defaults to `~/.global`.

## Linked dictionary books

| Edition | Scope |
| --- | --- |
| [Logos Demos · α Ω](books/alpha-omega/) | Kernel vocabulary, concordance, and source witnesses |
| [Standard Human Nature](books/standard-human-nature/) | Human behavior, learning, and social life |
| [New Human School](books/new-human-school/) | Counting, language, observation, and cooperation |
| [Human Nature Slang](books/human-nature-slang/) | Shell and AI vocabulary |
| [NSHhнη](books/nsh/) | The YHWH app and shell guide |
| [Seneh · Nahas · Hasen](books/seneh-nahas-hasen/) | Biblical Hebrew and word echoes |
| [Humans, Science, Nature](books/human-says-nonsense/) | An introduction and a linked web edition of all seven books |

| Target | Output |
| --- | --- |
| `make website` | The offline seven-book reader at `books/human-says-nonsense/dist/index.html` |
| `make books` | One PDF per edition in its `build/` directory |
| `make ebooks` | One EPUB per edition in its `build/` directory |
| `make dict` | Extensionless entries for each edition in its `etc/dict/` directory |
| `make check` | Validation of every edition's definitions and reading references |
| `make sync` | Updated shared build tools and vocabulary imports for the seven editions |

Build an individual edition with its own Makefile, for example
`make -C books/new-human-school publish`. Each edition writes its outlined PDF
under its own `build/publish/` and its EPUB under `build/`.
