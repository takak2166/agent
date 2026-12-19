#!/usr/bin/env python3
"""Lint skills/*/SKILL.md for basic structure (stdlib only).

Checks:
  1. Frontmatter: line 1 is '---', a closing '---' exists, the block is a flat
     YAML mapping of 'key: value' entries (scalars only), and no top-level key
     repeats.
  2. Required fields: 'name' is a non-empty string equal to the skill directory
     name; 'description' is a non-empty string (plain, quoted, or block scalar).
     Unquoted null, booleans, and numbers are not strings.
  3. Local links: Markdown links in skills/**/*.md (inline, multi-line, images,
     and reference-style) outside fenced code blocks and inline code spans
     resolve to an existing file or directory inside the repository.
  4. Line count: SKILL.md has at most MAX_SKILL_LINES lines.

Usage: python3 .github/scripts/lint-skills.py [REPO_ROOT]
Exit status: 0 when clean, 1 when any error is found.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from urllib.parse import unquote

MAX_SKILL_LINES = 500

BT = chr(96)
KEY_RE = re.compile(r"^([A-Za-z0-9_.-]+):(?:[ \t]+(.*))?$")
# Block scalar header: style, then at most one chomping and one indent indicator.
BLOCK_SCALAR_RE = re.compile(r"^[|>](?:[+-][1-9]?|[1-9][+-]?)?$")
NULL_RE = re.compile(r"^(?:~|null|Null|NULL)$")
BOOL_RE = re.compile(r"^(?:true|True|TRUE|false|False|FALSE)$")
NUMBER_RE = re.compile(
    r"^[-+]?(?:[0-9][0-9_]*(?:\.[0-9_]*)?(?:[eE][-+]?[0-9]+)?|\.[0-9_]+(?:[eE][-+]?[0-9]+)?"
    r"|0x[0-9a-fA-F_]+|0o[0-7_]+|\.(?:inf|Inf|INF)|\.(?:nan|NaN|NAN))$"
)
SCHEME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
REF_DEF_RE = re.compile(r"^ {0,3}\[([^\]\n]+)\]:(?:[ \t]*(<[^<>\n]*>|\S+)|[ \t]*\n[ \t]*(<[^<>\n]*>|\S+))", re.M)


class Finding:
    def __init__(self, path: str, line: int, message: str) -> None:
        self.path = path
        self.line = line
        self.message = message

    def __str__(self) -> str:
        return f"{self.path}:{self.line}: {self.message}"


# --- frontmatter -----------------------------------------------------------


def _plain_value(value: str) -> str:
    """Plain scalar without a trailing ' # comment'."""
    if value.startswith("#"):
        return ""
    m = re.search(r"\s#", value)
    return (value[: m.start()] if m else value).strip()


def _is_non_string_plain(value: str) -> bool:
    return bool(NULL_RE.match(value) or BOOL_RE.match(value) or NUMBER_RE.match(value))


def _scan_quoted(text: str) -> tuple[str | None, int | None, str | None]:
    """Scan a quoted scalar starting at text[0]. Return (value, end index, error)."""
    quote = text[0]
    out: list[str] = []
    i = 1
    while i < len(text):
        ch = text[i]
        if quote == "'" and text.startswith("''", i):
            out.append("'")
            i += 2
            continue
        if quote == '"' and ch == "\\":
            if i + 1 >= len(text):
                break
            nxt = text[i + 1]
            simple = {"0": "\0", "a": "\a", "b": "\b", "t": "\t", "n": "\n", "v": "\v",
                      "f": "\f", "r": "\r", "e": "\x1b", " ": " ", '"': '"', "/": "/",
                      "\\": "\\", "N": "\x85", "_": "\xa0"}
            if nxt in simple:
                out.append(simple[nxt])
                i += 2
                continue
            widths = {"x": 2, "u": 4, "U": 8}
            if nxt in widths:
                digits = text[i + 2 : i + 2 + widths[nxt]]
                if len(digits) != widths[nxt] or not re.fullmatch(r"[0-9a-fA-F]+", digits):
                    return None, None, f"invalid escape '\\{nxt}{digits}'"
                code = int(digits, 16)
                if code > 0x10FFFF or 0xD800 <= code <= 0xDFFF:
                    return None, None, f"invalid escape '\\{nxt}{digits}'"
                out.append(chr(code))
                i += 2 + widths[nxt]
                continue
            if nxt == "\n":  # escaped line break
                i += 2
                continue
            return None, None, f"invalid escape '\\{nxt}'"
        if ch == quote:
            return "".join(out), i + 1, None
        if ch == "\n":
            # Line folding inside a quoted scalar: newline becomes a space.
            out.append(" ")
            i += 1
            while i < len(text) and text[i] in " \t\n":
                if text[i] == "\n" and out[-1:] != ["\n"]:
                    out[-1] = "\n"
                i += 1
            continue
        out.append(ch)
        i += 1
    return None, None, "unterminated quoted string"


def _block_scalar_value(style: str, header: str, block: list[str]) -> str:
    """Decode a block scalar body well enough to compare and test emptiness."""
    body = list(block)
    while body and not body[-1].strip():
        body.pop()
    trailing_blanks = len(block) - len(body)
    indents = [len(l) - len(l.lstrip(" ")) for l in body if l.strip()]
    m = re.search(r"[1-9]", header)
    if m:
        base = int(m.group(0))
    else:
        base = min(indents) if indents else 0
    content = [l[base:] if l.strip() else "" for l in body]
    if style == ">":
        text = ""
        for idx, c in enumerate(content):
            if idx == 0:
                text = c
            elif c == "" or content[idx - 1] == "" or c.startswith(" ") or content[idx - 1].startswith(" "):
                text += "\n" + c
            else:
                text += " " + c
    else:
        text = "\n".join(content)
    if not text:
        return ""
    chomp = "+" if "+" in header else "-" if "-" in header else ""
    if chomp == "-":
        return text
    if chomp == "+":
        return text + "\n" * (1 + trailing_blanks)
    return text + "\n"


def parse_frontmatter(lines: list[str]) -> tuple[dict[str, object] | None, list[tuple[int, str]]]:
    """Return (mapping, errors). mapping is None when the block cannot be delimited."""
    errors: list[tuple[int, str]] = []
    if not lines or lines[0].rstrip() != "---":
        return None, [(1, "frontmatter: file must start with '---' on line 1")]
    end = next((i for i in range(1, len(lines)) if lines[i].rstrip() == "---"), None)
    if end is None:
        return None, [(1, "frontmatter: closing '---' not found")]

    data: dict[str, object] = {}

    def put(key: str, value: object, lineno: int) -> None:
        if key in data:
            errors.append((lineno, f"frontmatter: duplicate key '{key}'"))
            return
        data[key] = value

    i = 1
    while i < end:
        raw = lines[i]
        lineno = i + 1
        if not raw.strip() or raw.lstrip().startswith("#"):
            i += 1
            continue
        if raw[0] in " \t":
            errors.append((lineno, f"frontmatter: unexpected indented line {raw.strip()!r}"))
            i += 1
            continue
        m = KEY_RE.match(raw)
        if not m:
            errors.append((lineno, f"frontmatter: expected 'key: value', got {raw.strip()!r}"))
            i += 1
            continue
        key, value = m.group(1), (m.group(2) or "").strip()

        # Following indented or blank lines belong to this entry.
        j = i + 1
        while j < end and (not lines[j].strip() or lines[j][0] in " \t"):
            j += 1
        block = lines[i + 1 : j]

        # A value may start on the next line: "key:" followed by an indented scalar.
        value_line = lineno
        if not value or value.startswith("#"):
            first = next((idx for idx, l in enumerate(block) if l.strip() and not l.strip().startswith("#")), None)
            if first is not None:
                value = block[first].strip()
                value_line = i + 2 + first
                block = block[first + 1 :]

        if value[:1] in ("|", ">"):
            header = _plain_value(value)
            if not BLOCK_SCALAR_RE.match(header):
                errors.append((lineno, f"frontmatter: {key}: invalid block scalar header {value!r}"))
            put(key, _block_scalar_value(value[0], header, block), lineno)
        elif value[:1] in ("'", '"'):
            text = "\n".join([value] + [l.strip() for l in block])
            parsed, stop, err = _scan_quoted(text)
            if err:
                errors.append((lineno, f"frontmatter: {key}: {err}"))
                put(key, "", lineno)
            else:
                rest = text[stop:].strip()
                if rest and not rest.startswith("#"):
                    errors.append((lineno, f"frontmatter: {key}: unexpected text after closing quote: {rest!r}"))
                put(key, parsed, lineno)
        elif value[:1] in ("[", "{"):
            errors.append((value_line, f"frontmatter: {key}: must be a scalar, not a sequence or mapping"))
            put(key, None, lineno)
        elif value[:1] in ("&", "*", "!", BT, "@", "%", ",", "]"):
            errors.append((value_line, f"frontmatter: {key}: anchors, aliases, and tags are not supported"))
            put(key, None, lineno)
        elif value == "-" or value.startswith("- ") or value == "?" or value.startswith("? "):
            errors.append((value_line, f"frontmatter: {key}: must be a scalar, not a sequence"))
            put(key, None, lineno)
        else:
            parts = [_plain_value(value)]
            nested = False
            for offset, cont in enumerate(block):
                s_ = cont.strip()
                if not s_ or s_.startswith("#"):
                    continue
                starts_block = not parts[0] and not any(parts[1:])
                if starts_block and (s_.startswith(("- ", "? ", "-\t")) or s_ in ("-", "?")):
                    errors.append((i + 2 + offset, f"frontmatter: {key}: nested sequence or mapping is not allowed"))
                    nested = True
                elif re.match(r"^[^:]+:(\s|$)", s_):
                    errors.append((i + 2 + offset, f"frontmatter: {key}: nested sequence or mapping is not allowed"))
                    nested = True
                parts.append(_plain_value(s_))
            joined = " ".join(p_ for p_ in parts if p_)
            if not nested and re.search(r":(\s|$)", joined):
                errors.append((lineno, f"frontmatter: {key}: plain value must not contain ': ' (quote it)"))
            if _is_non_string_plain(joined):
                put(key, None, lineno)
            else:
                put(key, joined, lineno)
        i = j
    return data, errors


def check_skill(skill_md: Path, root: Path) -> list[Finding]:
    rel = skill_md.relative_to(root).as_posix()
    findings: list[Finding] = []
    try:
        text = skill_md.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return [Finding(rel, 1, "file is not valid UTF-8")]
    if text.startswith("\ufeff"):
        findings.append(Finding(rel, 1, "file starts with a UTF-8 BOM; remove it"))
        text = text.lstrip("\ufeff")
    lines = text.splitlines()

    count = len(lines)
    if count > MAX_SKILL_LINES:
        findings.append(Finding(rel, count, f"line count: {count} lines exceeds the limit of {MAX_SKILL_LINES}"))

    data, errors = parse_frontmatter(lines)
    findings += [Finding(rel, ln, msg) for ln, msg in errors]
    if data is None:
        return findings

    dirname = skill_md.parent.name
    if "name" not in data:
        findings.append(Finding(rel, 1, "required field: 'name' is missing"))
    elif not isinstance(data["name"], str) or not data["name"].strip():
        findings.append(Finding(rel, 1, "required field: 'name' must be a non-empty string"))
    elif data["name"] != dirname:
        findings.append(Finding(rel, 1, f"required field: 'name' is {data['name']!r} but directory is {dirname!r}"))

    if "description" not in data:
        findings.append(Finding(rel, 1, "required field: 'description' is missing"))
    elif not isinstance(data["description"], str) or not data["description"].strip():
        findings.append(Finding(rel, 1, "required field: 'description' must be a non-empty string"))
    return findings


# --- links -----------------------------------------------------------------


def _escaped(text: str, i: int) -> bool:
    n = 0
    while i - 1 - n >= 0 and text[i - 1 - n] == "\\":
        n += 1
    return n % 2 == 1


def _blank(segment: str) -> str:
    return "".join("\n" if c == "\n" else " " for c in segment)


_QUOTE_RE = re.compile(r"^ {0,3}> ?")
_LIST_RE = re.compile(r"^( {0,3})([-+*]|\d{1,9}[.)])( {1,4}|$)")


def _split_containers(line: str) -> tuple[int, list[int], str]:
    """Return (blockquote depth, content columns of list items, remaining content)."""
    quotes = 0
    lists: list[int] = []
    rest = line
    while True:
        m = _QUOTE_RE.match(rest)
        if m:
            quotes += 1
            rest = rest[m.end():]
            continue
        m = _LIST_RE.match(rest)
        if m and not rest.lstrip().startswith(("-" * 3,)):
            marker_end = m.end()
            width = marker_end - len(m.group(1))
            if marker_end == len(rest) or rest[marker_end - 1] == " ":
                lists.append(width if rest[marker_end - 1:marker_end] == " " or marker_end == len(rest) else width)
                rest = rest[marker_end:]
                continue
        break
    return quotes, lists, rest


def strip_code(text: str) -> str:
    """Replace fenced code blocks and inline code spans with blanks, keeping offsets."""
    kept: list[str] = []
    fence: dict | None = None
    for line in text.split("\n"):
        quotes, lists, content = _split_containers(line)
        if fence is not None:
            # A fenced block ends when its container ends (blockquote or list item).
            left_container = quotes < fence["quotes"] or (
                quotes == fence["quotes"]
                and fence["lists"]
                and line.strip()
                and not lists[: len(fence["lists"])] == fence["lists"]
                and (len(line) - len(line.lstrip(" "))) < fence["indent"]
                and quotes <= fence["quotes"]
            )
            if left_container:
                fence = None
            else:
                m = re.match(r"^ {0,3}(" + BT + r"{3,}|~{3,})(.*)$", content.lstrip(" ") if lists or quotes else content)
                if m and m.group(1)[0] == fence["char"] and len(m.group(1)) >= fence["len"] and not m.group(2).strip():
                    fence = None
                kept.append(_blank(line))
                continue
        stripped = content.lstrip(" ")
        indent = len(content) - len(stripped)
        m = re.match(r"^(" + BT + r"{3,}|~{3,})(.*)$", stripped)
        if m and (indent <= 3 or lists or quotes or line.startswith("    ")) and not (m.group(1)[0] == BT and BT in m.group(2)):
            prefix_cols = len(line) - len(content)
            fence = {
                "char": m.group(1)[0],
                "len": len(m.group(1)),
                "quotes": quotes,
                "lists": lists,
                "indent": prefix_cols + indent,
            }
            kept.append(_blank(line))
            continue
        kept.append(line)
    text = "\n".join(kept)

    # Inline code spans: a run of N backticks closed by a run of exactly N, within a paragraph.
    out = list(text)
    i = 0
    n = len(text)
    while i < n:
        if text[i] != BT or (i > 0 and text[i - 1] == BT) or _escaped(text, i):
            i += 1
            continue
        j = i
        while j < n and text[j] == BT:
            j += 1
        run = j - i
        k = j
        close = None
        while k < n:
            if text[k] == "\n" and re.match(r"\n[ \t]*\n", text[k:]):
                break
            if text[k] == BT:
                e = k
                while e < n and text[e] == BT:
                    e += 1
                if e - k == run:
                    close = (k, e)
                    break
                k = e
                continue
            k += 1
        if close:
            for p in range(i, close[1]):
                if out[p] != "\n":
                    out[p] = " "
            i = close[1]
        else:
            i = j
    return "".join(out)


def _read_destination(text: str, i: int) -> tuple[str, int] | None:
    """Parse '(dest optional-title)' starting at text[i] == '('. Return (dest, end)."""
    n = len(text)
    i += 1
    while i < n and text[i] in " \t\n":
        i += 1
    if i >= n:
        return None
    if text[i] == "<":
        e = text.find(">", i + 1)
        if e < 0 or "\n" in text[i + 1 : e]:
            return None
        dest = text[i + 1 : e]
        i = e + 1
    else:
        start = i
        depth = 0
        while i < n and not text[i].isspace():
            if text[i] == "\\" and i + 1 < n:
                i += 2
                continue
            if text[i] == "(":
                depth += 1
            elif text[i] == ")":
                if depth == 0:
                    break
                depth -= 1
            i += 1
        dest = text[start:i]
    while i < n and text[i] in " \t\n":
        i += 1
    if i < n and text[i] in "\"'(":
        opener = text[i]
        closer = ")" if opener == "(" else opener
        e = text.find(closer, i + 1)
        if e < 0:
            return None
        i = e + 1
        while i < n and text[i] in " \t\n":
            i += 1
    if i < n and text[i] == ")":
        return dest, i + 1
    return None


def _norm_label(label: str) -> str:
    return " ".join(label.split()).casefold()


def find_links(text: str) -> list[tuple[int, str]]:
    """Return (offset, destination) for inline and reference-style links/images."""
    links: list[tuple[int, str]] = []
    defs: dict[str, str] = {}
    masked = list(text)
    for m in REF_DEF_RE.finditer(text):
        if m.group(1).startswith("^"):
            continue
        defs.setdefault(_norm_label(m.group(1)), m.group(2) or m.group(3))
        for p in range(m.start(), m.end()):
            if masked[p] != "\n":
                masked[p] = " "
    text = "".join(masked)

    n = len(text)
    i = 0
    while i < n:
        if text[i] == "\\" and i + 1 < n:
            i += 2
            continue
        if text[i] != "[":
            i += 1
            continue
        start = i - 1 if i > 0 and text[i - 1] == "!" else i
        # Find the matching ']'.
        depth = 0
        k = i
        close = None
        while k < n:
            c = text[k]
            if c == "\\":
                k += 2
                continue
            if c == "[":
                depth += 1
            elif c == "]":
                depth -= 1
                if depth == 0:
                    close = k
                    break
            k += 1
        if close is None:
            i += 1
            continue
        label = text[i + 1 : close]
        if label.startswith("^"):  # footnote reference
            i = close + 1
            continue
        after = close + 1
        if after < n and text[after] == "(":
            parsed = _read_destination(text, after)
            if parsed:
                links.append((start, parsed[0]))
                # Mask the destination and title so link-like text inside a title is ignored.
                for p in range(after, parsed[1]):
                    if masked[p] != "\n":
                        masked[p] = " "
                text = "".join(masked)
                i += 1  # keep scanning inside, so images inside links are found
                continue
        if after < n and text[after] == "[":
            e = text.find("]", after + 1)
            if e > 0 and "\n\n" not in text[after:e]:
                ref = text[after + 1 : e] or label
                if _norm_label(ref) in defs:
                    links.append((start, defs[_norm_label(ref)]))
                i += 1
                continue
        if _norm_label(label) in defs and label.strip():
            links.append((start, defs[_norm_label(label)]))
        i += 1  # scan inside the brackets for nested links
    return links


def check_links(md: Path, root: Path) -> list[Finding]:
    rel = md.relative_to(root).as_posix()
    findings: list[Finding] = []
    try:
        raw = md.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return [Finding(rel, 1, "file is not valid UTF-8")]
    text = strip_code(raw)
    found = find_links(text)
    # Reference definitions: check each destination once.
    stripped_lines = text.split("\n")
    for idx, line in enumerate(stripped_lines):
        m = REF_DEF_RE.match(line)
        if m and not m.group(1).startswith("^"):
            found.append((sum(len(l) + 1 for l in stripped_lines[:idx]), m.group(2) or m.group(3)))
    root_real = root.resolve()
    seen: set[tuple[int, str]] = set()
    for offset, target in sorted(found):
        if target.startswith("<") and target.endswith(">"):
            target = target[1:-1].strip()
        target = re.sub(r"\\(.)", r"\1", target)
        lineno = text.count("\n", 0, offset) + 1
        if (lineno, target) in seen:
            continue
        seen.add((lineno, target))
        if not target or target.startswith("#") or target.startswith("//"):
            continue
        if SCHEME_RE.match(target):
            continue
        path_part = target.split("#", 1)[0].split("?", 1)[0]
        if not path_part:
            continue
        path_part = unquote(path_part)
        if "\0" in path_part:
            findings.append(Finding(rel, lineno, f"local link {target!r}: contains a NUL byte"))
            continue
        if path_part.startswith("/"):
            findings.append(Finding(rel, lineno, f"local link {target!r}: absolute paths are not allowed"))
            continue
        try:
            resolved = (md.parent / path_part).resolve()
        except (OSError, ValueError, RuntimeError):  # RuntimeError: symlink loop (Python < 3.13)
            findings.append(Finding(rel, lineno, f"local link {target!r}: invalid path"))
            continue
        if resolved != root_real and root_real not in resolved.parents:
            findings.append(Finding(rel, lineno, f"local link {target!r}: resolves outside the repository"))
            continue
        try:
            exists = resolved.exists()
        except (OSError, ValueError):
            exists = False
        if not exists:
            findings.append(Finding(rel, lineno, f"broken local link {target!r}"))
    return findings


# --- driver ----------------------------------------------------------------


def lint(root: Path) -> tuple[list[Finding], int]:
    skills = root / "skills"
    findings: list[Finding] = []
    skill_dirs = sorted(p for p in skills.iterdir() if p.is_dir()) if skills.is_dir() else []
    checked = 0
    for d in skill_dirs:
        skill_md = d / "SKILL.md"
        if not skill_md.is_file():
            findings.append(Finding(d.relative_to(root).as_posix() + "/", 1, "SKILL.md is missing"))
            continue
        checked += 1
        findings += check_skill(skill_md, root)
    if skills.is_dir():
        for md in sorted(skills.rglob("*.md")):
            if md.is_file():
                findings += check_links(md, root)
    findings.sort(key=lambda f: (f.path, f.line, f.message))
    return findings, checked


def main(argv: list[str]) -> int:
    root = Path(argv[1] if len(argv) > 1 else Path(__file__).resolve().parents[2]).resolve()
    if not (root / "skills").is_dir():
        print(f"error: {root}/skills not found", file=sys.stderr)
        return 1
    findings, checked = lint(root)
    for f in findings:
        print(f)
    if findings:
        print(f"skill lint: {len(findings)} error(s) in {checked} skill(s)")
        return 1
    print(f"skill lint: OK ({checked} skills, line limit {MAX_SKILL_LINES})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
