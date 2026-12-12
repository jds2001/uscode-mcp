"""WO-41 (R51a; O153e, O154e): each `find` occurrence says where its paragraph begins
(40-tools.md, "Locating content in large payloads", "Each occurrence says where its
paragraph begins").

`paragraph_start` is the offset of the character after the last paragraph break (two or
more consecutive newlines) before the match, or the payload's first offset; it is on every
occurrence in both text tools and on `normalization.last_component_occurrences`."""

import random

import fx
import httpx
import pytest
from test_compound_designator import PATH_PASSES
from test_tools_plaw import plaw_handler
from test_tools_uscode import fielded_section, section_handler

from uscode_mcp import tools
from uscode_mcp.htmltext import find_occurrences, find_occurrences_in_extent, paragraph_start

ZERO = (
    "Zero occurrences of '{n}' in the full {c}-char payload. The search succeeded — this is 'found nothing', not a "
    "failure. Note the payload is the plain text of this document only; try a shorter or differently spelled "
    "substring."
)


def occ(text, needle):
    return find_occurrences(text, needle)["occurrences"]


class TestTheRule:
    def test_a_match_in_the_first_paragraph_starts_at_the_payload_start(self):
        text = "Heading line\nfirst paragraph with the NEEDLE in it\n\nsecond paragraph"
        (o,) = occ(text, "needle")
        assert o["paragraph_start"] == 0

    def test_a_match_that_opens_its_paragraph_is_its_own_start(self):
        text = "first paragraph\n\nNEEDLE opens the second\n\nthird"
        (o,) = occ(text, "needle")
        assert o["paragraph_start"] == o["start_char"] == text.index("NEEDLE")

    def test_a_match_mid_paragraph_points_at_the_paragraph_opening(self):
        text = "first paragraph\n\n(2) Report.—Not later than September 30, 2006, the Working Group shall report.\n\nx"
        (o,) = occ(text, "working group")
        assert o["paragraph_start"] == text.index("(2) Report")
        assert text[o["paragraph_start"] :].startswith("(2) Report.—Not later than September 30, 2006")

    def test_a_break_of_three_newlines_is_one_break(self):
        text = "first\n\n\nsecond paragraph holds the NEEDLE"
        (o,) = occ(text, "needle")
        assert o["paragraph_start"] == text.index("second")

    def test_a_break_of_many_newlines_is_one_break(self):
        text = "a\n\n\n\n\n\nb NEEDLE"
        assert paragraph_start(text, text.index("NEEDLE")) == text.index("b NEEDLE")

    def test_single_newlines_are_line_wraps_not_breaks(self):
        text = "para one\n\nline one\nline two\nline three with the NEEDLE"
        (o,) = occ(text, "needle")
        assert o["paragraph_start"] == text.index("line one")

    def test_whitespace_between_newlines_is_not_a_break(self):
        text = "line one\n \nline two NEEDLE"
        assert paragraph_start(text, text.index("NEEDLE")) == 0

    def test_a_break_right_before_the_match(self):
        text = "x\n\nNEEDLE"
        assert paragraph_start(text, 3) == 3

    def test_match_at_offset_zero(self):
        assert occ("NEEDLE then text", "needle")[0]["paragraph_start"] == 0

    def test_never_greater_than_start_char_on_random_payloads(self):
        rng = random.Random(41)
        for _ in range(300):
            text = "".join(rng.choice("ab \n\n\nN") for _ in range(rng.randint(1, 200)))
            for o in occ(text, "n"):
                ps = o["paragraph_start"]
                assert 0 <= ps <= o["start_char"]
                assert "\n\n" not in text[ps : o["start_char"]]
                assert ps == 0 or text[ps - 2 : ps] == "\n\n"

    def test_present_on_every_occurrence_when_capped(self):
        text = "\n\n".join(f"para {i} has a needle" for i in range(80))
        r = find_occurrences(text, "needle")
        assert r["capped"] is True and len(r["occurrences"]) == 50
        for o in r["occurrences"]:
            assert list(o) == ["start_char", "paragraph_start", "snippet"]
            assert text[o["paragraph_start"] :].startswith("para ")

    def test_snippet_and_start_char_are_unchanged(self):
        text = "lead in words\nbefore the NEEDLE and after it\ntrailing words"
        (o,) = find_occurrences(text, "needle", context=10)["occurrences"]
        assert o["start_char"] == 25 and o["snippet"] == "…efore the NEEDLE and after…"

    def test_zero_occurrences_carry_no_occurrences_and_the_zero_wording(self):
        r = find_occurrences("alpha\n\nbeta", "gamma")
        assert r["occurrences"] == [] and r["total_occurrences"] == 0
        assert r["message"] == ZERO.format(n="gamma", c=11)

    def test_the_extent_block_carries_it_on_the_same_rule(self):
        text = "head\n\n(f) Definitions.\n\n(8) Excepted funds.\n\nnotes (8)"
        block = find_occurrences_in_extent(text, "(8)", [(0, text.index("notes"))], "statute")
        (o,) = block["occurrences"]
        assert o["paragraph_start"] == o["start_char"] == text.index("(8) Excepted")


class TestBothTools:
    async def test_get_us_code_section(self, make_client):
        statute = "<p>(a) In general.</p><p>(1) The Working Group shall report.</p>"
        html = fielded_section(statute, "<p>x</p>")
        out = await tools.get_us_code_section(
            make_client(section_handler(fx.search_response([fx.usc_hit()]), htm_text=html)),
            citation="17 U.S.C. 107",
            find="working group",
            max_chars=1,
        )
        text_out = await tools.get_us_code_section(
            make_client(section_handler(fx.search_response([fx.usc_hit()]), htm_text=html)),
            citation="17 U.S.C. 107",
        )
        text = text_out["text"]["content"]
        (o,) = out["find"]["occurrences"]
        assert o["paragraph_start"] < o["start_char"]
        assert text[o["paragraph_start"] :].startswith("(1) The Working Group")
        assert (
            "To read an occurrence in context, re-request with start_char set to its paragraph_start"
            in (out["find"]["message"])
        )

    async def test_a_window_at_paragraph_start_opens_on_the_paragraph(self, make_client):
        statute = "<p>(a) In general.</p><p>(2) Report.—Not later than September 30, 2006, the Working Group.</p>"
        client = make_client(
            section_handler(fx.search_response([fx.usc_hit()]), htm_text=fielded_section(statute, "<p>x</p>"))
        )
        found = await tools.get_us_code_section(client, citation="17 U.S.C. 107", find="Working Group", max_chars=1)
        ps = found["find"]["occurrences"][0]["paragraph_start"]
        window = await tools.get_us_code_section(client, citation="17 U.S.C. 107", start_char=ps, max_chars=200)
        assert window["text"]["content"].startswith("(2) Report.—Not later than September 30, 2006")

    async def test_get_public_law_line_wraps_are_not_breaks(self, make_client):
        htm = (
            "<html><body><pre>\n    SEC. 2. BROADBAND.\n\n    (a) In General.--The Secretary\nshall make "
            "broadband grants\nfrom the fund.\n</pre></body></html>"
        )
        client = make_client(plaw_handler(htm=htm))
        out = await tools.get_public_law(client, congress=118, law_number=31, find="broadband grants")
        content = out["text"]["content"]
        (o,) = out["find"]["occurrences"]
        assert content[o["paragraph_start"] :].startswith("    (a) In General.--The Secretary\nshall make")
        assert "\n\n" not in content[o["paragraph_start"] : o["start_char"]]
        assert (
            content[o["start_char"] - 1] == " " and content[o["paragraph_start"] - 2 : o["paragraph_start"]] == "\n\n"
        )

    async def test_last_component_occurrences_carries_it(self, make_client):
        statute = "<p>(a) In general.</p><p>(8) Eight under a.</p><p>(f) Definitions.</p><p>(8) Excepted funds.</p>"
        out = await tools.get_us_code_section(
            make_client(
                section_handler(fx.search_response([fx.usc_hit()]), htm_text=fielded_section(statute, "<p>x</p>"))
            ),
            citation="17 U.S.C. 107(f)(8)",
        )
        n = out["normalization"]
        c = "17 U.S.C. 107"
        assert n["messages"] == [
            PATH_PASSES.format(
                d="(f)(8)", c=c, counts="'(f)' 1 time, '(8)' 2 times", last="(8)", first="(f)", prefix="(f)"
            )
        ]
        for o in n["last_component_occurrences"]["occurrences"]:
            assert o["paragraph_start"] == o["start_char"]  # each "(8)" opens its paragraph

    @pytest.mark.parametrize("status", [500, 503])
    async def test_a_failed_text_fetch_is_its_own_outcome(self, make_client, status):
        def handler(request):
            if request.url.path == "/search":
                return fx.json_response(fx.search_response([fx.usc_hit()]))
            return httpx.Response(status, text="upstream broke")

        out = await tools.get_us_code_section(make_client(handler), citation="17 U.S.C. 107", find="needle")
        assert out["outcome"] not in ("success", "not_found")
        assert "paragraph_start" not in repr(out)

    async def test_a_failed_public_law_fetch_is_its_own_outcome(self, make_client):
        def handler(request):
            if request.url.path == "/search":
                return fx.json_response(fx.search_response([fx.plaw_hit()]))
            if request.url.path.endswith("/summary"):
                return fx.json_response(fx.plaw_summary())
            return httpx.Response(502, text="bad gateway")

        out = await tools.get_public_law(make_client(handler), congress=118, law_number=31, find="needle")
        assert out["outcome"] not in ("success", "not_found")
        assert "paragraph_start" not in repr(out)
