"""Text derivation from GovInfo /htm payloads, windowed truncation, and location.

Contracts from documentation/40-tools.md:

- The /htm payload is HTML (O5); the server strips it to readable plain text and
  no statutory content may be dropped — source credits and statutory notes included
  (O15, R4). Stripping here is purely structural (tags removed, block structure
  becomes newlines); every piece of text content is preserved.
- ``currentthrough`` is parsed from the payload's embedded comment (O5, O15) and is
  the non-optional staleness disclosure; callers must state when it cannot be parsed.
- No silent truncation: windowing always reports total length, the window returned,
  and the start_char to continue from. A truncated response carries the disclosure
  in ``banner`` while ``content`` contains payload text only.
- Locating content in large payloads (R12): :func:`find_occurrences` reports the
  true occurrence count with offsets in the same coordinate system as
  ``start_char``/``total_chars``, and :func:`html_to_text_with_structure` derives a
  USCODE granule's field list from the upstream ``field-start``/``field-end``
  comment markers ONLY (O36) — never from heading heuristics — degrading to a
  disclosed omission when those markers are absent or unbalanced. Each field carries
  its extent as an exclusive ``end_char`` (R13b), and the block rides only on
  locating calls (R13a) — see :func:`structure_omitted_for_reading_call`.
"""

from __future__ import annotations

import re
from bisect import bisect_right
from html.parser import HTMLParser
from typing import Any

_CURRENTTHROUGH_RE = re.compile(r"currentthrough\D{0,3}(\d{8})", re.IGNORECASE)
_EDITION_YEAR_RE = re.compile(r"^USCODE-(\d{4})-", re.IGNORECASE)
# Upstream field delimiters, measured in USCODE granule payloads (O36). Tolerant of
# whitespace variation inside the comment; the field name itself is taken verbatim.
_FIELD_MARKER_RE = re.compile(r"^\s*field-(start|end)\s*:\s*(\S+?)\s*$", re.IGNORECASE)

FIND_MAX_OCCURRENCES = 50
FIND_SNIPPET_CONTEXT = 80

# Tags that imply a line break when converting to plain text.
_BLOCK_TAGS = {
    "p",
    "div",
    "br",
    "li",
    "ul",
    "ol",
    "table",
    "tr",
    "hr",
    "section",
    "article",
    "blockquote",
    "pre",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
}
_SKIP_TAGS = {"script", "style"}


def extract_currentthrough(html: str) -> str | None:
    """Return the currentthrough date as YYYY-MM-DD, or None if it cannot be parsed."""
    m = _CURRENTTHROUGH_RE.search(html)
    if not m:
        return None
    raw = m.group(1)
    return f"{raw[0:4]}-{raw[4:6]}-{raw[6:8]}"


def edition_year_from_package_id(package_id: str | None) -> int | None:
    """Parse the edition year from a USCODE package id like 'USCODE-2024-title17'."""
    if not package_id:
        return None
    m = _EDITION_YEAR_RE.match(package_id)
    return int(m.group(1)) if m else None


class _TextExtractor(HTMLParser):
    """Strip HTML to text while recording, in pre-normalization text coordinates,
    where each upstream field marker and each ``<h4 class="note-head">`` fell."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._parts: list[str] = []
        self._len = 0
        self._skip_depth = 0
        self.markers: list[tuple[str, str, int]] = []  # (kind, field, raw offset)
        self.note_heads: list[tuple[int, str]] = []  # (raw offset, heading text)
        self._head_buf: list[str] | None = None
        self._head_offset = 0

    def _emit(self, text: str) -> None:
        self._parts.append(text)
        self._len += len(text)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in _SKIP_TAGS:
            self._skip_depth += 1
            return
        if tag in _BLOCK_TAGS:
            self._emit("\n")
        if tag == "h4" and self._skip_depth == 0:
            classes = ""
            for name, value in attrs:
                if name.lower() == "class" and value:
                    classes = value
            if "note-head" in classes.split():
                self._head_buf = []
                self._head_offset = self._len

    def handle_endtag(self, tag: str) -> None:
        if tag in _SKIP_TAGS:
            if self._skip_depth > 0:
                self._skip_depth -= 1
            return
        if tag == "h4" and self._head_buf is not None:
            heading = re.sub(r"\s+", " ", "".join(self._head_buf)).strip()
            if heading:
                self.note_heads.append((self._head_offset, heading))
            self._head_buf = None
        if tag in _BLOCK_TAGS:
            self._emit("\n")

    def handle_data(self, data: str) -> None:
        if self._skip_depth:
            return
        if self._head_buf is not None:
            self._head_buf.append(data)
        self._emit(data)

    def handle_comment(self, data: str) -> None:
        m = _FIELD_MARKER_RE.match(data)
        if m:
            self.markers.append((m.group(1).lower(), m.group(2), self._len))

    def raw_text(self) -> str:
        return "".join(self._parts)


# The whitespace normalization, as dropped ranges of the raw text (WO-15 D). Step 1:
# trailing spaces/tabs at the end of each line and of the string. Step 2: in a run of
# newlines separated by nothing but such blanks (which step 1 drops), every newline
# after the second. Step 3 (in _dropped_ranges): strip both ends.
_TRAILING_BLANKS_RE = re.compile(r"[ \t]+(?=\n|\Z)")
_NEWLINE_RUN_RE = re.compile(r"\n(?:[ \t]*\n){2,}")


def _dropped_ranges(raw: str) -> list[tuple[int, int]]:
    """The half-open ``[start, end)`` ranges of ``raw`` that normalization drops,
    sorted and merged. Normalization only ever drops characters — never inserts or
    rewrites any — so these ranges describe it completely."""
    ranges: list[tuple[int, int]] = [(m.start(), m.end()) for m in _TRAILING_BLANKS_RE.finditer(raw)]
    for m in _NEWLINE_RUN_RE.finditer(raw):
        seen = 0
        for i in range(m.start(), m.end()):
            if raw[i] == "\n":
                seen += 1
                if seen > 2:
                    ranges.append((i, i + 1))
    # Strip both ends: a non-whitespace character is never dropped by steps 1–2, so
    # everything before the first one and after the last one goes.
    lo, hi = 0, len(raw)
    while lo < hi and raw[lo].isspace():
        lo += 1
    while hi > lo and raw[hi - 1].isspace():
        hi -= 1
    if lo:
        ranges.append((0, lo))
    if hi < len(raw):
        ranges.append((hi, len(raw)))
    ranges.sort()
    merged: list[tuple[int, int]] = []
    for start, end in ranges:
        if merged and start <= merged[-1][1]:
            if end > merged[-1][1]:
                merged[-1] = (merged[-1][0], end)
        else:
            merged.append((start, end))
    return merged


class _OffsetMap:
    """Maps a raw-text offset to its normalized offset: the raw offset minus the
    dropped characters before it. Built from the dropped ranges alone, so its size is
    the number of ranges, not the length of the text (WO-15 D: the per-character
    index map it replaces cost ~217 MB on a 3.1M-character law, S26 finding 4)."""

    __slots__ = ("_starts", "_ends", "_dropped_through")

    def __init__(self, ranges: list[tuple[int, int]]) -> None:
        self._starts = [start for start, _ in ranges]
        self._ends = [end for _, end in ranges]
        self._dropped_through: list[int] = []
        total = 0
        for start, end in ranges:
            total += end - start
            self._dropped_through.append(total)

    def __call__(self, raw_offset: int) -> int:
        i = bisect_right(self._starts, raw_offset)  # ranges that start at or before the offset
        if i == 0:
            return raw_offset
        dropped = self._dropped_through[i - 1]
        overhang = self._ends[i - 1] - raw_offset  # the part of the last range not before the offset
        if overhang > 0:
            dropped -= overhang
        return raw_offset - dropped


def _normalize(raw: str) -> tuple[str, _OffsetMap]:
    """Normalize whitespace and return ``(text, to_normalized)``, where
    ``to_normalized(raw_offset)`` is the offset in ``text`` of the first kept
    character at or after ``raw_offset`` — the coordinate a field marker at that raw
    position has in the served text.

    The three steps are the ones :func:`html_to_text` has always applied: trim
    trailing spaces/tabs per line, collapse runs of 3+ newlines to 2, strip the
    ends. Each drops characters and never inserts or rewrites any, so the text is a
    subsequence of ``raw`` and the mapping is exact.
    """
    ranges = _dropped_ranges(raw)
    parts: list[str] = []
    pos = 0
    for start, end in ranges:
        parts.append(raw[pos:start])
        pos = end
    parts.append(raw[pos:])
    return "".join(parts), _OffsetMap(ranges)


def html_to_text(html: str) -> str:
    """Strip HTML to readable plain text, preserving all text content."""
    return html_to_text_with_structure(html)[0]


_MARKERLESS_NOTE = (
    "Structure is derived only from the payload's upstream field-start/field-end markers "
    "and never guessed from headings — so it is omitted rather than approximated. The "
    "text itself is unaffected; use `find` to locate content by substring."
)


def _structure_omitted(reason: str, note: str = _MARKERLESS_NOTE) -> dict[str, Any]:
    return {"omitted": True, "reason": reason, "note": note}


def structure_omitted_for_reading_call(start_char: int) -> dict[str, Any]:
    """R13a: the field list rides only on locating calls (``start_char=0``).

    It is invariant per (section, year) and was measured at roughly 15x the payload of
    a small window (O38) — repeating it on every read is overhead on the exact
    operation the facility exists to make cheap. The omitted flag is still present, so
    a consumer (and the harness check) sees structure-present-or-disclosed either way.
    """
    return _structure_omitted(
        f"this is a reading call (start_char={start_char}), not a locating call",
        note=(
            "The field list is invariant for this section and edition, so it is returned only "
            "on locating calls rather than repeated on every window. Re-request this citation "
            "with start_char=0 (or omitted) to get it."
        ),
    )


def html_to_text_with_structure(html: str) -> tuple[str, dict[str, Any]]:
    """Return (plain text, structure block).

    The structure block is R12b: the payload's fields in document order as
    ``{field, heading, start_char}``, with ``start_char`` in the same coordinate
    system as the windowing arguments. Marker absence or imbalance degrades to a
    disclosed omission (``{"omitted": true, "reason": ...}``), never a failure —
    two granules measured is not a corpus guarantee (O36).
    """
    extractor = _TextExtractor()
    extractor.feed(html)
    extractor.close()
    text, to_normalized = _normalize(extractor.raw_text())

    if not extractor.markers:
        return text, _structure_omitted("this payload carries no field-start/field-end markers")

    # Balance the markers. Proper nesting is required: an end must close the
    # innermost open field, and nothing may be left open.
    stack: list[dict[str, Any]] = []
    spans: list[dict[str, Any]] = []
    for kind, name, offset in extractor.markers:
        if kind == "start":
            span = {"field": name, "raw_start": offset, "raw_end": None}
            spans.append(span)
            stack.append(span)
            continue
        if not stack:
            return text, _structure_omitted(f"field-end:{name} with no open field")
        if stack[-1]["field"] != name:
            return text, _structure_omitted(
                f"field-end:{name} does not close the innermost open field-start:{stack[-1]['field']}"
            )
        stack.pop()["raw_end"] = offset
    if stack:
        unclosed = ", ".join(sorted({s["field"] for s in stack}))
        return text, _structure_omitted(f"unclosed field-start marker(s): {unclosed}")

    # Each note-head belongs to the innermost field span containing it; a field's
    # heading is the first such head. Spans are properly nested and in document
    # order, so the innermost container is the last one that opened before the head.
    headings: dict[int, str] = {}
    for head_offset, heading in extractor.note_heads:
        innermost = None
        for idx, span in enumerate(spans):
            if span["raw_start"] <= head_offset < span["raw_end"]:
                innermost = idx
        if innermost is not None and innermost not in headings:
            headings[innermost] = heading

    fields = [
        {
            "field": span["field"],
            "heading": headings.get(idx),
            "start_char": to_normalized(span["raw_start"]),
            "end_char": to_normalized(span["raw_end"]),
        }
        for idx, span in enumerate(spans)
    ]
    return text, {
        "omitted": False,
        "fields": fields,
        "note": (
            "Field boundaries come from the payload's own upstream markers. `start_char` and "
            "`end_char` (exclusive) share the coordinate system of total_chars/start_char, so a "
            "field can be read by re-requesting with its start_char and max_chars = end_char - "
            "start_char. Fields nest: a container like `notes` spans its typed children. HEADINGS "
            "ARE THE UPSTREAM MARKER HEADINGS VERBATIM, and they describe where a field OPENS, not "
            "everything it contains — a field can run far past what its heading suggests, so judge "
            "a field by its extent and search it with `find` rather than trusting the label. Notes "
            "carry law, not only editorial history: 'Statutory Notes and Related Subsidiaries', "
            "'Findings', short-title and effective-date fields are enacted provisions; 'Codification', "
            "'Amendments' and 'References in Text' are editorial."
        ),
    }


def truncation_banner(start_char: int, end: int, total: int) -> str:
    """The banner line: window bounds, true total, and continuation offset."""
    return f"[WINDOW chars {start_char:,}–{end - 1:,} of {total:,} — truncated; continue with start_char={end}]"


# WO-31 B (R36): the sentence a truncated window's message carries between the size
# sentence and the continuation, contractual character for character. A paragraph end
# at full length inserts nothing. WO-32 (R37, O123/F22): the paragraph-end sentence
# leads with "not the end of the document" — six of nineteen gpt-oss rows had taken
# one clean-ended window, told only that no sentence was cut, as the whole document.
WINDOW_ENDS_AT_PARAGRAPH_SENTENCE = (
    "This window is {returned} of {total} chars and is not the end of the document; what is asked about may lie "
    "in a later window. It ends at a paragraph break, {short} chars before the {requested} asked for, so its last "
    "paragraph is whole; max_chars is an upper bound."
)
WINDOW_ENDS_INSIDE_PARAGRAPH_SENTENCE = (
    "The window ends inside a paragraph: its last sentence is incomplete. Do not complete it or describe what "
    "follows; the rest is in the next window."
)


def _window_end(text: str, start_char: int, max_chars: int) -> tuple[int, str]:
    """Where a window that stops short of the payload's end is ended, and at what
    (WO-31, R36): ``max_chars`` is an upper bound, and the first of four steps that
    applies decides. A paragraph break is two or more consecutive newlines in the
    text as served; a single newline is not one (in a public law it is a line wrap
    inside a sentence, O121b), and sentence punctuation is never a boundary (a
    period and a space is a citation more often than a sentence end, O121e).

    The caller guarantees ``start_char + max_chars < len(text)``. The end returned
    is in ``(start_char, start_char + max_chars]``: no window is lengthened or empty.
    """
    asked = start_char + max_chars
    # (1) As asked: the requested end already sits at a paragraph break — at the
    # start of the newline run, inside it, or just after it. Every `structure` field
    # ends there (O121d), so a field read by its own coordinates is returned whole.
    before, at = text[asked - 1], text[asked]
    if (
        (at == "\n" and text[asked + 1 : asked + 2] == "\n")
        or (before == "\n" and at == "\n")
        or (before == "\n" and asked >= 2 and text[asked - 2] == "\n")
    ):
        return asked, "paragraph"
    # (2) The last paragraph break inside the window, when the text up to and
    # including it is at least half of max_chars; the window ends just after the
    # blank line, so the next window opens on a paragraph's first character.
    last_break = text.rfind("\n\n", start_char, asked)
    if last_break != -1:
        break_end = last_break + 2
        if 2 * (break_end - start_char) >= max_chars:
            return break_end, "paragraph"
    # (3) The last whitespace inside the window — a paragraph longer than the window
    # (3,099 characters in 7 U.S.C. 2020, O121b) — so that no word is split.
    for i in range(asked - 1, start_char - 1, -1):
        if text[i].isspace():
            return i + 1, "word"
    # (4) As asked: the window holds no whitespace at all (the max_chars: 1 call).
    return asked, "character"


def window_text(text: str, start_char: int = 0, max_chars: int = 100_000) -> dict[str, Any]:
    """Return a window of text with explicit truncation markers (never silent).

    When the window is truncated, ``content`` contains only the payload window and
    ``banner`` carries the truncation disclosure separately. Thus ``returned_chars``
    always equals ``len(content)``, and ``total_chars``/``start_char``/
    ``next_start_char`` remain the coordinate system used by ``find`` and
    ``structure`` offsets.

    ``max_chars`` is an upper bound (WO-31): a truncated window is ended by
    :func:`_window_end`, carries ``requested_max_chars`` and ``ends_at``
    (``"paragraph"``, ``"word"`` or ``"character"``), and says in its message when
    it is shorter than asked or ends inside a paragraph.
    """
    if start_char < 0:
        raise ValueError(f"start_char must be >= 0, got {start_char}")
    if max_chars <= 0:
        raise ValueError(f"max_chars must be > 0, got {max_chars}")
    total = len(text)
    end = min(start_char + max_chars, total)
    truncated = end < total
    ends_at = None
    if truncated:
        end, ends_at = _window_end(text, start_char, max_chars)
    content = text[start_char:end]
    result: dict[str, Any] = {
        "total_chars": total,
        "start_char": start_char,
        "returned_chars": len(content),
        "truncated": truncated,
        "next_start_char": end if truncated else None,
        "content": content,
    }
    if truncated:
        # WO-31 B: what the window was asked for and what it ended at, on a truncated
        # window only, ahead of the payload.
        result = {k: v for k, v in result.items() if k != "content"}
        result["requested_max_chars"] = max_chars
        result["ends_at"] = ends_at
        result["content"] = content
        banner = truncation_banner(start_char, end, total)
        result["banner"] = banner
        if ends_at == "paragraph":
            short = max_chars - len(content)
            how = (
                WINDOW_ENDS_AT_PARAGRAPH_SENTENCE.format(
                    returned=len(content), total=total, short=short, requested=max_chars
                )
                + " "
                if short
                else ""
            )
        else:
            how = WINDOW_ENDS_INSIDE_PARAGRAPH_SENTENCE + " "
        result["message"] = (
            f"Payload is {total} chars; returned chars {start_char}-{end - 1}. {how}Continue with start_char={end}."
        )
    return result


PUBLIC_CONTENT_ROOT = "https://www.govinfo.gov/content/pkg"


def public_pdf_link(package_id: str | None, granule_id: str | None = None) -> str | None:
    """The keyless PDF URL on www.govinfo.gov's content path (WO-7, O53).

    ``download.pdfLink`` lives on api.govinfo.gov and answers 401 without the key
    (O53a), so the person the audience sentence addresses cannot open it. The content
    path is built from the identifiers the response already carries and nothing else:
    ``{root}/{package_id}/pdf/{package_id}.pdf`` for a package, ``{root}/{package_id}/
    pdf/{granule_id}.pdf`` for a granule — so it names the same granule the text came
    from, including granule_id lookups (R16). Measured 4/4 direct, 7/7 via the Link
    Service (O53). Never fetched to verify: no extra upstream call.
    """
    if not package_id:
        return None
    leaf = granule_id if granule_id else package_id
    return f"{PUBLIC_CONTENT_ROOT}/{package_id}/pdf/{leaf}.pdf"


def audience_sentence(public_pdf: str | None, details_link: str | None = None) -> str:
    """The WO-6 audience sentence (40-tools.md, "No silent truncation"; E17).

    O51c: consumers relayed the ``start_char`` continuation verbatim to a person with
    no tool access and never gave the PDF link the response already carried. The
    sentence says who each route is for, with the URL written inline — never a
    pointer to the ``provenance`` field, which one consumer relayed as-is.

    WO-7: the URL is the public content-path PDF (``public_pdf_link``), which opens
    without a key. If that could not be built, the upstream ``detailsLink`` stands in;
    if neither exists, the sentence says so rather than emitting an empty URL.
    """
    lead = "The start_char continuation is for the tool caller, not the person asking."
    if public_pdf:
        return f"{lead} A person who wants the whole document should be given the PDF link: {public_pdf}"
    if details_link:
        return (
            f"{lead} A person who wants the whole document should be given the document's "
            f"GovInfo details page, which links the PDF: {details_link}"
        )
    return (
        f"{lead} A person who wants the whole document would normally be given the PDF link, "
        "but no PDF link is available for this document."
    )


def add_audience_sentence(
    window: dict[str, Any], public_pdf: str | None, details_link: str | None = None
) -> dict[str, Any]:
    """Append the audience sentence to a truncated window's ``message`` (WO-6).

    The existing continuation sentence stays byte-for-byte first and the banner is
    untouched. A non-truncated window has no ``message`` and gains none.
    """
    if window.get("truncated"):
        window["message"] = f"{window['message']} {audience_sentence(public_pdf, details_link)}"
    return window


def occurrence_offsets(text: str, needle: str) -> list[int]:
    """The offsets of every match of `needle` in `text`, the one way this server
    matches text: literal substring, case-insensitive, non-overlapping. `find` and the
    subsection-strip count (WO-19) both go through here, so they agree by construction."""
    return [m.start() for m in re.finditer(re.escape(needle), text, re.IGNORECASE)]


# WO-33 (R39, Q35; O127): the `find` block's message when something was found, contractual
# character for character. The first two sentences are the WO-32 text; the three that
# follow say what a snippet is — at E45, 8 of 99 gpt-oss rows quoted a find snippet as
# the operative language, 6 altering it where the mid-word cut joined one subsection's
# tail to the next one's opening. The capped sentence is appended after, as before.
# WO-41 (R51a; O153e): the second sentence sends the reader to the occurrence's
# paragraph_start — a window at the match's own offset began mid-sentence, after the
# dates a row needed.
FIND_FOUND_MESSAGE = (
    "{total} occurrence(s) of {needle!r} in the full {total_chars}-char payload. Offsets share the coordinate "
    "system of total_chars/start_char. To read an occurrence in context, re-request with start_char set to its "
    "paragraph_start, which is where the paragraph containing it begins; a window that starts at the occurrence's "
    "own start_char begins at the match and leaves out whatever comes before it in the same sentence. Each "
    "snippet is limited context around a match, cut mid-word at both ends, for choosing where to read; it is not "
    "the text. Do not quote a snippet, and do not reconstruct or infer what surrounds it without retrieving it. "
    'When find identifies the requested material, treat that as "found where to read", not "finished reading".'
)


def paragraph_start(text: str, offset: int) -> int:
    """The offset of the first character of the paragraph containing `offset`: the
    character after the last paragraph break (two or more consecutive newlines, the
    window contract's break) wholly before it, or 0 when none precedes it. Never
    greater than `offset`."""
    i = text.rfind("\n\n", 0, offset)
    if i == -1:
        return 0
    j = i + 2
    while j < offset and text[j] == "\n":
        j += 1
    return j


def _occurrence(text: str, offset: int, needle_len: int, context: int) -> dict[str, Any]:
    """One `{start_char, paragraph_start, snippet}` entry: `find`'s snippet rule, context
    taken from the whole payload around the match and marked with an ellipsis where it is
    cut; `paragraph_start` per WO-41 (R51a)."""
    lo = max(0, offset - context)
    hi = min(len(text), offset + needle_len + context)
    snippet = re.sub(r"\s+", " ", text[lo:hi]).strip()
    return {
        "start_char": offset,
        "paragraph_start": paragraph_start(text, offset),
        "snippet": ("…" if lo > 0 else "") + snippet + ("…" if hi < len(text) else ""),
    }


def find_occurrences_in_extent(
    text: str,
    needle: str,
    spans: list[tuple[int, int]],
    extent: str,
    max_occurrences: int = FIND_MAX_OCCURRENCES,
    context: int = FIND_SNIPPET_CONTEXT,
) -> dict[str, Any]:
    """The block `find` would return for `needle`, searched only inside the given
    extents of the payload (WO-38 `last_component_occurrences`): `find`'s matching,
    cap and snippet rule, offsets in the payload's own coordinates, and no message."""
    pattern = re.compile(re.escape(needle), re.IGNORECASE)
    matches = [m.start() for start, end in spans for m in pattern.finditer(text, start, end)]
    shown = matches[:max_occurrences]
    return {
        "needle": needle,
        "case_sensitive": False,
        "match_kind": "literal substring, non-overlapping",
        "searched_extent": extent,
        "searched_chars": sum(end - start for start, end in spans),
        "total_occurrences": len(matches),
        "occurrences_shown": len(shown),
        "capped": len(shown) < len(matches),
        "occurrences": [_occurrence(text, offset, len(needle), context) for offset in shown],
    }


def find_occurrences(
    text: str,
    needle: str,
    max_occurrences: int = FIND_MAX_OCCURRENCES,
    context: int = FIND_SNIPPET_CONTEXT,
) -> dict[str, Any]:
    """Locate a case-insensitive literal substring in the full payload (R12a).

    Offsets are in the same coordinate system as ``start_char``/``total_chars``, so a
    hit feeds straight back into the window. The list is capped but the count is the
    true total, stated with the cap — the disambiguation-totals rule. Zero matches is
    an explicit success outcome, never silence.
    """
    matches = occurrence_offsets(text, needle)
    shown = matches[:max_occurrences]
    occurrences = [_occurrence(text, offset, len(needle), context) for offset in shown]
    capped = len(shown) < len(matches)
    if not matches:
        message = (
            f"Zero occurrences of {needle!r} in the full {len(text)}-char payload. The search "
            "succeeded — this is 'found nothing', not a failure. Note the payload is the plain "
            "text of this document only; try a shorter or differently spelled substring."
        )
    else:
        message = FIND_FOUND_MESSAGE.format(total=len(matches), needle=needle, total_chars=len(text))
        if capped:
            message += f" The occurrence list is capped: showing {len(shown)} of {len(matches)}."
    return {
        "needle": needle,
        "case_sensitive": False,
        "match_kind": "literal substring, non-overlapping",
        "searched_chars": len(text),
        "total_occurrences": len(matches),
        "occurrences_shown": len(shown),
        "capped": capped,
        "occurrences": occurrences,
        "message": message,
    }
