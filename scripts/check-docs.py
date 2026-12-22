"""Check local inline links in README and docs, including simple Markdown anchors."""

import re
from functools import cache
from pathlib import Path
from urllib.parse import unquote, urlsplit


@cache
def anchors(path: Path) -> set[str]:
    text = path.read_text(encoding="utf-8")
    names = set(re.findall(r'<a id="([^"]+)"', text))
    for title in re.findall(r"^#{1,6} +(.+)$", text, re.MULTILINE):
        names.add(re.sub(r"[^\w -]", "", title.lower()).replace(" ", "-"))
    return names


def main() -> int:
    pages = [Path("README.md"), *sorted(Path("docs").rglob("*.md"))]
    checked = errors = 0
    for page in pages:
        fenced = False
        for number, line in enumerate(page.read_text(encoding="utf-8").splitlines(), 1):
            if line.startswith("```"):
                fenced = not fenced
            if fenced:
                continue
            for link in re.findall(r"\]\(([^)\s]+)\)", line):
                url = urlsplit(link)
                if url.scheme or url.netloc:
                    continue
                checked += 1
                target = page.parent / unquote(url.path) if url.path else page
                if not target.exists() or (
                    url.fragment and target.suffix == ".md"
                    and unquote(url.fragment) not in anchors(target)
                ):
                    print(f"{page}:{number} unresolved local link {link}")
                    errors += 1
        if fenced:
            print(f"{page} unclosed code fence")
            errors += 1
    print(f"{len(pages)} documents, {checked} local links, {errors} problems")
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
