"""WO-38 (R46; F30, F31, F32): after the check passes, the server hands over the search
(40-tools.md, "After the check passes, the server hands over the search").

(1) `normalization.last_component_occurrences` beside a path's check-passes message
and nowhere else; (2) the redrafted check-passes strings (pinned in
test_compound_designator.py); (3) the zero-on-a-run sentence on `find` in
get_us_code_section only; (4) the single-designator nonzero string (pinned in
test_tools_uscode.py). Literals are spelled out, never imported from the server."""

import fx
import httpx
import pytest
from test_compound_designator import FAILS, MIXED_PASSES, NOT_CHECKED, PATH_PASSES, REASON_ABSENT
from test_tools_uscode import SUBSECTION_NONZERO, fielded_section, section_handler

from uscode_mcp import tools

C = "17 U.S.C. 107"
F8_STATUTE = (
    "<p>(a) In general.</p><p>(1) One.</p><p>(8) Eight under a.</p>"
    "<p>(f) Definitions.</p><p>(7) Seven.</p><p>(8) Excepted investment funds.</p>"
)
FIND_ZERO_SENTENCE = (
    " A zero for '{run}' does not mean the provision is absent: the Code prints each level of a designator at the "
    "paragraph it opens, not as one run. Search for '{last}' alone and choose the occurrence that opens a paragraph "
    "inside {prefix}."
)
BLOCK_KEYS = [
    "needle",
    "case_sensitive",
    "match_kind",
    "searched_extent",
    "searched_chars",
    "total_occurrences",
    "occurrences_shown",
    "capped",
    "occurrences",
]


async def get(make_client, html, citation, **kwargs):
    client = make_client(section_handler(fx.search_response([fx.usc_hit()]), htm_text=html))
    out = await tools.get_us_code_section(client, citation=citation, **kwargs)
    assert out["outcome"] == "success"
    return out


def statute_extent(text, html_out):
    (field,) = [f for f in html_out["structure"]["fields"] if f["field"] == "statute"]
    return field["start_char"], field["end_char"]


class TestTheBlock:
    async def test_two_level_path(self, make_client):
        out = await get(make_client, fielded_section(F8_STATUTE, "<p>(8) in notes.</p>"), f"{C}(f)(8)")
        n = out["normalization"]
        assert n["messages"] == [
            PATH_PASSES.format(
                d="(f)(8)", c=C, counts="'(f)' 1 time, '(8)' 2 times", last="(8)", first="(f)", prefix="(f)"
            )
        ]
        block = n["last_component_occurrences"]
        assert list(block) == BLOCK_KEYS
        assert "message" not in block
        assert block["needle"] == "(8)" and block["case_sensitive"] is False
        assert block["match_kind"] == "literal substring, non-overlapping"
        assert block["searched_extent"] == "statute"
        # Notes are outside the extent: two, not three.
        assert block["total_occurrences"] == 2 and block["occurrences_shown"] == 2 and block["capped"] is False

    async def test_three_level_path_fills_prefix(self, make_client):
        statute = "<p>(a) Rules.</p><p>(4) Fees.</p><p>(A) Schedule.</p><p>(B) Waiver.</p>"
        out = await get(make_client, fielded_section(statute, "<p>x</p>"), f"{C}(a)(4)(A)")
        n = out["normalization"]
        assert n["messages"] == [
            PATH_PASSES.format(
                d="(a)(4)(A)",
                c=C,
                counts="'(a)' 2 times, '(4)' 1 time, '(A)' 2 times",
                last="(A)",
                first="(a)",
                prefix="(a)(4)",
            )
        ]
        # Case-insensitive, as find matches: "(A)" lists "(a)" too.
        assert n["last_component_occurrences"]["needle"] == "(A)"
        assert n["last_component_occurrences"]["total_occurrences"] == 2

    async def test_total_equals_the_count_the_message_states(self, make_client):
        statute = F8_STATUTE + "<p>(g) See (8) and (8) again.</p>"
        out = await get(make_client, fielded_section(statute, "<p>x</p>"), f"{C}(f)(8)")
        n = out["normalization"]
        assert "'(8)' 4 times" in n["messages"][0]
        assert n["last_component_occurrences"]["total_occurrences"] == 4

    async def test_offsets_are_payload_coordinates_and_snippets_follow_find(self, make_client):
        html = fielded_section(F8_STATUTE, "<p>(8) in notes.</p>")
        out = await get(make_client, html, f"{C}(f)(8)", find="(8)")
        text = out["text"]["content"]
        start, end = statute_extent(text, out)
        assert start > 0  # the heading precedes the statute
        block = out["normalization"]["last_component_occurrences"]
        assert block["searched_chars"] == end - start
        for occ in block["occurrences"]:
            assert start <= occ["start_char"] < end
            assert text[occ["start_char"] : occ["start_char"] + 3].lower() == "(8)"
        # Exactly find's own entries for the occurrences inside the extent.
        in_extent = [o for o in out["find"]["occurrences"] if start <= o["start_char"] < end]
        assert block["occurrences"] == in_extent
        assert out["find"]["total_occurrences"] == 3

    async def test_capped_with_the_true_total(self, make_client):
        statute = "<p>(f) Definitions.</p>" + "".join(f"<p>(8) item {i}.</p>" for i in range(60))
        out = await get(make_client, fielded_section(statute, "<p>x</p>"), f"{C}(f)(8)")
        block = out["normalization"]["last_component_occurrences"]
        assert block["total_occurrences"] == 60
        assert block["occurrences_shown"] == 50 and len(block["occurrences"]) == 50
        assert block["capped"] is True

    async def test_present_on_a_reading_call(self, make_client):
        out = await get(make_client, fielded_section(F8_STATUTE, "<p>x</p>"), f"{C}(f)(8)", start_char=40, max_chars=10)
        assert out["structure"]["omitted"] is True
        block = out["normalization"]["last_component_occurrences"]
        assert block["total_occurrences"] == 2
        assert out["text"]["start_char"] == 40

    async def test_present_with_the_run_sentence(self, make_client):
        statute = F8_STATUTE + "<p>(g) As in subsection (f)(8).</p>"
        out = await get(make_client, fielded_section(statute, "<p>x</p>"), f"{C}(f)(8)")
        n = out["normalization"]
        assert n["messages"][0].endswith(
            " '(f)(8)' also occurs 1 time as one run, which may be the provision's own label or a cross-reference "
            "to it."
        )
        assert n["last_component_occurrences"]["total_occurrences"] == 3


class TestTheBlockIsAbsent:
    async def test_single_designator(self, make_client):
        out = await get(make_client, fielded_section("<p>(a) A.</p><p>(b) B.</p>", "<p>x</p>"), f"{C}(b)")
        assert "last_component_occurrences" not in out["normalization"]

    async def test_mixed_suffix(self, make_client):
        statute = "<p>(a) A.</p><p>(1) One.</p><p>(3) Three.</p>"
        out = await get(make_client, fielded_section(statute, "<p>x</p>"), f"{C}(a)(1)-(3)")
        assert out["normalization"]["messages"] == [
            MIXED_PASSES.format(d="(a)(1)-(3)", c=C, counts="'(a)' 1 time, '(1)' 1 time, '(3)' 1 time")
        ]
        assert "last_component_occurrences" not in out["normalization"]

    async def test_failed_check(self, make_client):
        out = await get(make_client, fielded_section("<p>(b) B.</p><p>(8) Eight.</p>", "<p>x</p>"), f"{C}(f)(8)")
        assert out["normalization"]["messages"] == [
            FAILS.format(d="(f)(8)", c=C, comp="(f)", reason=REASON_ABSENT.format(comp="(f)", c=C))
        ]
        assert "last_component_occurrences" not in out["normalization"]

    async def test_unlocated_extent(self, make_client):
        out = await get(make_client, fx.SECTION_HTML, f"{C}(f)(8)")
        assert out["normalization"]["messages"] == [NOT_CHECKED.format(d="(f)(8)", c=C, first="(f)")]
        assert "last_component_occurrences" not in out["normalization"]

    async def test_no_strip(self, make_client):
        out = await get(make_client, fielded_section(F8_STATUTE, "<p>x</p>"), C)
        assert "last_component_occurrences" not in out["normalization"]

    @pytest.mark.parametrize("status", [500, 503])
    async def test_failed_text_fetch_has_no_block_and_no_count(self, make_client, status):
        def handler(request):
            if request.url.path == "/search":
                return fx.json_response(fx.search_response([fx.usc_hit()]))
            return httpx.Response(status, text="upstream broke")

        out = await tools.get_us_code_section(make_client(handler), citation=f"{C}(f)(8)")
        assert out["outcome"] not in ("success", "not_found")
        served = repr(out)
        assert "last_component_occurrences" not in served
        assert "occurs" not in served and "was not determined" not in served


class TestFindZeroOnARun:
    async def _find(self, make_client, needle, statute=F8_STATUTE):
        out = await get(make_client, fielded_section(statute, "<p>x</p>"), C, find=needle)
        return out["find"]

    async def test_zero_on_a_bare_run(self, make_client):
        block = await self._find(make_client, "(f)(8)")
        assert block["total_occurrences"] == 0
        assert block["message"] == (
            f"Zero occurrences of '(f)(8)' in the full {block['searched_chars']}-char payload. The search succeeded — "
            "this is 'found nothing', not a failure. Note the payload is the plain text of this document only; try a "
            "shorter or differently spelled substring."
            + FIND_ZERO_SENTENCE.format(run="(f)(8)", last="(8)", prefix="(f)")
        )

    async def test_zero_on_a_run_with_text_around_it(self, make_client):
        block = await self._find(make_client, "13104(f)(8)")
        assert block["message"].endswith(FIND_ZERO_SENTENCE.format(run="(f)(8)", last="(8)", prefix="(f)"))

    async def test_three_group_run_and_the_first_maximal_run_is_used(self, make_client):
        block = await self._find(make_client, "(a)(4)(A) or (b)(2)")
        assert block["message"].endswith(FIND_ZERO_SENTENCE.format(run="(a)(4)(A)", last="(A)", prefix="(a)(4)"))

    async def test_nothing_appended_on_a_nonzero_count(self, make_client):
        block = await self._find(make_client, "(f)(8)", statute=F8_STATUTE + "<p>See (f)(8).</p>")
        assert block["total_occurrences"] == 1
        assert "A zero for" not in block["message"]

    @pytest.mark.parametrize("needle", ["(z)", "(f) (8)", "f)(8", "nowhere"])
    async def test_nothing_appended_without_two_adjacent_groups(self, make_client, needle):
        block = await self._find(make_client, needle)
        assert block["total_occurrences"] == 0
        assert "A zero for" not in block["message"]

    async def test_nothing_appended_in_get_public_law(self, make_client):
        def handler(request):
            if request.url.path == "/search":
                return fx.json_response(fx.search_response([fx.plaw_hit()]))
            if request.url.path.endswith("/summary"):
                return fx.json_response(fx.plaw_summary())
            return httpx.Response(200, text=fx.PLAW_HTML)

        out = await tools.get_public_law(make_client(handler), congress=118, law_number=31, find="(f)(8)")
        assert out["find"]["total_occurrences"] == 0
        assert "A zero for" not in out["find"]["message"]


class TestSingleNonzero:
    async def test_one_time(self, make_client):
        out = await get(make_client, fielded_section("<p>(a) A.</p><p>(b) B.</p>", "<p>x</p>"), f"{C}(b)")
        assert out["normalization"]["messages"] == [SUBSECTION_NONZERO.format(d="(b)", c=C, n=1, times="time")]

    async def test_two_times(self, make_client):
        out = await get(make_client, fielded_section("<p>(a) A.</p><p>(b) B. (B) b.</p>", "<p>x</p>"), f"{C}(b)")
        assert out["normalization"]["messages"] == [SUBSECTION_NONZERO.format(d="(b)", c=C, n=2, times="times")]


class TestSingleNonzeroDeterminesNothing:
    """WO-42 (40-tools.md part (4a), O157): on 17 U.S.C. 108(b), which exists, WO-38's string
    led 3 of 10 gpt-oss rows to deny it. The redraft opens with 'was not determined'."""

    STATUTE = "<p>(a) Rights.</p><p>(b) The rights of reproduction under this section, see subsection (b).</p>"

    async def test_an_existing_subsection_gets_the_redrafted_string(self, make_client):
        out = await get(make_client, fielded_section(self.STATUTE, "<p>x</p>"), "17 U.S.C. 108(b)")
        (message,) = out["normalization"]["messages"]
        assert message == SUBSECTION_NONZERO.format(d="(b)", c="17 U.S.C. 108", n=2, times="times")
        assert "Whether 17 U.S.C. 108 has a subsection (b) was not determined" in message
        assert "it did not check" in message
        assert "last_component_occurrences" not in out["normalization"]

    async def test_wo38_conclusion_clause_is_gone(self, make_client):
        out = await get(make_client, fielded_section(self.STATUTE, "<p>x</p>"), "17 U.S.C. 108(b)")
        message = out["normalization"]["messages"][0]
        for gone in ("has no subsection (b): tell the person asking so", "If none does", "counting cross-references"):
            assert gone not in message

    async def test_zero_and_not_located_beside_it_are_unchanged(self, make_client):
        from test_tools_uscode import SUBSECTION_NOT_CHECKED, SUBSECTION_ZERO, SUBSECTION_ZERO_NO_NOTES

        zero = await get(make_client, fielded_section(self.STATUTE, "<p>x</p>"), "17 U.S.C. 108(z)")
        assert zero["normalization"]["messages"] == [
            SUBSECTION_ZERO.format(d="(z)", c="17 U.S.C. 108", notes=SUBSECTION_ZERO_NO_NOTES)
        ]
        unlocated = await get(make_client, fx.SECTION_HTML, "17 U.S.C. 108(b)")
        assert unlocated["normalization"]["messages"] == [SUBSECTION_NOT_CHECKED.format(d="(b)", c="17 U.S.C. 108")]
