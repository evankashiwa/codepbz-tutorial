"""Validate all HTML pages, anchors, local media references, and file size budgets."""

from html.parser import HTMLParser
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
MAX_MEDIA_MB = 12.0


class PageInspector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.refs = []  # (tag, attr, value)

    def handle_starttag(self, tag, attrs):
        attr_map = dict(attrs)
        if "id" in attr_map and attr_map["id"]:
            self.ids.add(attr_map["id"])
        for attr in ("href", "src", "poster"):
            val = attr_map.get(attr)
            if val:
                self.refs.append((tag, attr, val))


def validate_html(page: Path) -> list[str]:
    errors = []
    text = page.read_text(encoding="utf-8")
    for marker in ("PLACEHOLDER", "TODO_SCREENSHOT", "@@"):
        if marker in text:
            errors.append(f"{page}: leftover template marker {marker!r}")

    parser = PageInspector()
    parser.feed(text)

    for tag, attr, val in parser.refs:
        if val.startswith(("http://", "https://", "mailto:", "data:", "javascript:")):
            continue
        if val.startswith("#"):
            target_id = val[1:]
            if target_id and target_id not in parser.ids:
                errors.append(f"{page}: broken anchor #{target_id} in <{tag} {attr}>")
            continue

        target_path_str, _, anchor = val.partition("#")
        resolved = (page.parent / target_path_str).resolve()
        if not resolved.exists():
            errors.append(f"{page}: missing target {val!r} -> {resolved}")
            continue
        if resolved.is_dir():
            resolved = resolved / "index.html"
            if not resolved.exists():
                errors.append(f"{page}: directory target missing index.html -> {resolved}")
                continue
        if anchor and resolved.suffix.lower() in (".html", ".htm"):
            target_parser = PageInspector()
            target_parser.feed(resolved.read_text(encoding="utf-8"))
            if anchor not in target_parser.ids:
                errors.append(f"{page}: missing cross-page anchor {val!r}")
    return errors


def main() -> int:
    html_files = sorted(ROOT.rglob("*.html"))
    if not html_files:
        print("ERROR: No HTML files found.")
        return 1

    errors = []
    for html in html_files:
        errors.extend(validate_html(html))

    media_files = [
        p for p in ROOT.rglob("*")
        if p.is_file() and p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp", ".mp4", ".webm"}
    ]
    for mf in media_files:
        size_mb = mf.stat().st_size / (1024 * 1024)
        if size_mb > MAX_MEDIA_MB:
            errors.append(f"{mf}: size {size_mb:.2f} MB exceeds {MAX_MEDIA_MB:.1f} MB limit")

    if errors:
        print("Validation FAILED:")
        for e in errors:
            print(" -", e)
        return 1

    print(f"Validation PASSED: {len(html_files)} HTML pages, {len(media_files)} media files, 0 errors.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
