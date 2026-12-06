#!/usr/bin/env python3
"""Check the lexicon and build the seven linked readers with Python's standard library."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from html import escape
import gzip
import json
import os
from pathlib import Path
import re
import string
import sys
from tempfile import NamedTemporaryFile
from urllib.parse import quote

PROJECT = Path(__file__).resolve().parents[1]
SOURCE = PROJECT / "src"


@dataclass(frozen=True)
class Book:
    key: str
    path: str
    title: str
    short: str
    mark: str
    dedication: str = ""

BOOKS = (
    Book("alpha", "logos-demos/alpha-omega", "Logos Demos", "α Ω", "α Ω"),
    Book("shn", "logos-demos/standard-human-nature", "Standard Human Nature", "SHN", "手",
         "For John Tooby."),
    Book("nhs", "shower-shoes/new-human-school", "New Human School", "NHS", "🍎🐍",
         "For Alan Turing."),
    Book("hns", "worse-is-better/human-nature-slang", "Human Nature Slang", "HNS", ">_"),
    Book("nsh", "the-third-mountain/nsh", "NSHhнη", "NSH", "山三"),
    Book("snh", "the-old-books/seneh-nahas-hasen", "Seneh · Nahas · Hasen", "SNH", "סנה"),
    Book("hsn", "thedynamiclinker/human-says-nonsense", "Humans, Science, Nature", "HSN", "⋮"),
)
BOOK = {book.key: book for book in BOOKS}
IMPORTS = {
    "alpha": (), "shn": ("alpha",), "nhs": ("alpha",),
    "hns": ("alpha",), "nsh": ("alpha", "shn", "nhs", "hns"), "snh": ("alpha",),
    "hsn": ("alpha", "shn", "nhs", "hns", "nsh", "snh"),
}
LAYERS = (
    ("atomics", "Atomics"), ("firmware", "Firmware"), ("bootloader", "Bootloader"),
    ("shn", "Standard Human Nature · Kernel Proper"), ("common", "Common words"),
    ("drivers", "Drivers"), ("arch", "Arch"),
)
CORE = tuple(layer for layer, _ in LAYERS[:5])
TERM_ID = re.compile(r"[^\s#\x00-\x1f\x7f]+")
SCOPE = re.compile(r"\s+@\s*\[([a-zA-Z0-9][a-zA-Z0-9_.-]*)\]\s*$")
VERSION = "0x0A P.A."
ASSETS = ("book.css", "reader.js")
WITNESS_FILES = ("concordance.tsv", "witnesses/asm", "witnesses/univ", "witnesses/big-ld-dict.json.gz")


class BookError(ValueError):
    pass


@dataclass(frozen=True)
class Term:
    body: tuple[str, ...]
    layer: str
    book: str
    scope: str | None = None


@dataclass(frozen=True)
class Definition:
    body: tuple[str, ...]
    scope: str | None = None
    group: str | None = None


def lines(path):
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.strip() and not line.lstrip().startswith("# "):
            yield f"{path}:{number}", line


def pairs(path):
    for site, line in lines(path):
        key, tab, value = line.partition("\t")
        if not tab or not TERM_ID.fullmatch(key) or "\t" in value:
            raise BookError(f"{site}: expected a term ID, one tab, and the value")
        yield site, key, value


def check_tokens(tokens, allowed, site):
    missing = dict.fromkeys(token for token in tokens if token not in allowed)
    if missing:
        raise BookError(f"{site}: terms unavailable here: {', '.join(missing)}")


class Lexicon:
    def __init__(self, sources, readers):
        self.sources = sources
        self.terms = {}
        self.labels = {}
        self.layers = {}
        self.chapters = {}
        self.views = {}
        self.variants = {}
        self.extensions = {}
        for layer, _ in LAYERS:
            path = sources["alpha"] / f"{layer}.tsv"
            if layer != "common" or path.exists():
                self.load(path, layer, "alpha", set(self.terms))
        self.load_labels(sources["alpha"] / "labels.tsv", "alpha")
        self.views["alpha"] = set(self.terms)
        if "alpha" in readers:
            self.chapters["alpha"] = self.reading("alpha", self.views["alpha"], required=False)
        core = {word for layer in CORE for word in self.layers.get(layer, ())}
        self.views["shn"] = core
        for key in ("shn", "nhs", "hns", "nsh", "snh", "hsn"):
            if key not in sources:
                continue
            imports = {
                "shn": core,
                "nhs": core,
                "hns": core,
                "nsh": core | {word for word, term in self.terms.items()
                               if term.book in ("shn", "nhs", "hns")},
                "snh": self.views["alpha"],
                "hsn": set(self.terms),
            }[key].copy()
            self.load(sources[key] / "terms.tsv", key, key, imports, required=key not in ("shn", "nhs"))
            for package in sorted((sources[key] / "packages").glob("*.tsv")):
                self.load(package, key, key, imports, package=True)
            self.load_labels(sources[key] / "labels.tsv", key)
            roots = set(self.extensions.get(key, ()))
            if key == "shn":
                roots.update(core)
            if key == "nhs" and key in readers:
                exports_path = sources["nhs"] / "exports.txt"
                exports = {word for _, line in lines(exports_path) for word in line.split()}
                check_tokens(sorted(exports), imports, exports_path)
                if not exports:
                    raise BookError("New Human School must export a vocabulary")
                roots.update(exports)
                imports = self.closure(roots, key)
            if key in readers:
                self.chapters[key] = self.reading(key, imports)
            used = {word for chapter in self.chapters.get(key, ()) for line in chapter["lines"] for word in line}
            self.views[key] = self.closure(used | roots, key)

    def load(self, path, layer, book, allowed, *, required=True, package=False):
        if not path.exists() and not required:
            return
        entries = self.layers.setdefault(layer, [])
        count = 0
        for site, key, value in pairs(path):
            count += 1
            annotation = SCOPE.search(value)
            scope = annotation[1] if annotation else None
            body = tuple((value[:annotation.start()] if annotation else value).split())
            if scope and (book == "alpha" or (not package and scope != book)):
                raise BookError(f"{site}: a built-in audience can only append its own scope")
            if package and (not scope or scope in BOOK):
                raise BookError(f"{site}: a package needs its own @ [scope]")
            if layer == "atomics":
                if body or len(key) != 1 or key not in string.punctuation:
                    raise BookError(f"{site}: an atomic is one ASCII punctuation character with no body")
            elif not body:
                raise BookError(f"{site}: only atomics may have an empty body")
            check_tokens(body, allowed, site)
            if book != "alpha":
                self.extensions.setdefault(book, set()).add(key)
            if key in self.terms:
                term = self.terms[key]
                if not scope and not (book == term.book == "alpha" and layer == term.layer != "atomics"):
                    raise BookError(f"{site}: append an @ [scope] definition for {key}")
                if key not in allowed or key in body:
                    raise BookError(f"{site}: invalid alternate definition for {key}")
                extra = Definition(body, scope, None if book == "alpha" else book)
                variants = self.variants.setdefault(key, [])
                if extra in variants or (scope == term.scope and body == term.body):
                    raise BookError(f"{site}: repeated definition for {key}")
                variants.append(extra)
                continue
            self.terms[key] = Term(body, layer, book, scope)
            allowed.add(key)
            entries.append(key)
        if required and not count:
            raise BookError(f"{path}: empty layer")

    def load_labels(self, path, book):
        if not path.exists():
            return
        for site, key, label in pairs(path):
            if key not in self.terms or self.terms[key].book != book:
                raise BookError(f"{site}: label must name an entry owned by this book")
            if key in self.labels or not label or any(char.isspace() for char in label):
                raise BookError(f"{site}: expected a unique, single-word label for {key}")
            self.labels[key] = label

    def reading(self, key, allowed, *, required=True):
        path = self.sources[key] / "reading.txt"
        if not path.exists() and not required:
            return []
        result = []
        for number, text in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            text = text.strip()
            if not text:
                continue
            site = f"{path}:{number}"
            if text.startswith("# "):
                result.append({"title": text[2:], "lines": []})
                continue
            if not result:
                raise BookError(f"{site}: begin the reading with a # heading")
            words = text.split()
            check_tokens(words, allowed, site)
            result[-1]["lines"].append(words)
        if not result or any(not chapter["lines"] for chapter in result):
            raise BookError(f"{path}: every chapter needs a line")
        return result

    def definitions(self, word, edition=None):
        term = self.terms[word]
        group = term.book if term.book != "alpha" else None
        all_definitions = (Definition(term.body, term.scope, group), *self.variants.get(word, ()))
        if edition is None:
            return all_definitions
        visible = {None, edition, *IMPORTS[edition]}
        return tuple(item for item in all_definitions if item.group in visible)

    def closure(self, roots, edition=None):
        result = set()
        pending = list(roots)
        while pending:
            word = pending.pop()
            if word not in result:
                result.add(word)
                for definition in self.definitions(word, edition):
                    pending.extend(definition.body)
        return result

    def label(self, word):
        return self.labels.get(word, word)

    def payload(self, roots, edition=None):
        return {
            word: {"label": self.label(word), "body": term.body, "group": term.book,
                   "definitions": [{"body": item.body, "scope": item.scope, "group": item.group}
                                   for item in self.definitions(word, edition)]}
            for word, term in self.terms.items() if word in roots
        }

    def dictionary_view(self, key):
        view = self.views[key]
        if key in ("alpha", "nhs", "shn"):
            return view
        return self.closure(view | self.views["shn"], key)


def json_text(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")


def write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists() or path.read_bytes() != content:
        with NamedTemporaryFile(dir=path.parent, prefix=f".{path.name}.", delete=False) as output:
            temporary = Path(output.name)
            try:
                output.write(content)
                output.close()
                temporary.chmod(0o644)
                temporary.replace(path)
            finally:
                temporary.unlink(missing_ok=True)


class Witnesses:
    def __init__(self, lexicon):
        alpha = lexicon.sources["alpha"]
        with gzip.open(alpha / "witnesses/big-ld-dict.json.gz", "rt", encoding="utf-8") as archive:
            entries = json.load(archive)
        self.texts = {
            f"boot/{name}": (alpha / "witnesses" / name).read_bytes().decode()
            for name in ("asm", "univ")
        }
        self.texts.update({f"big-ld-dict/{path}": text for path, text in entries.items()})
        self.terms = {}
        self.sources = {}
        self.boot_lines = {}
        for path, text in list(self.texts.items())[:2]:
            self.boot_lines[path] = text.splitlines()
        path = alpha / "concordance.tsv"
        with path.open(encoding="utf-8") as concordance:
            if concordance.readline().strip() != "source\tterm":
                raise BookError(f"{path}: expected source and term columns")
            for i, row in enumerate(concordance, 2):
                site = f"{path}:{i}"
                source, tab, word = row.rstrip("\r\n").partition("\t")
                if not tab or word not in lexicon.views["alpha"]:
                    raise BookError(f"{site}: unknown term {word!r}")
                boot, sep, number = source.partition(":")
                if sep and boot in self.boot_lines:
                    if not number.isdecimal() or not 1 <= int(number) <= len(self.boot_lines[boot]):
                        raise BookError(f"{site}: no boot line {source}")
                    source = boot
                    word = (word, number)
                elif source in self.texts and source not in self.boot_lines:
                    word = (word, "")
                else:
                    raise BookError(f"{site}: no witness {source}")
                if word in self.terms.setdefault(source, []):
                    raise BookError(f"{site}: repeated concordance pair")
                self.terms[source].append(word)
                links = self.sources.setdefault(word[0], [])
                if source not in links:
                    links.append(source)
        missing = set(self.texts) - self.terms.keys()
        if missing:
            raise BookError(f"Witnesses missing from concordance: {', '.join(sorted(missing))}")

    @staticmethod
    def anchor(path):
        return f"source-{quote(path, safe='')}"

    def render(self, lexicon):
        sections = []
        for path, text in self.texts.items():
            label = escape(path)
            links = []
            for term, number in self.terms[path]:
                line = f" (line {number})" if number else ""
                links.append(f'<a href="index.html#term-{quote(term, safe="")}">{escape(lexicon.label(term))}</a>{line}')
            ids = " · ".join(links)
            sections.append(f'<details id="{escape(self.anchor(path))}"><summary>{label}</summary>'
                            f'<p>{ids}</p><pre>{escape(text)}</pre></details>')
        return """<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Source witnesses · Logos Demos</title><link rel="stylesheet" href="book.css">
<body class="witnesses"><main><nav class="toc"><a href="index.html">Logos Demos · α Ω</a>
<a href="sources.html">Editorial notes</a></nav>
<h1>Source witnesses</h1>
<p>Open a witness to read its preserved text and find its related dictionary entries.</p>
<nav class="apparatus" aria-label="Download original source">
<a href="witnesses/asm" download>boot/asm</a><a href="witnesses/univ" download>boot/univ</a>
<a href="witnesses/big-ld-dict.json.gz" download>Big LD Dict archive</a>
<a href="concordance.tsv" download>Concordance</a></nav>
""" + "\n".join(sections) + """
</main><script>
function openWitness() {
  const witness = document.getElementById(decodeURIComponent(location.hash.slice(1)));
  if (witness) witness.open = true;
}
openWitness();
window.addEventListener("hashchange", openWitness);
</script></body></html>
"""


def section_anchor(index):
    return f"reading-{index + 1}"


NOTE_MARKUP = re.compile(
    r"\[([^\]]+)\]\((https?://[^\s)]+|witnesses/[\w.-]+|concordance\.tsv)\)"
    r"|`([^`]+)`|\*\*([^*]+)\*\*|\*([^*]+)\*"
)


def note_inline(line):
    out = []
    start = 0
    for match in NOTE_MARKUP.finditer(line):
        out.append(escape(line[start:match.start()]))
        label, url, code, bold, emphasis = match.groups()
        if url:
            out.append(f'<a href="{escape(url)}">{note_inline(label)}</a>')
        else:
            tag, text = ("code", code) if code is not None else (("strong", bold) if bold is not None else ("em", emphasis))
            out.append(f"<{tag}>{escape(text)}</{tag}>")
        start = match.end()
    out.append(escape(line[start:]))
    return "".join(out)


def notes_page(source, title, css):
    content = []
    for block in source.strip().split("\n\n"):
        rows = block.splitlines()
        if rows and all(row.startswith("- ") for row in rows):
            content.append("<ul>" + "".join(f"<li>{note_inline(row[2:])}</li>" for row in rows) + "</ul>")
        elif block.startswith("|") and len(rows) >= 3:
            cells = [[note_inline(cell.strip().replace(r"\|", "|")) for cell in
                      re.split(r"(?<!\\)\|", row.strip("|"))] for row in rows]
            head = "".join(f'<th scope="col">{cell}</th>' for cell in cells[0])
            table = ["<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>" for row in cells[2:]]
            content.append(f"<table><thead><tr>{head}</tr></thead><tbody>{''.join(table)}</tbody></table>")
        elif block.startswith("```"):
            content.append(f"<pre>{escape(block)}</pre>")
        else:
            paragraph = []
            for row in rows:
                heading = re.fullmatch(r"(#{1,3}) (.+)", row)
                if heading:
                    level = len(heading[1])
                    content.append(f"<h{level}>{note_inline(heading[2])}</h{level}>")
                else:
                    paragraph.append(row)
            if paragraph:
                content.append(f"<p>{note_inline(' '.join(paragraph))}</p>")
    return f"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)} · Sources</title><link rel="stylesheet" href="{css}">
<main class="notes"><nav class="toc"><a href="index.html">{escape(title)}</a></nav>
{''.join(content)}</main></html>
"""


class Reader:
    def __init__(self, lexicon, witnesses, output, edition):
        self.lexicon = lexicon
        self.witnesses = witnesses
        self.output = output
        self.home = edition
        self.folders = {edition: output}
        if edition == "hsn":
            self.folders = {book.key: output / book.key for book in BOOKS}
            self.folders["hsn"] = output

    def relative(self, start, target):
        return quote(os.path.relpath(target, self.folders[start]), safe="/.")

    def page_link(self, start, target):
        return self.relative(start, self.folders[target] / "index.html")

    def asset(self, start, name):
        return self.relative(start, self.output / name)

    def term_link(self, word):
        label = escape(self.lexicon.label(word))
        return f'<a class="word" data-term="{escape(word)}" href="#term-{quote(word, safe="")}">{label}</a>'

    def passage(self, words, *, prose=False):
        parts = []
        for word in words:
            if parts and not (prose and word == "."):
                parts.append(" ")
            parts.append(self.term_link(word))
        return "".join(parts)

    def render_readings(self, book):
        parts = []
        for index, chapter in enumerate(self.lexicon.chapters[book.key]):
            anchor = section_anchor(index)
            paragraphs = "\n".join(f"<p>{self.passage(line, prose=True)}</p>" for line in chapter["lines"])
            parts.append(
                f'<section class="reading" id="{anchor}"><h2>{escape(chapter["title"])}</h2>{paragraphs}</section>'
            )
        return "\n".join(parts)

    def dictionary(self, book):
        lex = self.lexicon
        layers = LAYERS if book.key in ("alpha", "shn", "nhs") else (
            (book.key, "New words"), ("imports", "Words used here"),
        )
        if book.key == "nhs":
            layers = (*layers, ("nhs", "New words"))
        view = lex.views[book.key]
        parts = []
        for layer, title in layers:
            if layer == "imports":
                ids = (word for word, term in lex.terms.items() if term.book != book.key)
            else:
                ids = lex.layers.get(layer, ())
            entries = []
            for word in ids:
                if word not in view:
                    continue
                senses = []
                for definition in lex.definitions(word, book.key):
                    body = self.passage(definition.body) if definition.body else '<span class="atomic">∎</span>'
                    scope = f' <small class="scope">@ [{escape(definition.scope)}]</small>' if definition.scope else ""
                    senses.append(f"<span>{body}{scope}</span>")
                body = '<br>'.join(senses)
                witnesses = ""
                if book.key == "alpha":
                    witnesses = " ".join(
                        f'<a class="witness-link" href="witnesses.html#{quote(self.witnesses.anchor(path), safe="")}"'
                        f' aria-label="{escape(path)}" title="{escape(path)}">§</a>'
                        for path in self.witnesses.sources.get(word, ())
                    )
                entries.append(
                    f'<div class="entry" data-entry="{escape(word)}" id="term-{escape(word)}">'
                    f'<dt>{self.term_link(word)}</dt><dd>{body} {witnesses}</dd></div>'
                )
            if entries:
                parts.append(f'<section class="layer" id="layer-{layer}"><h3>{escape(title)}</h3><dl>{"".join(entries)}</dl></section>')
        return "\n".join(parts)

    def extras(self, book):
        if book.key == "alpha":
            parts = ['<section class="credits" id="credits"><h2>The Nameless</h2><p>J / EP / R</p><dl>'
                     '<dt>J</dt><dd>J</dd><dt>EP</dt><dd>Evolutionary Psychology</dd>'
                     '<dt>R</dt><dd>Redactor</dd></dl></section>']
        else:
            parts = []
        sources = ["sources.html"] if self.notes_source(book) else []
        if book.key == "alpha":
            sources.append("witnesses.html")
        if sources:
            paths = {"sources.html": "Sources and editorial notes",
                     "witnesses.html": "Source witnesses and concordance"}
            parts.append("<nav class=\"apparatus\" aria-label=\"Sources\">" + " ".join(
                f'<a href="{quote(name)}">{paths[name]}</a>' for name in sources
            ) + "</nav>")
        return "".join(parts)

    def render(self, book):
        key = book.key
        lex = self.lexicon
        css = self.asset(key, "book.css")
        js = self.asset(key, "reader.js")
        site = self.page_link(key, self.home)
        current = {key: ' aria-current="page"'}
        nav = " ".join(
            f'<a href="{self.page_link(key, item.key)}"'
            f'{current.get(item.key, "")}>{escape(item.short)}</a>'
            for item in BOOKS if item.key in self.folders
        )
        mark = f'<p class="mark" aria-hidden="true">{escape(book.mark)}</p>'
        if key == "alpha":
            mark = '<img class="ld" src="ld.svg" alt="LD" width="324" height="360">'
        subtitle = {
            "alpha": '<p class="subtitle">α Ω</p>',
            "nhs": '<p class="subtitle">NHS · <bdi lang="he">נחש</bdi> · Nahas</p>',
            "snh": '<p class="subtitle">SNH · NHS · HSN</p>',
        }.get(key, "")
        dedication = f'<p class="dedication">{escape(book.dedication)}</p>' if book.dedication else ""
        author = '<p class="author">The Nameless</p>' if key == "alpha" else ""
        ring = "Ring 0" if key == "alpha" else "Part 二 · Ring 3"
        headings = " ".join(
            f'<a href="#{section_anchor(i)}">{escape(chapter["title"])}</a>'
            for i, chapter in enumerate(lex.chapters[key])
        )
        if key == "alpha":
            headings += " " + " ".join(
                f'<a href="#layer-{layer}">{escape(title)}</a>'
                for layer, title in LAYERS if lex.layers.get(layer)
            ) + ' <a href="#credits">Credits</a>'
        opening = f'<header class="cover">{mark}<div><p class="ring">{ring} <span>{VERSION}</span></p><h1>{escape(book.title)}</h1>{subtitle}{author}{dedication}</div></header>'
        readings = self.render_readings(book)
        portal_css = ""
        toc = f'<nav class="toc" aria-label="On this page">{headings} <a href="#dictionary">Dictionary</a></nav>'
        if key == "hsn":
            from portal import render_portal
            opening = ""
            readings = render_portal(
                lex.chapters[key], self.passage,
                lambda target: self.page_link(key, target),
            )
            portal_css = '<link rel="stylesheet" href="portal.css">'
            toc = ""
        display = f"{book.title} · α Ω" if key == "alpha" else book.title
        data = json_text(lex.payload(lex.views[key], key))
        apparatus = self.extras(book)
        return f"""<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(display)}</title>
<link rel="stylesheet" href="{css}">
{portal_css}
<script src="{js}" defer></script>
<body class="{key}">
<a class="skip" href="#main">Skip to content</a>
<header class="mast"><a href="{site}" class="brand">{escape(BOOK[self.home].title)}</a><nav aria-label="Books">{nav}</nav></header>
<main id="main">
{opening}
{toc}
{apparatus if key != "hsn" else ""}
{readings}
{apparatus if key == "hsn" else ""}
<section class="dictionary" id="dictionary">
<h2>Dictionary</h2>
<label class="filter" hidden>Find a word <input type="search" id="word-search" autocomplete="off"></label>
<p id="word-count" role="status"></p>
{self.dictionary(book)}
</section>
</main>
<footer><a href="{site}">{escape(BOOK[self.home].title)}</a></footer>
<dialog id="definition" aria-labelledby="definition-title">
<div class="dialog-tools"><button type="button" id="definition-back">Back</button><form method="dialog"><button type="submit">Close</button></form></div>
<h2 id="definition-title"></h2><div id="definition-body"></div><a id="entry-link">Go to dictionary entry</a>
</dialog>
<script id="lexicon" type="application/json">{data}</script>
</body>
</html>
"""

    def build(self):
        for key, folder in self.folders.items():
            book = BOOK[key]
            write(folder / "index.html", self.render(book).encode())
            notes = self.notes_source(book)
            if notes:
                css = self.asset(book.key, "book.css")
                page = notes_page(notes.read_text(encoding="utf-8"), book.title, css)
                write(folder / "sources.html", page.encode())
        for name in ASSETS:
            write(self.output / name, (SOURCE / name).read_bytes())
        if self.home == "hsn":
            write(self.output / "portal.css", (SOURCE / "portal.css").read_bytes())
        if self.witnesses:
            alpha = self.folders["alpha"]
            html = self.witnesses.render(self.lexicon).replace('href="book.css"', f'href="{self.asset("alpha", "book.css")}"')
            write(alpha / "witnesses.html", html.encode())
            write(alpha / "ld.svg", (SOURCE / "ld.svg").read_bytes())
            for name in WITNESS_FILES:
                write(alpha / name, (self.lexicon.sources["alpha"] / name).read_bytes())

    def notes_source(self, book):
        return notes_source(self.lexicon.sources[book.key])


def app_export(lexicon):
    chapters = lexicon.chapters["nsh"]
    words = (word for chapter in chapters for line in chapter["lines"] for word in line)
    return json_text({"chapters": chapters, "terms": lexicon.payload(lexicon.closure(words, "nsh"), "nsh")}) + "\n"


def graph_export(lexicon):
    audiences = {key: sorted(lexicon.dictionary_view(key)) for key in IMPORTS if key in lexicon.chapters}
    labels = {word for view in audiences.values() for word in view}
    return json_text({
        "terms": lexicon.payload(labels),
        "audiences": audiences,
        "imports": IMPORTS,
        "readings": lexicon.chapters,
    }) + "\n"


def notes_source(folder):
    return next((folder / name for name in ("SOURCES.md", "sources.md")
                 if (folder / name).is_file()), None)


def note_name(word):
    if re.fullmatch(r"[a-z0-9][a-z0-9_-]*", word):
        return word
    # Leave punctuation and nonportable characters out of wiki link targets.
    return "_" + word.encode().hex()


def export_dictionary(lexicon, key):
    folder = PROJECT / "etc/dict"
    manifest = PROJECT / "build/dict-files.json"
    view = lexicon.dictionary_view(key)
    names = {word: note_name(word) for word in view}

    def link(word):
        filename = names[word]
        label = lexicon.label(word)
        alias = f"|{label}" if label != filename and not any(c in label for c in "|[]") else ""
        return f"[[{filename}{alias}]]"

    previous = set(json.loads(manifest.read_text(encoding="utf-8"))) if manifest.is_file() else set()
    current = set(names.values())
    if folder.is_symlink():
        raise BookError(f"dictionary output is a symbolic link: {folder}")
    if folder.exists():
        for path in folder.iterdir():
            if path.is_symlink() or not path.is_file() or path.name not in current | previous:
                raise BookError(f"unexpected entry in generated dictionary: {path}")
    for word in lexicon.terms:
        if word in view:
            bodies = []
            for definition in lexicon.definitions(word, key):
                body = " ".join(map(link, definition.body)) if definition.body else "∎"
                suffix = f" @ [{definition.scope}]" if definition.scope else ""
                bodies.append(body + suffix)
            write(folder / names[word], f"# {lexicon.label(word)}\n\n".encode() +
                  ("\n".join(bodies) + "\n").encode())
    for name in previous - current:
        if note_name(name) == name or re.fullmatch(r"_[a-f0-9]+", name):
            (folder / name).unlink(missing_ok=True)
    write(manifest, (json_text(sorted(current)) + "\n").encode())
    print(f"{len(current)} extensionless entries → {folder}")


def sync_projects():
    workspace = PROJECT.parent.parent
    projects = {book.key: workspace / book.path for book in BOOKS}
    for key, project in projects.items():
        if (project / "etc/edition").read_text(encoding="utf-8").strip() != key:
            raise BookError(f"expected the {key} checkout at {project}")

    shared = ("src/book.py", "src/publishing.py", "src/print.tex", "src/epub.css", "src/ld.svg", "bin/book")
    shared += tuple(f"src/{name}" for name in ASSETS)
    for edition, dependencies in IMPORTS.items():
        if edition == "alpha":
            continue
        project = projects[edition]
        for name in shared:
            source = PROJECT / name
            write(project / name, source.read_bytes())
        (project / "bin/book").chmod(0o755)
        for key in dependencies:
            source = projects[key] / "etc"
            files = ["labels.tsv", "terms.tsv"] if key != "alpha" else [
                "labels.tsv", *(f"{layer}.tsv" for layer, _ in LAYERS),
            ]
            if edition == "hsn":
                files.extend(("reading.txt", "exports.txt", "SOURCES.md", "sources.md"))
                if key == "alpha":
                    files.extend(WITNESS_FILES)
            files.extend(str(path.relative_to(source)) for path in sorted((source / "packages").glob("*.tsv")))
            for name in files:
                if (source / name).is_file():
                    write(project / "etc/imports" / key / name, (source / name).read_bytes())
        print(f"Updated build tools and imported vocabulary in {project}")
    playground = workspace / "thedynamiclinker/super-human-nonsense"
    if (playground / "scripts/reader.py").is_file():
        sources = {key: project / "etc" for key, project in projects.items()}
        graph = graph_export(Lexicon(sources, set(sources)))
        write(playground / "etc/graph.json", graph.encode())
        print(f"Updated shared dictionary snapshot in {playground}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("check", "website", "book", "ebook", "dict", "trace", "sync", "graph"))
    parser.add_argument("term", nargs="?")
    parser.add_argument("--output", type=Path, help="override the site directory or PDF/EPUB path")
    parser.add_argument("--app", type=Path, help="also write the NSH or HSN build's help JSON to this path")
    args = parser.parse_args()
    if (args.command == "trace") != (args.term is not None):
        parser.error("trace requires a term and the other commands take no term")
    if args.output and args.command not in ("website", "book", "ebook", "graph"):
        parser.error("--output applies to website, book, ebook and graph")
    if args.app and args.command != "website":
        parser.error("--app applies to website")
    try:
        etc = PROJECT / "etc"
        key = (etc / "edition").read_text(encoding="utf-8").strip()
        if key not in BOOK:
            raise BookError(f"{etc / 'edition'}: unknown edition {key}")
        if args.command == "sync":
            if key != "alpha":
                raise BookError("sync from the Alpha Omega checkout")
            sync_projects()
            return 0
        if args.app and key not in ("nsh", "hsn"):
            raise BookError("--app requires the NSH or HSN edition")
        book = BOOK[key]
        sources = {dep: etc / "imports" / dep for dep in IMPORTS[key]}
        sources[key] = etc
        readers = set(sources) if key == "hsn" else {key}
        lexicon = Lexicon(sources, readers)
        witnesses = Witnesses(lexicon) if "alpha" in readers else None
        if args.command == "website":
            output = args.output.resolve() if args.output else PROJECT / "dist"
            Reader(lexicon, witnesses, output, key).build()
            if args.app:
                write(args.app, app_export(lexicon).encode())
            print(output / "index.html")
        elif args.command in ("book", "ebook"):
            from publishing import build_epub, build_pdf
            extension, build = ("pdf", build_pdf) if args.command == "book" else ("epub", build_epub)
            output = args.output.resolve() if args.output else PROJECT / f"build/{Path(book.path).name}.{extension}"
            build(book, lexicon, output, logo=SOURCE / "ld.svg", notes=notes_source(etc),
                  witnesses=witnesses if key == "alpha" else None)
            print(output)
        elif args.command == "dict":
            export_dictionary(lexicon, key)
        elif args.command == "graph":
            graph = graph_export(lexicon)
            if args.output:
                write(args.output, graph.encode())
            else:
                sys.stdout.write(graph)
        elif args.command == "trace":
            check_tokens([args.term], lexicon.terms, "trace")
            closure = lexicon.closure([args.term], key)
            for word in lexicon.terms:
                if word in closure:
                    for definition in lexicon.definitions(word, key):
                        suffix = f" @ [{definition.scope}]" if definition.scope else ""
                        print(f"{word}\t{' '.join(definition.body)}{suffix}")
        else:
            print(f"{len(lexicon.terms)} linked terms · {len(lexicon.layers['atomics'])} punctuation atomics")
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
