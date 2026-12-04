from collections import defaultdict
from pathlib import Path, PurePosixPath
import posixpath
import re
import sys
import unicodedata
from urllib.parse import unquote


WIKILINK = re.compile(r"(?<!\\)\[\[([^\[\]\n]+)\]\]")
DEFINITION_SEPARATOR = re.compile(r"(?<=\]\])[ \t]*(?:\n[ \t]*)?,[ \t]*(?:\n[ \t]*)?(?=\[\[)")
MARKDOWN_SPECIAL = re.compile(r"([\\`*_{}\[\]<>])")
TYPE_FIELD = re.compile(r"^(?:Type|buType):[ \t]*", re.MULTILINE)


def markdown_text(text):
    return MARKDOWN_SPECIAL.sub(r"\\\1", text)


def atomic_text(text):
    return f"[{text}]{{.atomic}}"


def lookup_key(text):
    return unicodedata.normalize("NFC", text).casefold()


def resolve(reference, article, entries, filenames):
    reference = unquote(reference).strip().replace("\\", "/")
    reference = reference.removesuffix(".md")
    direct = reference.lstrip("/")
    _, prefix, suffix = direct.rpartition("usr/share/dict/")
    if prefix:
        direct = suffix
    choices = [direct] if "/" in reference else []
    choices.append(posixpath.normpath(str(article.parent / reference)))
    for choice in choices:
        if choice in entries:
            return [choice]

    basename = PurePosixPath(reference).name
    matches = filenames.get(lookup_key(basename), [])
    exact = [match for match in matches if PurePosixPath(match).name == basename]
    return exact or matches


def assemble(root, output, report):
    def reading_order(note):
        article = note.relative_to(root)
        return article != Path("README.md"), lookup_key(article.parent.as_posix()), lookup_key(note.stem), article

    notes = sorted(root.rglob("*.md"), key=reading_order)
    if not notes:
        raise SystemExit(f"No dictionary notes found in {root}")
    entries = {}
    filenames = defaultdict(list)
    for index, note in enumerate(notes, 1):
        key = note.relative_to(root).with_suffix("").as_posix()
        entries[key] = f"dict-{index}"
        filenames[lookup_key(note.stem)].append(key)

    unresolved = defaultdict(set)
    category = None
    with output.open("w", encoding="utf-8") as out:
        for note in notes:
            article = note.relative_to(root)
            key = article.with_suffix("").as_posix()

            def link(match):
                reference, separator, title = match.group(1).partition("|")
                label = markdown_text(title if separator else PurePosixPath(reference).name)
                candidates = resolve(reference, article, entries, filenames)
                if len(candidates) == 1:
                    target = candidates[0]
                    if target.startswith("atomic/"):
                        return f"[{label}]{{.atomic-reference}}"
                    return f"[{label}](#{entries[target]})"
                unresolved[(reference, tuple(candidates))].add(article.as_posix())
                return label

            source = note.read_text(encoding="utf-8-sig")
            source = DEFINITION_SEPARATOR.sub(" ", source)
            # Start each labeled definition on its own paragraph.
            prose = WIKILINK.sub(link, TYPE_FIELD.sub("\n", source)).strip()
            if article == Path("README.md"):
                out.write(f"[]{{#{entries[key]}}}\n\n{prose}\n\n")
                continue
            if article.parent != category:
                category = article.parent
                out.write(f"# {markdown_text(category.as_posix())}\n\n")
            title = markdown_text(article.stem)
            if key.startswith("atomic/"):
                title = atomic_text(title)
            if prose:
                out.write(f"## {title} {{#{entries[key]}}}\n\n{prose}\n\n")
            else:
                out.write(f"[**{title}**]{{#{entries[key]}}}\n\n")

    with report.open("w", encoding="utf-8") as out:
        out.write("# Dictionary link questions\n\n")
        for (reference, candidates), sources in sorted(unresolved.items(), key=lambda pair: lookup_key(pair[0][0])):
            references = ", ".join(f"`{source}`" for source in sorted(sources))
            out.write(f"- [ ] Which dictionary entry should `{reference}` point to? Used in {references}.")
            if candidates:
                out.write(" Matches " + ", ".join(f"`{candidate}.md`" for candidate in candidates) + ".")
            out.write("\n")
    print(f"{len(notes)} notes, {len(unresolved)} unresolved link questions")


if __name__ == "__main__":
    assemble(*map(Path, sys.argv[1:]))
