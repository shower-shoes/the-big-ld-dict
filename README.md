# The Big LD Dict

Run `make build` to produce `build/dictionary.pdf` with Python, Pandoc,
LuaLaTeX, and latexmk. `make` also opens the PDF.

The dictionary entries come from Sudocode. `make compilation` uses a nearby
Sudocode checkout when it has `usr/share/dict`, or fetches that directory
from GitHub. Set `DICT_SOURCE` to use a different dictionary directory or
`SUDOCODE_REMOTE` to select a different Git remote.

`make install` copies the PDF to `$PREFIX/share/the-big-ld-dict`.
`make develop` links the PDF from the checkout. `make uninstall` removes
the installed PDF, and `make clean` removes the local build outputs.
The prefix defaults to `~/.global`.
