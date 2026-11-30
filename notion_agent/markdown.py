from __future__ import annotations

import re

MAX_TEXT_LEN = 1800
MAX_RICH_TEXT_ITEMS = 95
MAX_TABLE_ROWS = 100
TIMELINE_SECTION_TITLE = "对话记录"

NOTION_CODE_LANGUAGES = frozenset({
    "abap", "agda", "arduino", "ascii art", "assembly", "bash", "basic", "bnf",
    "c", "c#", "c++", "clojure", "coffeescript", "coq", "css", "dart", "dhall",
    "diff", "docker", "ebnf", "elixir", "elm", "erlang", "f#", "flow", "fortran",
    "gherkin", "glsl", "go", "graphql", "groovy", "haskell", "hcl", "html",
    "idris", "java", "javascript", "json", "julia", "kotlin", "latex", "less",
    "lisp", "livescript", "llvm ir", "lua", "makefile", "markdown", "markup",
    "matlab", "mathematica", "mermaid", "nix", "notion formula", "objective-c",
    "ocaml", "pascal", "perl", "php", "plain text", "powershell", "prolog",
    "protobuf", "purescript", "python", "r", "racket", "reason", "ruby", "rust",
    "sass", "scala", "scheme", "scss", "shell", "smalltalk", "solidity", "sql",
    "swift", "toml", "typescript", "vb.net", "verilog", "vhdl", "visual basic",
    "webassembly", "xml", "yaml", "java/c/c++/c#",
})

CODE_LANGUAGE_ALIASES = {
    "py": "python",
    "py3": "python",
    "python3": "python",
    "js": "javascript",
    "jsx": "javascript",
    "mjs": "javascript",
    "cjs": "javascript",
    "ts": "typescript",
    "tsx": "typescript",
    "sh": "shell",
    "zsh": "shell",
    "fish": "shell",
    "yml": "yaml",
    "md": "markdown",
    "cpp": "c++",
    "cc": "c++",
    "cxx": "c++",
    "hpp": "c++",
    "h": "c",
    "cs": "c#",
    "csharp": "c#",
    "rb": "ruby",
    "rs": "rust",
    "kt": "kotlin",
    "kts": "kotlin",
    "dockerfile": "docker",
    "objc": "objective-c",
    "ps1": "powershell",
    "pwsh": "powershell",
    "tex": "latex",
    "jsonc": "json",
    "jsonl": "json",
    "ndjson": "json",
    "htm": "html",
    "xhtml": "xml",
    "golang": "go",
    "text": "plain text",
    "txt": "plain text",
    "plain": "plain text",
    "plaintext": "plain text",
    "csv": "plain text",
    "tsv": "plain text",
    "ini": "plain text",
    "env": "plain text",
    "dotenv": "plain text",
    "log": "plain text",
}

_INLINE_TOKEN = re.compile(
    r"(?P<code>`[^`\n]+`)"
    r"|(?P<link>\[(?P<link_label>[^\]\n]+)\]\((?P<link_url>[^)\s]+)\))"
    r"|(?P<bold_italic>\*\*\*(?=\S)(?P<bi_text>.+?)(?<=\S)\*\*\*)"
    r"|(?P<bold>\*\*(?=\S)(?P<b_text>.+?)(?<=\S)\*\*)"
    r"|(?P<bold_u>__(?=\S)(?P<bu_text>.+?)(?<=\S)__)"
    r"|(?P<strike>~~(?=\S)(?P<s_text>.+?)(?<=\S)~~)"
    r"|(?P<italic>\*(?=\S)(?P<i_text>[^*\n]+?)(?<=\S)\*)"
)

_FENCE_OPEN = re.compile(r"^[ \t]*(`{3,}|~{3,})[ \t]*([^\s`~]*).*$")
_HEADING = re.compile(r"^[ \t]*(#{1,6})[ \t]+(.*)$")
_HRULE = re.compile(r"^[ \t]*(?:-[ \t]*){3,}$|^[ \t]*(?:\*[ \t]*){3,}$|^[ \t]*(?:_[ \t]*){3,}$")
_TODO = re.compile(r"^([ \t]*)[-*+][ \t]+\[([ xX])\][ \t]+(.*)$")
_BULLET = re.compile(r"^([ \t]*)[-*+][ \t]+(.*)$")
_ORDERED = re.compile(r"^([ \t]*)\d+[.)][ \t]+(.*)$")
_QUOTE = re.compile(r"^[ \t]*>[ \t]?(.*)$")
_TABLE_SEP = re.compile(r"^[ \t]*\|?[ \t]*:?-{2,}:?(?:[ \t]*\|[ \t]*:?-{2,}:?)*[ \t]*\|?[ \t]*$")


def _normalize_language(raw: str) -> str:
    key = (raw or "").strip().lower()
    if not key:
        return "plain text"
    mapped = CODE_LANGUAGE_ALIASES.get(key, key)
    return mapped if mapped in NOTION_CODE_LANGUAGES else "plain text"


def _valid_http_url(url: str) -> bool:
    return (
        len(url) <= 2000
        and (url.startswith("http://") or url.startswith("https://"))
        and not any(ch.isspace() for ch in url)
    )


def _text_item(content: str, *, bold=False, italic=False, strikethrough=False,
               code=False, color="default", link=None):
    text_obj = {"content": content}
    if link:
        text_obj["link"] = {"url": link}
    item = {
        "type": "text",
        "text": text_obj,
        "annotations": {
            "bold": bold,
            "italic": italic,
            "strikethrough": strikethrough,
            "underline": False,
            "code": code,
            "color": color,
        },
    }
    return item


def _emit_chunks(items: list[dict], content: str, **kwargs):
    if not content:
        return
    for i in range(0, len(content), MAX_TEXT_LEN):
        items.append(_text_item(content[i:i + MAX_TEXT_LEN], **kwargs))


def parse_inline(text: str, *, color: str = "default") -> list[dict]:
    """Parse inline Markdown into a valid Notion rich_text array."""
    if not text:
        return []
    items: list[dict] = []
    pos = 0
    for match in _INLINE_TOKEN.finditer(text):
        start, end = match.span()
        if start > pos:
            _emit_chunks(items, text[pos:start], color=color)
        if match.group("code"):
            inner = match.group("code")[1:-1]
            _emit_chunks(items, inner, code=True, color=color)
        elif match.group("link"):
            label = match.group("link_label")
            url = match.group("link_url")
            if _valid_http_url(url):
                _emit_chunks(items, label, color=color, link=url)
            else:
                _emit_chunks(items, label, color=color)
        elif match.group("bold_italic"):
            _emit_chunks(items, match.group("bi_text"), bold=True, italic=True, color=color)
        elif match.group("bold"):
            _emit_chunks(items, match.group("b_text"), bold=True, color=color)
        elif match.group("bold_u"):
            _emit_chunks(items, match.group("bu_text"), bold=True, color=color)
        elif match.group("strike"):
            _emit_chunks(items, match.group("s_text"), strikethrough=True, color=color)
        elif match.group("italic"):
            _emit_chunks(items, match.group("i_text"), italic=True, color=color)
        pos = end
    if pos < len(text):
        _emit_chunks(items, text[pos:], color=color)
    if len(items) > MAX_RICH_TEXT_ITEMS:
        head = items[:MAX_RICH_TEXT_ITEMS - 1]
        tail_text = "".join(x["text"]["content"] for x in items[MAX_RICH_TEXT_ITEMS - 1:])
        head.append(_text_item(tail_text[:MAX_TEXT_LEN], color=color))
        return head
    return items


def plain_rich_text(text: str, *, bold=False, color="default") -> list[dict]:
    items: list[dict] = []
    _emit_chunks(items, text, bold=bold, color=color)
    return items[:MAX_RICH_TEXT_ITEMS]


def paragraph_block(text: str, *, color: str = "default", parse_md: bool = True) -> dict:
    rt = parse_inline(text, color=color) if parse_md else plain_rich_text(text, color=color)
    return {"object": "block", "type": "paragraph", "paragraph": {"rich_text": rt, "color": color}}


def meta_block(text: str) -> dict:
    return paragraph_block(text, color="gray", parse_md=False)


def divider_block() -> dict:
    return {"object": "block", "type": "divider", "divider": {}}


def heading_block(level: int, text: str, *, toggleable: bool = False,
                  color: str = "default", children: list[dict] | None = None,
                  parse_md: bool = False) -> dict:
    kind = f"heading_{level}"
    rt = parse_inline(text) if parse_md else plain_rich_text(text)
    body = {"rich_text": rt, "is_toggleable": toggleable, "color": color}
    blk = {"object": "block", "type": kind, kind: body}
    if children:
        blk["_children"] = children
    return blk


def _split_table_row(line: str) -> list[str]:
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|") and not stripped.endswith(r"\|"):
        stripped = stripped[:-1]
    cells = []
    buf = []
    escaped = False
    for ch in stripped:
        if escaped:
            buf.append(ch)
            escaped = False
        elif ch == "\\":
            escaped = True
        elif ch == "|":
            cells.append("".join(buf).strip())
            buf = []
        else:
            buf.append(ch)
    if escaped:
        buf.append("\\")
    cells.append("".join(buf).strip())
    return cells


def _is_table_start(lines: list[str], idx: int) -> bool:
    if idx + 1 >= len(lines):
        return False
    header = lines[idx].strip()
    sep = lines[idx + 1].strip()
    if "|" not in header or not _TABLE_SEP.match(sep):
        return False
    return len(_split_table_row(header)) >= 1


def _make_table_blocks(rows: list[list[str]]) -> list[dict]:
    if not rows:
        return []
    width = max(len(r) for r in rows)
    if width == 0:
        return []
    normalized = [r + [""] * (width - len(r)) for r in rows]
    blocks = []
    for start in range(0, len(normalized), MAX_TABLE_ROWS):
        chunk = normalized[start:start + MAX_TABLE_ROWS]
        blocks.append({
            "object": "block",
            "type": "table",
            "table": {
                "table_width": width,
                "has_column_header": start == 0,
                "has_row_header": False,
                "children": [
                    {
                        "object": "block",
                        "type": "table_row",
                        "table_row": {
                            "cells": [parse_inline(cell) for cell in row]
                        },
                    }
                    for row in chunk
                ],
            },
        })
    return blocks


def _make_code_blocks(content: str, language: str) -> list[dict]:
    lang = _normalize_language(language)
    # Split very large code blocks so each stays well under Notion's 100 rich_text limit.
    max_block_chars = MAX_TEXT_LEN * 80
    if not content:
        return [{"object": "block", "type": "code", "code": {"rich_text": [], "language": lang}}]
    blocks = []
    for start in range(0, len(content), max_block_chars):
        chunk = content[start:start + max_block_chars]
        blocks.append({
            "object": "block",
            "type": "code",
            "code": {"rich_text": plain_rich_text(chunk), "language": lang},
        })
    return blocks


def _make_list_item(kind: str, content: str, *, checked: bool | None = None) -> dict:
    body: dict = {"rich_text": parse_inline(content)}
    if kind == "to_do":
        body["checked"] = bool(checked)
    return {"object": "block", "type": kind, kind: body}


def _indent_width(prefix: str) -> int:
    return len(prefix.replace("\t", "  "))


def _is_block_boundary(lines: list[str], idx: int) -> bool:
    line = lines[idx]
    if not line.strip():
        return True
    if (_FENCE_OPEN.match(line) or _HEADING.match(line) or _HRULE.match(line)
            or _TODO.match(line) or _BULLET.match(line) or _ORDERED.match(line)
            or _QUOTE.match(line) or _is_table_start(lines, idx)):
        return True
    return False


def markdown_to_blocks(text: str) -> list[dict]:
    """Convert standard Markdown into a tree of Notion blocks (standard library only)."""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    blocks: list[dict] = []
    idx = 0
    total = len(lines)
    # Track the most recent top-level list item and its base indent for 1-level nesting.
    last_list_item: tuple[int, dict] | None = None

    while idx < total:
        line = lines[idx]
        if not line.strip():
            idx += 1
            last_list_item = None
            continue

        # Fenced code block
        if m := _FENCE_OPEN.match(line):
            last_list_item = None
            fence = m.group(1)
            fence_char = fence[0]
            fence_len = len(fence)
            lang = m.group(2)
            idx += 1
            code_lines = []
            close_pat = re.compile(rf"^[ \t]*{re.escape(fence_char)}{{{fence_len},}}[ \t]*$")
            while idx < total and not close_pat.match(lines[idx]):
                code_lines.append(lines[idx])
                idx += 1
            if idx < total:
                idx += 1
            blocks.extend(_make_code_blocks("\n".join(code_lines), lang))
            continue

        # Table
        if _is_table_start(lines, idx):
            last_list_item = None
            rows = [_split_table_row(lines[idx])]
            idx += 2  # skip header and separator
            while idx < total and lines[idx].strip() and "|" in lines[idx]:
                if _FENCE_OPEN.match(lines[idx]) or _HEADING.match(lines[idx]):
                    break
                rows.append(_split_table_row(lines[idx]))
                idx += 1
            blocks.extend(_make_table_blocks(rows))
            continue

        # Heading -> heading_4 (non-toggleable) so subheadings fit cleanly under reply H4
        if m := _HEADING.match(line):
            last_list_item = None
            content = re.sub(r"[ \t]+#+[ \t]*$", "", m.group(2).strip())
            if content:
                blocks.append(heading_block(4, content, toggleable=False, parse_md=True))
            idx += 1
            continue

        # Horizontal rule
        if _HRULE.match(line):
            last_list_item = None
            blocks.append(divider_block())
            idx += 1
            continue

        # Blockquote
        if _QUOTE.match(line):
            last_list_item = None
            q_lines = []
            while idx < total and (qm := _QUOTE.match(lines[idx])):
                q_lines.append(qm.group(1))
                idx += 1
            q_text = "\n".join(q_lines).strip()
            blocks.append({
                "object": "block",
                "type": "quote",
                "quote": {"rich_text": parse_inline(q_text)},
            })
            continue

        # Checklist / bullet / ordered list
        list_match = None
        if m := _TODO.match(line):
            list_match = ("to_do", _indent_width(m.group(1)), m.group(3).strip(), m.group(2).lower() == "x")
        elif m := _BULLET.match(line):
            list_match = ("bulleted_list_item", _indent_width(m.group(1)), m.group(2).strip(), None)
        elif m := _ORDERED.match(line):
            list_match = ("numbered_list_item", _indent_width(m.group(1)), m.group(2).strip(), None)
        if list_match is not None:
            kind, indent, content, checked = list_match
            item = _make_list_item(kind, content, checked=checked)
            if last_list_item is not None and indent >= last_list_item[0] + 2:
                last_list_item[1].setdefault("_children", []).append(item)
            else:
                blocks.append(item)
                last_list_item = (indent, item)
            idx += 1
            continue

        # Paragraph: group consecutive plain text lines
        last_list_item = None
        p_lines = [line]
        idx += 1
        while idx < total and not _is_block_boundary(lines, idx):
            p_lines.append(lines[idx])
            idx += 1
        p_text = "\n".join(p_lines).strip()
        if p_text:
            # Split extremely long paragraphs to stay safely within Notion rich_text limits.
            max_para = MAX_TEXT_LEN * 10
            for start in range(0, len(p_text), max_para):
                blocks.append(paragraph_block(p_text[start:start + max_para]))

    return blocks


def timeline_entry_block(author: str, meta: str, text: str) -> dict:
    return heading_block(
        4,
        author,
        toggleable=True,
        color="gray_background" if author == "用户" else "default",
        children=[meta_block(meta), *markdown_to_blocks(text)],
    )
