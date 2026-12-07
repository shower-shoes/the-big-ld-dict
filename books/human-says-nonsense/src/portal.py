"""A reading front door for the six Ring 3 books."""

from html import escape


DOORS = {
    "SHN": ("shn", "Standard Human Nature"),
    "NHS": ("nhs", "New Human School"),
    "HNS": ("hns", "Human Nature Slang"),
    "NSH": ("nsh", "NSHhнη"),
    "SNH": ("snh", "Seneh · Nahas · Hasen"),
    "HSN": ("hsn", "Try the dictionary"),
}


def render_portal(chapters, passage, page_link):
    def paragraphs(chapter):
        return "".join(f"<p>{passage(line, prose=True)}</p>" for line in chapter["lines"])

    opening, *readings, closing = chapters
    paths = []
    for chapter in readings:
        acronym, _, title = chapter["title"].partition(" · ")
        if acronym not in DOORS:
            raise ValueError(f"Unknown HSN audience: {acronym}")
        key, book = DOORS[acronym]
        target = "#dictionary" if key == "hsn" else page_link(key)
        paths.append(f"""
<article class="portal-door" id="door-{key}">
  <h3><span>{acronym}</span>{escape(title)}</h3>
  <div class="portal-text">{paragraphs(chapter)}</div>
  <a class="portal-route" href="{escape(target)}">{escape(book)}</a>
</article>""")
    if len(paths) != len(DOORS) or set(DOORS) != {chapter["title"].partition(" · ")[0] for chapter in readings}:
        raise ValueError("HSN needs one reading for each of its six audiences")

    trace = "".join(f'<li>{passage([term])}</li>' for term in ("before", "less", "<"))
    return f"""
<header class="portal-hero">
  <div>
    <p class="portal-edition">The Dynamic Linker <span>0x0A P.A.</span></p>
    <h1>Humans, Science, Nature</h1>
    <div class="portal-text">{paragraphs(opening)}</div>
    <nav class="portal-actions" aria-label="Start reading">
      <a class="portal-action" href="#doors">Find your door</a>
      <a href="#dictionary">Find a word</a>
      <a href="{escape(page_link("alpha"))}">Logos Demos · α Ω</a>
    </nav>
  </div>
  <aside class="portal-trace" aria-label="Follow a word">
    <ol>{trace}</ol>
  </aside>
</header>
<section id="doors" class="portal-doors">
  <h2>Six ways in</h2>
  <div class="portal-cards">{"".join(paths)}</div>
</section>
<section class="portal-closing">
  <h2>{escape(closing["title"])}</h2>
  <div class="portal-text">{paragraphs(closing)}</div>
</section>
"""
