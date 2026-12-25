"""Turn the Nextcloud user manual into data/corpus.jsonl, one line per passage.

The manual is written in English and translated to German. Both versions share
page names and section anchors. A few new sections have no translation yet and
stay English in the German version.

Usage: python tools/build_corpus.py <checkout of nextcloud/documentation>
Needs: pip install -r tools/requirements.txt
"""

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from bs4 import BeautifulSoup, Tag

BASE = "https://docs.nextcloud.com/server/latest/user_manual"
LANGUAGES = {"en": "en", "de": "de_DE"}
MAX_CHARS = 1200
SKIP = {"404", "contents", "genindex", "search", "index"}
OUT = Path(__file__).parent.parent / "data" / "corpus.jsonl"


def build_html(manual: Path, sphinx_language: str, out: Path) -> None:
    # The translations ship as .pot files that already hold German text.
    # Sphinx only reads .po files, so without the copy it silently stays English.
    messages = manual / "locale" / sphinx_language / "LC_MESSAGES"
    for pot in messages.rglob("*.pot"):
        shutil.copy(pot, pot.with_suffix(".po"))
    command = ["sphinx-build", "-E", "-q", "-b", "html", "-D", f"language={sphinx_language}"]
    subprocess.run([*command, ".", str(out)], cwd=manual, check=True)


def clean(text: str) -> str:
    return " ".join(text.replace("\uf0c1", "").split())


def block_text(node: Tag) -> str:
    """Text of one block. List items and table rows keep their own line."""
    if node.name in ("ul", "ol"):
        items = node.find_all("li", recursive=False)
        marks = [f"{i}." if node.name == "ol" else "-" for i in range(1, len(items) + 1)]
        return "\n".join(f"{m} {clean(i.get_text(' '))}" for m, i in zip(marks, items, strict=True))
    if node.name == "table" or node.find("table"):
        rows = [[clean(c.get_text(" ")) for c in r.find_all(["td", "th"])] for r in node.find_all("tr")]
        return "\n".join(" | ".join(r) for r in rows)
    if node.name == "figure":
        caption = node.find("figcaption")
        return clean(caption.get_text(" ")) if caption else ""
    return clean(node.get_text(" "))


def split(blocks: list[str]) -> list[str]:
    parts, current = [], ""
    for block in blocks:
        # A single long list is cut between its lines, never inside one.
        lines = block.split("\n") if len(block) > MAX_CHARS else [block]
        for line in lines:
            if current and len(current) + len(line) > MAX_CHARS:
                parts.append(current)
                current = ""
            current = f"{current}\n{line}" if current else line
    return [*parts, current] if current else parts


def passages(html: str, page: str, lang: str):
    main = BeautifulSoup(html, "html.parser").find("div", role="main")
    if main is None or main.find("h1") is None:
        return
    for link in main.select("a.headerlink"):
        link.decompose()
    title = clean(main.find("h1").get_text(" "))
    path = f"de/{page}" if lang == "de" else page
    for section in main.find_all("section"):
        heading = section.find(["h1", "h2", "h3", "h4", "h5"], recursive=False)
        if heading is None:
            continue
        children = [c for c in section.children if isinstance(c, Tag)]
        blocks = [block_text(c) for c in children if c is not heading and c.name not in ("section", "span")]
        for number, text in enumerate(split([b for b in blocks if b])):
            if len(text) < 40:
                continue
            anchor = section["id"]
            yield {
                "id": f"{lang}:{page}#{anchor}:{number}",
                "lang": lang,
                "page": page,
                "anchor": anchor,
                "title": title,
                "heading": clean(heading.get_text(" ")),
                "text": text,
                "url": f"{BASE}/{path}.html#{anchor}",
            }


def main() -> None:
    manual = Path(sys.argv[1]).resolve() / "user_manual"
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for lang, sphinx_language in LANGUAGES.items():
            out = Path(tmp) / lang
            build_html(manual, sphinx_language, out)
            for file in sorted(out.rglob("*.html")):
                page = file.relative_to(out).with_suffix("").as_posix()
                if page.split("/")[-1] not in SKIP and not page.startswith("_"):
                    rows += passages(file.read_text(), page, lang)
    OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    print({lang: sum(r["lang"] == lang for r in rows) for lang in LANGUAGES}, "->", OUT)


if __name__ == "__main__":
    main()
