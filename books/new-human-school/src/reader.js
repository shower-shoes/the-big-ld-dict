"use strict";

const data = JSON.parse(document.getElementById("lexicon").textContent);
const dialog = document.getElementById("definition");
const title = document.getElementById("definition-title");
const body = document.getElementById("definition-body");
const entryLink = document.getElementById("entry-link");
const back = document.getElementById("definition-back");
const historyOfTerms = [];
const anchor = (id) => "#term-" + encodeURIComponent(id);

function showTerm(id) {
  const word = data[id];
  title.textContent = word.label;
  entryLink.href = anchor(id);
  back.disabled = historyOfTerms.length < 2;
  body.replaceChildren();
  for (const definition of word.definitions) {
    const line = document.createElement("p");
    for (const token of definition.body) {
      if (line.childNodes.length) line.append(" ");
      const link = document.createElement("a");
      link.href = anchor(token);
      link.dataset.term = token;
      link.textContent = data[token].label;
      line.append(link);
    }
    if (!definition.body.length) line.textContent = "∎";
    if (definition.scope) {
      const tag = document.createElement("small");
      tag.className = "scope";
      tag.textContent = `@ [${definition.scope}]`;
      line.append(" ", tag);
    }
    body.append(line);
  }
}

if (typeof dialog.showModal === "function") {
  document.addEventListener("click", (event) => {
    const link = event.target.closest("a[data-term]");
    const id = link?.dataset.term;
    if (!id || !Object.hasOwn(data, id) || event.defaultPrevented ||
        event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    historyOfTerms.push(id);
    showTerm(id);
    if (!dialog.open) dialog.showModal();
  });
  back.addEventListener("click", () => {
    historyOfTerms.pop();
    showTerm(historyOfTerms.at(-1));
  });
  entryLink.addEventListener("click", () => {
    if (search.value) {
      search.value = "";
      filterEntries();
    }
    dialog.close();
  });
  dialog.addEventListener("close", () => { historyOfTerms.length = 0; });
}

const search = document.getElementById("word-search");
const status = document.getElementById("word-count");
const layers = [...document.querySelectorAll(".layer")].map((section) => ({
  section,
  entries: [...section.querySelectorAll("[data-entry]")],
}));

function filterEntries() {
  const query = search.value.trim().toLocaleLowerCase();
  let matches = 0;
  for (const {section, entries} of layers) {
    let found = 0;
    for (const entry of entries) {
      const id = entry.dataset.entry;
      entry.hidden = !id.toLocaleLowerCase().includes(query) &&
        !data[id].label.toLocaleLowerCase().includes(query);
      if (!entry.hidden) found++;
    }
    section.hidden = found === 0;
    matches += found;
  }
  status.textContent = query ? `${matches} ${matches === 1 ? "word" : "words"}` : "";
}

search.parentElement.hidden = false;
search.addEventListener("input", filterEntries);
