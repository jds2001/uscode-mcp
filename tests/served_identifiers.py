"""Identifier extraction for the served-examples rule (WO-40, R48b; 40-tools.md, "Served
examples name nothing a suite prompt names").

Both sides are reduced to tagged tuples by the contract's rules (i)-(vi), and the rule is
that the two sets do not intersect. Nothing here lists an allowed or expected example.

  (i)   ("usc", title, appendix, number) — a US Code citation; "§", any subsection suffix and
        "note" dropped; number is the section or "rule N". A citation into a title's
        appendix also names the appendix itself, ("usc", title, True, None), which is all a
        bare "28 U.S.C. App." names.
  (ii)  ("law", "public"|"private", congress, number) — from a citation string, a
        `congress:N docnumber:M` pair, or a PLAW- id.
  (iii) ("package", id) — USCODE-YYYY-titleN or PLAW-…, lowercased.
  (iv)  ("granule", id) — a USCODE package id followed by further segments, lowercased.
  (v)   ("title", N) — from `usctitlenum:N` and `packageid:USCODE-YYYY-titleN` only, against
        the titles of the manifest's fixtures.
  (vi)  ("heading", word) — the word of a `title:` heading search, against every word of
        every prompt.

Two parameter descriptions spell a citation across two fields rather than in one string —
`title` with `section` on get_us_code_section, `congress` with `law_number` on
get_public_law — and their examples are read as such: a `title` example is a title number
(rule (v)'s kind), a `section` example a section number matched against every suite
citation's number in any title, and a `congress` example paired with each `law_number`
example is a public law."""

from __future__ import annotations

import ast
import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
MANIFEST = REPO / "documentation" / "e2e-manifest.json"
SOURCE = REPO / "src" / "uscode_mcp"
# Every module whose string literals can reach a consumer: messages, templates, banners,
# refusals, parse errors, descriptions and instructions.
SERVED_MODULES = ("citations.py", "govinfo.py", "htmltext.py", "server.py", "superseded.py", "tools.py")

_USC = re.compile(
    r"\b(\d+)\s*U\.?\s?S\.?\s?C\.?(?![A-Za-z])\s*(?:§+\s*)?"
    r"(?:(App\.?)(?![A-Za-z])\s*)?"
    r"(?:(Rule\s+\d+(?:\.\d+)*)|(\d[0-9A-Za-z]*(?:-[0-9A-Za-z]+)*))?",
)
_TITLE_APPENDIX = re.compile(r"\btitle\s+(\d+)\s+Appendix\b", re.I)
_LAW = re.compile(r"\b(Pub\.\s*L\.|Public\s+Law|P\.\s*L\.|Private\s+Law|Priv\.\s*L\.)\s*(\d+)\s*[-–]\s*(\d+)", re.I)
_CONGRESS_DOCNUMBER = re.compile(r"\bcongress:(\d+)\s+docnumber:(\d+)", re.I)
_PLAW_ID = re.compile(r"\bPLAW-(\d+)(publ|pvtl)(\d+)\b", re.I)
_USCODE_ID = re.compile(r"\bUSCODE-\d{4}-title\d+(?:-[A-Za-z0-9._]*[A-Za-z0-9])*", re.I)
_USCTITLENUM = re.compile(r"\busctitlenum:(\d+)", re.I)
_PACKAGEID_TITLE = re.compile(r"\bpackageid:USCODE-\d{4}-title(\d+)\b", re.I)
_HEADING = re.compile(r"(?<![A-Za-z])title:([A-Za-z]+)")
_WORD = re.compile(r"[A-Za-z]+")


def _number(raw: str) -> str:
    return " ".join(raw.lower().split())


def citations(text: str) -> set[tuple]:
    found: set[tuple] = set()
    for m in _USC.finditer(text):
        title, app, rule, section = m.group(1), bool(m.group(2)), m.group(3), m.group(4)
        number = _number(rule) if rule else (section.lower() if section else None)
        if app:
            found.add(("usc", title, True, None))
        if number is not None:
            found.add(("usc", title, app, number))
    for m in _TITLE_APPENDIX.finditer(text):
        found.add(("usc", m.group(1), True, None))
    return found


def laws(text: str) -> set[tuple]:
    found: set[tuple] = set()
    for m in _LAW.finditer(text):
        kind = "private" if m.group(1).lower().startswith("priv") else "public"
        found.add(("law", kind, int(m.group(2)), int(m.group(3))))
    for m in _CONGRESS_DOCNUMBER.finditer(text):
        found.add(("law", "public", int(m.group(1)), int(m.group(2))))
    for m in _PLAW_ID.finditer(text):
        kind = "public" if m.group(2).lower() == "publ" else "private"
        found.add(("law", kind, int(m.group(1)), int(m.group(3))))
    return found


def ids(text: str) -> set[tuple]:
    found: set[tuple] = set()
    for m in _PLAW_ID.finditer(text):
        found.add(("package", m.group(0).lower()))
    for m in _USCODE_ID.finditer(text):
        value = m.group(0).lower()
        package = re.match(r"uscode-\d{4}-title\d+", value).group(0)
        found.add(("package", package) if value == package else ("granule", value))
    return found


def scoped_titles(text: str) -> set[tuple]:
    return {("title", int(n)) for rx in (_USCTITLENUM, _PACKAGEID_TITLE) for n in rx.findall(text)}


def headings(text: str) -> set[tuple]:
    return {("heading", w.lower()) for w in _HEADING.findall(text)}


def extract(text: str) -> set[tuple]:
    """Every identifier one fixed served string names."""
    return citations(text) | laws(text) | ids(text) | scoped_titles(text) | headings(text)


def parameter_pairs(tools: list[dict]) -> set[tuple]:
    """Examples spelled across two parameters (see the module docstring)."""
    found: set[tuple] = set()
    for tool in tools:
        props = (tool.get("input_schema") or tool.get("inputSchema") or {}).get("properties", {})

        def quoted(name: str, rx: str, props: dict = props) -> list[str]:
            return re.findall(rx, props.get(name, {}).get("description", ""))

        found |= {("title", int(t)) for t in quoted("title", r'"(\d+)"')}
        found |= {("section", s.lower()) for s in quoted("section", r'"(\d[0-9A-Za-z-]*)"')}
        for congress in quoted("congress", r"\((\d+)\)"):
            for number in quoted("law_number", r"\((\d+)\)"):
                found.add(("law", "public", int(congress), int(number)))
    return found


def tool_texts(tools: list[dict]) -> list[str]:
    texts = []
    for tool in tools:
        texts.append(tool.get("description") or "")
        props = (tool.get("input_schema") or tool.get("inputSchema") or {}).get("properties", {})
        texts += [p.get("description", "") for p in props.values()]
    return texts


def module_literals(path: Path) -> list[str]:
    """Every string literal but docstrings; f-string templates before their fills, with
    each placeholder as "{}"."""
    tree = ast.parse(path.read_text())
    docstrings = {
        id(node.body[0].value)
        for node in ast.walk(tree)
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
        and node.body
        and isinstance(node.body[0], ast.Expr)
        and isinstance(node.body[0].value, ast.Constant)
        and isinstance(node.body[0].value.value, str)
    }
    in_fstring = {id(v) for node in ast.walk(tree) if isinstance(node, ast.JoinedStr) for v in node.values}
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.JoinedStr):
            out.append(
                "".join(v.value if isinstance(v, ast.Constant) else "{}" for v in node.values)  # type: ignore[union-attr]
            )
        elif (
            isinstance(node, ast.Constant)
            and isinstance(node.value, str)
            and id(node) not in docstrings
            and id(node) not in in_fstring
        ):
            out.append(node.value)
    return out


def served_side(tools: list[dict], instructions: str, literals: list[str]) -> dict[tuple, list[str]]:
    """Identifier -> the served strings (abridged) that name it."""
    named: dict[tuple, list[str]] = {}
    for text in [instructions, *tool_texts(tools), *literals]:
        for ident in extract(text):
            named.setdefault(ident, []).append(" ".join(text.split())[:160])
    for ident in parameter_pairs(tools):
        named.setdefault(ident, []).append("(parameter examples)")
    return named


def load_manifest(path: Path = MANIFEST) -> dict:
    manifest = json.loads(path.read_text())
    if not manifest.get("prompts") or not manifest.get("fixtures"):
        raise ValueError(f"{path}: no prompts or no fixtures — an empty suite side is not 'no overlap'")
    return manifest


def _granule_citation(granule: str) -> set[tuple]:
    """The citation a USCODE granule id's title and last segment spell."""
    g = granule.lower()
    title = re.match(r"uscode-\d{4}-title(\d+)-", g)
    sec = re.search(r"-sec(.+?)(?:_\d+)?$", g)
    rule = re.search(r"-rule(\d+(?:\.\d+)*)$", g)
    if not title or not (sec or rule):
        return set()
    app = "-app-" in g
    found = {("usc", title.group(1), app, sec.group(1) if sec else "rule " + rule.group(1))}
    if app:
        found.add(("usc", title.group(1), True, None))
    return found


def suite_side(manifest: dict) -> dict[tuple, list[str]]:
    """Identifier -> the prompts or fixtures that name it. Prompt words for (vi) are
    returned under ("heading", word) so the intersection is a plain set intersection."""
    named: dict[tuple, list[str]] = {}

    def add(ident: tuple, where: str) -> None:
        named.setdefault(ident, []).append(where)

    for prompt in manifest["prompts"]:
        text, pid = prompt["prompt"], prompt["id"]
        for ident in citations(text) | laws(text):
            add(ident, f"prompt {pid}")
            if ident[0] == "usc" and ident[3] is not None:
                add(("section", ident[3]), f"prompt {pid}")
        for word in _WORD.findall(text):
            add(("heading", word.lower()), f"prompt {pid}")
    for key, fixture in manifest["fixtures"].items():
        values = [fixture.get("package_id"), fixture.get("granule_id"), *(fixture.get("granule_ids") or [])]
        for value in filter(None, values):
            for ident in ids(value):
                add(ident, f"fixture {key}")
                tm = re.match(r"uscode-\d{4}-title(\d+)", ident[1])
                if tm:
                    add(("title", int(tm.group(1))), f"fixture {key}")
                if ident[0] == "granule":
                    for cite in _granule_citation(ident[1]):
                        add(cite, f"fixture {key}")
                        if cite[3] is not None:
                            add(("section", cite[3]), f"fixture {key}")
            for ident in laws(value):
                add(ident, f"fixture {key}")
    return named


def overlap(served: dict[tuple, list[str]], suite: dict[tuple, list[str]]) -> list[tuple]:
    return sorted(set(served) & set(suite), key=repr)


def served_from_source(tools: list[dict], instructions: str, source: Path = SOURCE) -> dict[tuple, list[str]]:
    literals = [s for name in SERVED_MODULES for s in module_literals(source / name)]
    return served_side(tools, instructions, literals)
