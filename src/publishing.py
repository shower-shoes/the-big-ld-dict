"""Publish a validated reader as a LuaLaTeX PDF or a reflowable EPUB 3."""

from html import escape
from itertools import islice
import os
from pathlib import Path
import re
from shutil import copyfile
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo


ASSETS = Path(__file__).resolve().parent
LAYERS = {
    "atomics": "Atomics",
    "firmware": "Firmware",
    "bootloader": "Bootloader",
    "shn": "Standard Human Nature · Kernel Proper",
    "common": "Common words",
    "nhs": "New words",
    "drivers": "Drivers",
    "arch": "Arch",
}
VERSION = "0x0A P.A."


def book_subtitle(book):
    return {"alpha": "α Ω", "nhs": "נחש · Nahas", "snh": "SNH · NHS · HSN"}.get(book.key, book.short)


def ring(book):
    return "Ring 0" if book.key == "alpha" else "Part 二 · Ring 3"


def term_anchor(word):
    return "term-" + word.encode().hex()


def grouped_terms(book, lexicon):
    groups = {}
    for word, term in lexicon.terms.items():
        if word not in lexicon.views[book.key]:
            continue
        layer = term.layer
        if book.key not in ("alpha", "shn", "nhs"):
            layer = "local" if term.book == book.key else "imports"
        groups.setdefault(layer, []).append(word)
    if book.key not in ("alpha", "shn", "nhs"):
        return [(title, groups[layer]) for layer, title in
                (("local", "New words"), ("imports", "Words used here")) if layer in groups]
    return [(LAYERS[layer], words) for layer, words in groups.items()]


def passage(ids, get_link, *, prose=False):
    out = []
    for word in ids:
        if out and not (prose and word == "."):
            out.append(" ")
        out.append(get_link(word))
    return "".join(out)


def run(args, **options):
    result = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, **options)
    if result.returncode:
        raise OSError(f"{args[0]} exited with status {result.returncode}\n" +
                      "\n".join(result.stdout.splitlines()[-35:]))
    return result.stdout


def notes_markup(path, format_, witness_links):
    if not path:
        return ""
    text = path.read_text(encoding="utf-8")
    # Keep the apparatus's one-character mark column narrower than its prose.
    text = text.replace("| Mark | Operation for the reader |\n| --- | --- |",
                        "| Mark | Operation for the reader |\n| ---------- | ------------------------------------------ |")
    text = text.replace(r"`\|`", "&#124;")
    # Notes point to the witness appendix inside a published edition.
    for source, dest in witness_links.items():
        pattern = r"\[([^\[\]\n]+)\]\(" + re.escape(source) + r"\)"
        text = re.sub(pattern, lambda match: f"[{match[1]}]({dest})" if dest else match[1], text)
    return run(["pandoc", "--from=markdown+smart", f"--to={format_}"], input=text)


def tex_escape(text):
    special = {
        "\\": r"\textbackslash{}", "#": r"\#", "$": r"\$", "%": r"\%", "&": r"\&",
        "_": r"\_", "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}", "<": r"\textless{}", ">": r"\textgreater{}",
        '|': r"\textbar{}", '"': r"\textquotedbl{}",
    }
    return "".join(special.get(ch, ch) for ch in text)


SCRIPT_FONTS = (
    ("hebrew", r"[\u0590-\u05ff]+", "Noto Sans Hebrew", "Script=Hebrew", True),
    ("arabic", r"[\u0600-\u06ff]+", "Noto Sans Arabic", "Script=Arabic", True),
    ("cjk", r"[\u2e80-\u312f\u3130-\u318f\u3400-\u9fff]+", "Noto Sans CJK SC", "", False),
    ("emoji", r"[\U0001f300-\U0001faff\ufe0f]+", "Noto Emoji", "", False),
    ("coptic", r"[\u2c80-\u2cff]+", "Noto Sans Coptic", "", False),
    ("runic", r"[\u16a0-\u16ff]+", "Noto Sans Runic", "", False),
    ("italic", r"[\U00010300-\U0001032f]+", "Noto Sans Old Italic", "", False),
    ("aramaic", r"[\U00010840-\U0001085f]+", "Noto Sans Imperial Aramaic", "", True),
    ("phoenician", r"[\U00010900-\U0001091f]+", "Noto Sans Phoenician", "", True),
    ("egyptian", r"[\U00013000-\U0001345f]+", "Noto Sans Egyptian Hieroglyphs", "", False),
    ("rare", "[ϺꞀ]", "DejaVu Sans", "", False),
)


def unicode_tex(text, fonts):
    for name, pattern, _, _, _ in SCRIPT_FONTS:
        if re.search(pattern, text):
            fonts.add(name)
            text = re.sub(pattern, lambda match: f"\\ld{name}{{{match[0]}}}", text)
    return text


def font_declarations(active):
    out = []
    bookmark_macros = []
    for name, _, font, options, rtl in SCRIPT_FONTS:
        if name in active:
            features = "Renderer=HarfBuzz" + (f",{options}" if options else "")
            direction = r"\textdir TRT " if rtl else ""
            out += [
                f"\\newfontfamily\\ld{name}font{{{font}}}[{features}]",
                f"\\DeclareRobustCommand{{\\ld{name}}}[1]{{\\mbox{{{direction}\\ld{name}font #1}}}}",
            ]
            bookmark_macros.append(r"\def\ld" + name + "#1{#1}")
    out.append(r"\pdfstringdefDisableCommands{" + "".join(bookmark_macros) + "}")
    return "\n".join(out)


def copy_pdf_witnesses(notes, stage):
    """Attach the exact source archive and concordance to the digital PDF."""
    assets = (
        (notes.parent / "witnesses/big-ld-dict.json.gz", "big-ld-dict.json.gz"),
        (notes.parent / "concordance.tsv", "concordance.tsv"),
    ) if notes else ()
    attachments = []
    for src, name in assets:
        if src.is_file():
            copyfile(src, stage / name)
            attachments.append(r"\embedfile{" + name + "}")
    return attachments


def build_pdf(book, lexicon, output, *, logo=None, notes=None, witnesses=None):
    output = Path(output).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    fonts = set()

    def title(text):
        return unicode_tex(tex_escape(text), fonts)

    def link(word):
        return rf"\ldlink{{{term_anchor(word)}}}{{{title(lexicon.label(word))}}}"

    with TemporaryDirectory(prefix="ld-latex-") as tmp:
        stage = Path(tmp)
        parts = []
        if book.key == "alpha":
            parts += [r"\ldpart{Credits}", r"J / EP / R\par",
                      r"J · the letter J\par EP · Evolutionary Psychology\par R · Redactor\par"]
        if chapters := lexicon.chapters[book.key]:
            parts.extend([r"\ldpart{Readings}", r"\begingroup\setlength{\parskip}{.3em}"])
            for chapter in chapters:
                parts.append(r"\section{" + title(chapter["title"]) + "}")
                parts.extend(passage(line, link, prose=True) + r"\par" for line in chapter["lines"])
            parts.append(r"\endgroup")
        parts.append(r"\ldpart{Dictionary}")
        for layer, words in grouped_terms(book, lexicon):
            parts += [r"\section{" + title(layer) + "}", r"\begin{multicols}{2}\small\raggedright"]
            for word in words:
                senses = []
                for definition in lexicon.definitions(word, book.key):
                    body = passage(definition.body, link) or r"\textsc{Primitive}"
                    if definition.scope:
                        body += r" \textcolor{line}{" + title(f"@ [{definition.scope}]") + "}"
                    senses.append(body)
                body = r"\newline ".join(senses)
                label = title(lexicon.label(word))
                parts.append(rf"\ldentry{{{term_anchor(word)}}}{{{label}}}{{{body}}}")
            parts.append(r"\end{multicols}")
        if notes:
            rewrites = {"witnesses/asm": None, "witnesses/univ": None,
                        "witnesses/big-ld-dict.json.gz": None, "concordance.tsv": None}
            apparatus = notes_markup(notes, "latex", rewrites)
            parts.extend([r"\ldpart{Sources and editorial notes}", unicode_tex(apparatus, fonts)])
        if witnesses:
            parts.append(r"\ldpart{Source witnesses}")
            attachments = copy_pdf_witnesses(notes, stage)
            if attachments:
                parts.append("The digital edition attaches the full Big LD Dict source archive and concordance.")
                parts.extend(attachments)
            for path in ("boot/asm", "boot/univ"):
                content = witnesses.texts.get(path)
                if content is None:
                    continue
                name = path.rsplit("/", 1)[-1]
                (stage / name).write_text(content, encoding="utf-8")
                parts += [
                    r"\section{" + title(path) + "}",
                    r"\VerbatimInput[fontsize=\small,baselinestretch=.92,breaklines,tabsize=4]{" + name + "}",
                ]
        fields = {
            "TITLE": title(book.title),
            "METATITLE": tex_escape(book.title + (" · α Ω" if book.key == "alpha" else "")),
            "RING": title(ring(book)),
            "SHORT": title(book.short),
            "SUBTITLE": title(book_subtitle(book)),
            "MARK": r"\ldlogo" if book.key == "alpha" and logo else title(book.mark),
            "DEDICATION": r"\medskip\textit{" + title(book.dedication) + r"}\par" if book.dedication else "",
            "BODY": "\n".join(parts),
        }
        fields["FONTS"] = font_declarations(fonts)
        template = (ASSETS / "print.tex").read_text(encoding="utf-8")
        (stage / "edition.tex").write_text(re.sub(r"@@(\w+)@@", lambda match: fields[match[1]], template),
                                            encoding="utf-8")
        engine = os.environ.get("LUALATEX", "lualatex")
        command = [engine, "-interaction=nonstopmode", "-halt-on-error", "-file-line-error", "edition.tex"]
        run(command, cwd=stage)
        run(command, cwd=stage)
        log = (stage / "edition.log").read_text(errors="replace")
        missing = [row for row in log.splitlines() if row.startswith("Missing character:")]
        if missing:
            raise OSError("LuaLaTeX has no glyph for this edition\n" + "\n".join(dict.fromkeys(missing)))
        publish_file(stage / "edition.pdf", output)


def publish_file(staged, output):
    # Keep the previous complete edition available if compilation fails.
    with TemporaryDirectory(prefix=".edition-", dir=output.parent) as tmp:
        target = Path(tmp) / output.name
        copyfile(staged, target)
        target.replace(output)


def xhtml(title, body):
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="en" lang="en">
<head><title>{escape(title)}</title><link rel="stylesheet" type="text/css" href="style.css"/></head>
<body>{body}</body></html>
"""


def epub_cover(book, logo):
    # Vector cover scales to the available screen without embedding fonts.
    lines = {
        "alpha": ("Logos Demos",), "shn": ("Standard", "Human Nature"),
        "nhs": ("New Human", "School"), "hns": ("Human Nature", "Slang"),
        "nsh": ("NSHhнη",), "snh": ("Seneh · Nahas", "Hasen"),
        "hsn": ("Humans, Science,", "Nature"),
    }[book.key]
    title = "".join(f'<text x="82" y="{330 + 92 * i}" font-size="78">{escape(line)}</text>'
                    for i, line in enumerate(lines))
    if book.key == "alpha" and logo:
        from xml.etree import ElementTree
        root = ElementTree.parse(logo).getroot()
        mark = "".join(f'<path d="{escape(path.get("d", ""))}" transform="{escape(path.get("transform", ""))}"/>'
                       for path in root.findall("{http://www.w3.org/2000/svg}path"))
        art = f'<g transform="translate(85 595) scale(3.8)">{mark}</g>'
    else:
        art = f'<text x="82" y="900" font-size="230">{escape(book.mark)}</text>'
    subtitle = escape(book_subtitle(book))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 1440" width="960" height="1440">
<title>{escape(book.title)}</title><rect width="960" height="1440" fill="#fbf8ef"/>
<path d="M82 166H878" fill="none" stroke="#9b2925" stroke-width="3"/>
<g fill="#161819" font-family="serif">{title}{art}
<text x="82" y="1220" font-size="41">The Nameless</text></g>
<g fill="#9b2925" font-family="sans-serif">
<text x="82" y="132" font-size="27">{escape(ring(book))}</text>
<text x="875" y="132" text-anchor="end" font-size="27">{VERSION}</text>
<text x="82" y="500" font-size="38">{subtitle}</text></g></svg>
"""


def build_epub(book, lexicon, output, *, logo=None, notes=None, witnesses=None):
    output = Path(output).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    dictionary = []
    targets = {}
    for layer, words in grouped_terms(book, lexicon):
        pending = iter(words)
        part = 1
        while batch := list(islice(pending, 200)):
            name = f"dict-{len(dictionary) + 1}.xhtml"
            targets.update((word, name) for word in batch)
            dictionary.append((name, layer + (f" · {part}" if part > 1 else ""), batch))
            part += 1

    def link(word):
        href = targets[word] + "#" + term_anchor(word)
        return f'<a href="{href}">{escape(lexicon.label(word))}</a>'

    pages = []
    cover = f'<section epub:type="cover"><img src="cover.svg" alt="{escape(book.title)}" style="width:100%;height:auto"/></section>'
    pages.append(("cover.xhtml", "Cover", cover))
    dedication = f'<p class="dedication">{escape(book.dedication)}</p>' if book.dedication else ""
    titlepage = (f'<section epub:type="titlepage" class="titlepage"><p class="kicker">{escape(ring(book))} · {VERSION}</p>'
                 f'<h1>{escape(book.title)}</h1><p class="subtitle">{escape(book_subtitle(book))}</p>'
                 f'<p>The Nameless</p>{dedication}</section>')
    pages.append(("title.xhtml", "Title page", titlepage))
    if book.key == "alpha":
        pages.append(("credits.xhtml", "Credits", "<h1>Credits</h1><p>J / EP / R</p><dl>"
                      "<dt>J</dt><dd>J</dd><dt>EP</dt><dd>Evolutionary Psychology</dd>"
                      "<dt>R</dt><dd>Redactor</dd></dl>"))
    for i, chapter in enumerate(lexicon.chapters[book.key], 1):
        title = chapter["title"]
        body = "".join("<p>" + passage(line, link, prose=True) + "</p>" for line in chapter["lines"])
        pages.append((f"reading-{i}.xhtml", title, f"<h1>{escape(title)}</h1>{body}"))
    for name, title, words in dictionary:
        entries = []
        for word in words:
            senses = []
            for definition in lexicon.definitions(word, book.key):
                body = passage(definition.body, link) or '<span>Primitive</span>'
                if definition.scope:
                    body += f' <small>@ [{escape(definition.scope)}]</small>'
                senses.append(f"<dd>{body}</dd>")
            entries.append(f'<dt id="{term_anchor(word)}">{escape(lexicon.label(word))}</dt>{"".join(senses)}')
        pages.append((name, title, f"<h1>{escape(title)}</h1><dl>{''.join(entries)}</dl>"))
    if notes:
        links = {
            "witnesses/asm": "witnesses-0.xhtml#source-0",
            "witnesses/univ": "witnesses-0.xhtml#source-1",
            "witnesses/big-ld-dict.json.gz": "witnesses-0.xhtml#source-2",
            "concordance.tsv": "witnesses-0.xhtml",
        } if witnesses else {}
        apparatus = notes_markup(notes, "html", links)
        pages.append(("sources.xhtml", "Sources and editorial notes", apparatus))
    if witnesses:
        items = list(witnesses.texts.items())
        for index in range(0, len(items), 80):
            title = "Source witnesses" if index == 0 else f"Source witnesses · {index // 80 + 1}"
            body = [f"<h1>{title}</h1>"]
            for j, (path, content) in enumerate(items[index:index + 80], index):
                refs = getattr(witnesses, "terms", {}).get(path, ())
                links = " · ".join(link(word) + (f" ({number})" if number else "") for word, number in refs)
                body += [f'<h2 id="source-{j}">{escape(path)}</h2><p>{links}</p><pre>{escape(content)}</pre>']
            pages.append((f"witnesses-{index // 80}.xhtml", title, "".join(body)))
    write_epub(book, output, pages, epub_cover(book, logo))


def write_epub(book, output, pages, cover):
    """
    The first ZIP entry is an uncompressed mimetype. All publication files are
    declared in the manifest and each reading page is in the spine and navigation.
    """
    mimetype = "application/epub+zip"
    full_title = book.title + (" · α Ω" if book.key == "alpha" else "")
    nav = (
        '<nav epub:type="toc" id="toc"><h1>Contents</h1><ol>' +
        "".join(f'<li><a href="{name}">{escape(title)}</a></li>' for name, title, _ in pages) +
        "</ol></nav>"
    )
    manifest = "\n".join(f'<item id="p{i}" href="{name}" media-type="application/xhtml+xml"/>'
                         for i, (name, _, _) in enumerate(pages))
    spine = "".join(f'<itemref idref="p{i}"/>' for i in range(len(pages)))
    package = f"""<?xml version="1.0" encoding="UTF-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="pub-id" xml:lang="en">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
<dc:identifier id="pub-id">urn:logos-demos:{book.key}:0x0A</dc:identifier>
<dc:title>{escape(full_title)}</dc:title><dc:language>en</dc:language><dc:creator>The Nameless</dc:creator>
<meta property="dcterms:modified">2026-12-05T00:00:00Z</meta></metadata>
<manifest><item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>
<item id="css" href="style.css" media-type="text/css"/>
<item id="cover" href="cover.svg" media-type="image/svg+xml" properties="cover-image"/>
{manifest}</manifest><spine>{spine}</spine></package>
"""
    container = """<?xml version="1.0" encoding="UTF-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
<rootfiles><rootfile full-path="EPUB/book.opf" media-type="application/oebps-package+xml"/></rootfiles></container>
"""
    with TemporaryDirectory(prefix=".edition-", dir=output.parent) as tmp:
        stage = Path(tmp) / output.name
        with ZipFile(stage, "w") as archive:
            archive.writestr(ZipInfo("mimetype"), mimetype, compress_type=ZIP_STORED)
            for name, content in (
                ("META-INF/container.xml", container), ("EPUB/book.opf", package),
                ("EPUB/style.css", (ASSETS / "epub.css").read_text(encoding="utf-8")),
                ("EPUB/cover.svg", cover), ("EPUB/nav.xhtml", xhtml("Contents", nav)),
                *((f"EPUB/{name}", xhtml(title, body)) for name, title, body in pages),
            ):
                archive.writestr(ZipInfo(name), content, compress_type=ZIP_DEFLATED)
        stage.replace(output)
