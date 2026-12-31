"""Validate all HTML pages (ZH + EN), anchors, local media references, file size budgets, and EN localization hygiene."""

from html.parser import HTMLParser
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
MAX_MEDIA_MB = 12.0
MEDIA_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".mp4", ".webm"}
PLACEHOLDER_MARKERS = ("PLACEHOLDER", "TODO_SCREENSHOT", "@@", "TODO_TRANSLATE")
EXTERNAL_PREFIXES = ("http://", "https://", "mailto:", "data:", "javascript:", "tel:")
VOID_TAGS = {
    "area", "base", "br", "col", "embed", "hr", "img",
    "input", "link", "meta", "param", "source", "track", "wbr",
}
USER_TEXT_ATTRS = ("alt", "title", "placeholder", "aria-label", "data-phase", "data-frame")

# CJK ideographs + Chinese-specific full-width punctuation (excludes English Unicode dashes/quotes/dots/symbols)
ZH_CHAR_RE = re.compile(
    r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff"
    r"\u3001\u3002\u3008-\u3011\u3014-\u3017"
    r"\uff01\uff08\uff09\uff0c\uff1a\uff1b\uff1f]"
)
EN_LANG_RE = re.compile(r"^en(?:$|[-_])", re.IGNORECASE)
ZH_LANG_RE = re.compile(r"^zh(?:$|[-_])", re.IGNORECASE)

# Strip C++/JS comments while preserving string literals intact so simulator strings are still checked.
CODE_COMMENT_RE = re.compile(
    r'"(?:\\.|[^"\\\n])*"'
    r"|(?<!\d)'(?:\\.|[^'\\\n])*'"
    r"|`(?:\\.|[^`\\])*`"
    r"|(/\*[\s\S]*?\*/|//[^\n]*)"
)
SHELL_COMMENT_RE = re.compile(
    r'"(?:\\.|`"|[^"\\\n])*"'
    r"|'[^'\n]*'"
    r"|((?:^|[ \t])#[^\n]*)",
    re.MULTILINE,
)
CSS_COMMENT_RE = re.compile(r"/\*[\s\S]*?\*/")
MAX_ZH_LEAKS_PER_PAGE = 25


def is_hidden(path: Path) -> bool:
    rel = path.relative_to(ROOT)
    return any(part.startswith(".") for part in rel.parts)


def is_en_page(page: Path) -> bool:
    rel = page.relative_to(ROOT)
    return bool(rel.parts) and rel.parts[0].lower() == "en"


def strip_comments(text: str, mode: str) -> str:
    if mode == "css":
        return CSS_COMMENT_RE.sub("", text)
    if mode == "shell":
        return SHELL_COMMENT_RE.sub(lambda m: "" if m.group(1) else m.group(0), text)
    return CODE_COMMENT_RE.sub(lambda m: "" if m.group(1) else m.group(0), text)


def snippet(text: str, max_len: int = 72) -> str:
    compact = re.sub(r"\s+", " ", text).strip()
    return compact if len(compact) <= max_len else compact[: max_len - 1] + "…"


class PageInspector(HTMLParser):
    def __init__(self, check_en_leaks: bool = False):
        super().__init__(convert_charrefs=True)
        self.check_en_leaks = check_en_leaks
        self.html_lang: str | None = None
        self.ids: set[str] = set()
        self.refs: list[tuple[str, str, str, int]] = []  # (tag, attr, value, line)
        self.stylesheets: list[str] = []
        self.scripts: list[str] = []
        self.lang_switches: list[str] = []
        self.zh_leaks: list[tuple[int, str]] = []
        # Stack frames: (tag, zh_ok, in_pre, in_script, in_style, in_shell)
        self._stack: list[tuple[str, bool, bool, bool, bool, bool]] = []
        self._code_buf: list[str] = []
        self._code_start_line: int = 1

    def _current_ctx(self) -> tuple[bool, bool, bool, bool, bool]:
        if not self._stack:
            return (False, False, False, False, False)
        _, zh_ok, in_pre, in_script, in_style, in_shell = self._stack[-1]
        return (zh_ok, in_pre, in_script, in_style, in_shell)

    def _flush_code_buf(self, mode: str) -> None:
        if not self._code_buf:
            return
        raw = "".join(self._code_buf)
        start_line = self._code_start_line
        self._code_buf.clear()
        if not self.check_en_leaks:
            return
        cleaned = strip_comments(raw, mode)
        for offset, line_text in enumerate(cleaned.splitlines()):
            if ZH_CHAR_RE.search(line_text):
                self.zh_leaks.append(
                    (start_line + offset, f"untranslated Chinese in <{mode}>: {snippet(line_text)!r}")
                )

    def _inspect_tag(self, tag: str, attrs: list[tuple[str, str | None]], self_closing: bool) -> None:
        tag_l = tag.lower()
        line, _ = self.getpos()
        attr_map = {k.lower(): (v if v is not None else "") for k, v in attrs}
        attr_names = {k.lower() for k, _ in attrs}

        if tag_l == "html" and self.html_lang is None:
            self.html_lang = attr_map.get("lang", "").strip()

        elem_id = attr_map.get("id", "").strip()
        if elem_id:
            self.ids.add(elem_id)

        classes = set(attr_map.get("class", "").split())
        if tag_l == "link" and "stylesheet" in attr_map.get("rel", "").lower().split():
            href = attr_map.get("href", "").strip()
            if href:
                self.stylesheets.append(href)
        if tag_l == "script":
            src = attr_map.get("src", "").strip()
            if src:
                self.scripts.append(src)
        if tag_l == "a" and "lang-switch" in classes:
            href = attr_map.get("href", "").strip()
            if href:
                self.lang_switches.append(href)

        for attr in ("href", "src", "poster"):
            val = attr_map.get(attr, "").strip()
            if val:
                self.refs.append((tag_l, attr, val, line))

        parent_zh_ok, parent_pre, parent_script, parent_style, parent_shell = self._current_ctx()
        # Allowlist: data-zh-ok anywhere, or lang="zh..." on any non-<html> element.
        self_zh_ok = (
            parent_zh_ok
            or ("data-zh-ok" in attr_names)
            or (tag_l != "html" and bool(ZH_LANG_RE.match(attr_map.get("lang", "").strip())))
        )
        is_shell_code = any(
            c in classes for c in ("shell", "language-ps1", "language-powershell", "language-bash", "language-sh", "language-shell")
        )
        in_pre = parent_pre or (tag_l == "pre")
        in_script = parent_script or (tag_l == "script")
        in_style = parent_style or (tag_l == "style")
        in_shell = parent_shell or is_shell_code

        if self.check_en_leaks and not self_zh_ok:
            for attr in USER_TEXT_ATTRS:
                val = attr_map.get(attr, "")
                if val and ZH_CHAR_RE.search(val):
                    self.zh_leaks.append(
                        (line, f"untranslated Chinese in <{tag_l} {attr}>: {snippet(val)!r}")
                    )

        if not self_closing and tag_l not in VOID_TAGS:
            # Flush parent code buffer if entering a child tag with different zh_ok (rare, e.g. <pre><code data-zh-ok>)
            if (in_pre or in_script or in_style) and self._code_buf and (self_zh_ok != parent_zh_ok):
                mode = "css" if parent_style else ("shell" if parent_shell else ("script" if parent_script else "pre"))
                self._flush_code_buf(mode)
            if tag_l in ("pre", "script", "style") and not (parent_pre or parent_script or parent_style):
                self._code_buf.clear()
                self._code_start_line = line
            self._stack.append((tag_l, self_zh_ok, in_pre, in_script, in_style, in_shell))

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._inspect_tag(tag, attrs, self_closing=False)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._inspect_tag(tag, attrs, self_closing=True)

    def handle_endtag(self, tag: str) -> None:
        tag_l = tag.lower()
        for idx in range(len(self._stack) - 1, -1, -1):
            if self._stack[idx][0] == tag_l:
                _, zh_ok, in_pre, in_script, in_style, in_shell = self._stack[idx]
                if not zh_ok and self._code_buf and tag_l in ("pre", "script", "style", "code"):
                    if tag_l in ("pre", "script", "style") or (tag_l == "code" and in_pre):
                        mode = "css" if in_style else ("shell" if in_shell else ("script" if in_script else "pre"))
                        self._flush_code_buf(mode)
                del self._stack[idx:]
                break

    def handle_data(self, data: str) -> None:
        if not self.check_en_leaks or not data:
            return
        zh_ok, in_pre, in_script, in_style, _ = self._current_ctx()
        if zh_ok:
            return
        if in_pre or in_script or in_style:
            if not self._code_buf:
                self._code_start_line = self.getpos()[0]
            self._code_buf.append(data)
            return
        if ZH_CHAR_RE.search(data):
            line, _ = self.getpos()
            tag = self._stack[-1][0] if self._stack else "document"
            self.zh_leaks.append((line, f"untranslated Chinese in <{tag}>: {snippet(data)!r}"))


def resolve_local_target(page: Path, val: str) -> Path:
    return (page.parent / val).resolve()


def validate_html(page: Path, id_cache: dict[Path, set[str]]) -> list[str]:
    errors: list[str] = []
    en_mode = is_en_page(page)
    rel_page = page.relative_to(ROOT).as_posix()
    text = page.read_text(encoding="utf-8")

    for marker in PLACEHOLDER_MARKERS:
        if marker in text:
            errors.append(f"{rel_page}: leftover template marker {marker!r}")

    parser = PageInspector(check_en_leaks=en_mode)
    parser.feed(text)
    parser.close()
    id_cache[page.resolve()] = parser.ids

    if en_mode:
        if not parser.html_lang or not EN_LANG_RE.match(parser.html_lang):
            errors.append(f"{rel_page}: English page must declare <html lang=\"en\"> (found {parser.html_lang!r})")

        expected_css = (ROOT / "shared" / "tutorial.css").resolve()
        expected_js = (ROOT / "shared" / "tutorial.js").resolve()
        if not any(
            not s.startswith(EXTERNAL_PREFIXES) and not s.startswith("/") and resolve_local_target(page, s) == expected_css
            for s in parser.stylesheets
        ):
            errors.append(f"{rel_page}: missing relative stylesheet link to shared/tutorial.css")
        if not any(
            not s.startswith(EXTERNAL_PREFIXES) and not s.startswith("/") and resolve_local_target(page, s) == expected_js
            for s in parser.scripts
        ):
            errors.append(f"{rel_page}: missing relative script tag to shared/tutorial.js")

        if not parser.lang_switches:
            errors.append(f"{rel_page}: missing .lang-switch link back to Chinese counterpart")
        else:
            has_zh_counterpart = False
            for href in parser.lang_switches:
                if href.startswith(EXTERNAL_PREFIXES) or href.startswith("/"):
                    continue
                target_path_str, _, _ = href.partition("#")
                resolved = resolve_local_target(page, target_path_str)
                if resolved.is_dir():
                    resolved = resolved / "index.html"
                if resolved.exists() and (resolved == ROOT or ROOT in resolved.parents) and not is_en_page(resolved):
                    has_zh_counterpart = True
                    break
            if not has_zh_counterpart:
                errors.append(f"{rel_page}: .lang-switch must resolve to an existing Chinese page outside en/")

        for line, msg in parser.zh_leaks[:MAX_ZH_LEAKS_PER_PAGE]:
            errors.append(f"{rel_page}:{line}: {msg} (translate or mark with data-zh-ok)")
        if len(parser.zh_leaks) > MAX_ZH_LEAKS_PER_PAGE:
            extra = len(parser.zh_leaks) - MAX_ZH_LEAKS_PER_PAGE
            errors.append(f"{rel_page}: ... and {extra} more untranslated Chinese occurrence(s)")

    for tag, attr, val, line in parser.refs:
        if val.startswith(EXTERNAL_PREFIXES):
            continue
        if val.startswith("/"):
            errors.append(
                f"{rel_page}:{line}: root-relative {attr}={val!r} in <{tag}> breaks GitHub Pages subpath; use a relative path"
            )
            continue
        if val.startswith("#"):
            target_id = val[1:]
            if target_id and target_id not in parser.ids:
                errors.append(f"{rel_page}:{line}: broken anchor #{target_id} in <{tag} {attr}>")
            continue

        target_path_str, _, anchor = val.partition("#")
        resolved = resolve_local_target(page, target_path_str)
        if resolved != ROOT and ROOT not in resolved.parents:
            errors.append(f"{rel_page}:{line}: target escapes repository root {val!r} -> {resolved}")
            continue
        if not resolved.exists():
            errors.append(f"{rel_page}:{line}: missing target {val!r} -> {resolved}")
            continue
        if resolved.is_dir():
            resolved = resolved / "index.html"
            if not resolved.exists():
                errors.append(f"{rel_page}:{line}: directory target missing index.html -> {resolved}")
                continue
        if anchor and resolved.suffix.lower() in (".html", ".htm"):
            target_ids = id_cache.get(resolved)
            if target_ids is None:
                target_parser = PageInspector(check_en_leaks=False)
                target_parser.feed(resolved.read_text(encoding="utf-8"))
                target_parser.close()
                target_ids = target_parser.ids
                id_cache[resolved] = target_ids
            if anchor not in target_ids:
                errors.append(f"{rel_page}:{line}: missing cross-page anchor {val!r}")

    return errors


def main() -> int:
    html_files = sorted(p for p in ROOT.rglob("*.html") if p.is_file() and not is_hidden(p))
    if not html_files:
        print("ERROR: No HTML files found.")
        return 1

    id_cache: dict[Path, set[str]] = {}
    errors: list[str] = []
    zh_count = 0
    en_count = 0
    for html in html_files:
        if is_en_page(html):
            en_count += 1
        else:
            zh_count += 1
        errors.extend(validate_html(html, id_cache))

    media_files = sorted(
        p
        for p in ROOT.rglob("*")
        if p.is_file() and not is_hidden(p) and p.suffix.lower() in MEDIA_EXTS
    )
    for mf in media_files:
        rel_mf = mf.relative_to(ROOT)
        if rel_mf.parts and rel_mf.parts[0].lower() == "en":
            errors.append(
                f"{rel_mf.as_posix()}: media files must not be duplicated under en/; reuse ../../mN/media/ instead"
            )
        size_mb = mf.stat().st_size / (1024 * 1024)
        if size_mb > MAX_MEDIA_MB:
            errors.append(f"{rel_mf.as_posix()}: size {size_mb:.2f} MB exceeds {MAX_MEDIA_MB:.1f} MB limit")

    if errors:
        print("Validation FAILED:")
        for e in errors:
            print(" -", e)
        return 1

    print(
        f"Validation PASSED: {zh_count} ZH + {en_count} EN HTML pages ({len(html_files)} total), "
        f"{len(media_files)} media files, 0 errors."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
