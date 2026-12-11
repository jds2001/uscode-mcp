"""WO-35 (F25): a compound designator is checked level by level, and is never said not
to exist because it is not printed as one run (40-tools.md, "A compound designator is
checked level by level").

The three strings are spelled out here as literals, never imported from the server, so
a drift in the served text fails a test. The statute fixtures put each level's label
at the paragraph it opens — "(f)" and later "(8)" — which is how the Code prints them
and why the WO-19 one-literal count said "(f)(8)" does not exist (O134a)."""

import json

import fx
import httpx
import pytest
from test_tools_uscode import (
    SUBSECTION_NONZERO,
    SUBSECTION_ZERO,
    SUBSECTION_ZERO_NO_NOTES,
    SUBSECTION_ZERO_NOTES,
    fielded_section,
    section_handler,
)

from uscode_mcp import tools

FAILS = (
    "Subsection suffix '{d}' was stripped and the whole containing section {c} is returned. The Code prints each "
    "level of a designator at the paragraph it opens, a subdivision after the one that contains it, and {reason} — "
    "so {c}{d} does not exist as cited in this edition. Tell the person asking that, name the part that is missing "
    "('{comp}'), and say what the section does contain. A request for a provision that does not exist is answered "
    "by saying so, not by quoting the nearest label. What follows is for the tool caller, not the person asking: "
    "structure lists the section's fields and find locates text within the returned payload."
)
REASON_ABSENT = "'{comp}' occurs 0 times in the statute text of {c}"
REASON_CHAIN = "no '{comp}' follows '{prefix}' anywhere in the statute text of {c}"
# WO-38 (2): the check-passes strings redrafted around last_component_occurrences.
PATH_PASSES = (
    "Subsection suffix '{d}' was stripped and the whole containing section {c} is returned. Whether {c}{d} exists "
    "was not determined, and nothing here says it does not: the Code prints each level of a designator at the "
    "paragraph it opens, not as one run, and each part of '{d}' occurs in the statute text ({counts}). Do not tell "
    "the person asking that it does not exist unless you have read the section and it is not there. What follows "
    "is for the tool caller, not the person asking: last_component_occurrences lists where '{last}' occurs in the "
    "statute text, each with its offset and a snippet. At most one of them is {c}{d} — the '{last}' that opens a "
    "paragraph inside {prefix}. A '{last}' under any other subdivision is a different provision: do not give it as "
    "{c}{d}, even when it is the only '{last}' in the window returned with this message, which may end before "
    "{prefix} does. An occurrence inside a sentence is a cross-reference. Re-request with start_char set to the "
    "offset of the occurrence you choose and read the provision there before answering. If the snippets do not "
    "show which occurrence is inside {prefix}, use find with '{first}' to see where {prefix} opens."
)
MIXED_PASSES = (
    "Subsection suffix '{d}' was stripped and the whole containing section {c} is returned. Whether {c}{d} exists "
    "was not determined, and nothing here says it does not: the Code prints each level of a designator at the "
    "paragraph it opens, not as one run, and each part of '{d}' occurs in the statute text ({counts}). Do not tell "
    "the person asking that it does not exist unless you have read the section and it is not there. What follows "
    "is for the tool caller, not the person asking: use find with each part to see where it occurs. A provision "
    "opens a paragraph with its label, inside the subdivision that contains it; a paragraph labelled the same under "
    "another subdivision is a different provision, and an occurrence inside a sentence is a cross-reference. The "
    "window returned with this message may end before the provisions cited do."
)
RUN = " '{d}' also occurs {n} {times} as one run, which may be the provision's own label or a cross-reference to it."
NOT_CHECKED = (
    "Subsection suffix '{d}' was stripped and the whole containing section {c} is returned; whether the section "
    "has {d} was not checked. What follows is for the tool caller, not the person asking: the Code prints each "
    "level of a designator at the paragraph it opens, so use find with '{first}' to locate the paragraph that "
    "opens with it and read on from there."
)

C = "17 U.S.C. 107"


def f8_passes(counts):
    return PATH_PASSES.format(d="(f)(8)", c=C, counts=counts, last="(8)", first="(f)", prefix="(f)")


# (f) opens a subsection; (8) opens a paragraph after it. "(f)(8)" as a run appears nowhere.
F8_STATUTE = "<p>(a) In general. (1) One. (2) Two.</p><p>(f) Definitions.</p><p>(7) Seven.</p><p>(8) Eight.</p>"


async def strip(make_client, html, designator, **kwargs):
    client = make_client(section_handler(fx.search_response([fx.usc_hit()]), htm_text=html))
    out = await tools.get_us_code_section(client, citation=f"{C}{designator}", **kwargs)
    assert out["outcome"] == "success"
    assert out["normalization"]["stripped_subsection"] == designator
    return out


def messages(out):
    return out["normalization"]["messages"]


class TestPathPasses:
    async def test_the_field_case_is_no_longer_said_not_to_exist(self, make_client):
        # S34 / O134a: "(f)" and "(8)" open different paragraphs; the WO-19 literal count
        # was 0 and served "does not exist in this edition".
        out = await strip(make_client, fielded_section(F8_STATUTE, "<p>(f)(8) in notes.</p>"), "(f)(8)")
        assert messages(out) == [f8_passes("'(f)' 1 time, '(8)' 1 time")]
        assert "does not exist" not in " ".join(messages(out)).replace("that it does not exist unless", "")

    async def test_time_and_times(self, make_client):
        statute = "<p>(f) One.</p><p>(8) A.</p><p>(F) again, (8) again, see (8).</p>"
        out = await strip(make_client, fielded_section(statute, "<p>x</p>"), "(f)(8)")
        assert messages(out) == [f8_passes("'(f)' 2 times, '(8)' 3 times")]

    async def test_three_level_path(self, make_client):
        statute = "<p>(a) Rules.</p><p>(4) Fees.</p><p>(A) Schedule.</p><p>(B) Waiver.</p>"
        out = await strip(make_client, fielded_section(statute, "<p>x</p>"), "(a)(4)(A)")
        assert messages(out) == [
            PATH_PASSES.format(
                d="(a)(4)(A)",
                c=C,
                # '(a)' and '(A)' match each other, as find matches; both are listed.
                counts="'(a)' 2 times, '(4)' 1 time, '(A)' 2 times",
                last="(A)",
                first="(a)",
                prefix="(a)(4)",
            )
        ]

    async def test_run_sentence_when_the_whole_path_occurs_as_one_run(self, make_client):
        statute = F8_STATUTE + "<p>(g) As defined in subsection (f)(8), and see (F)(8).</p>"
        out = await strip(make_client, fielded_section(statute, "<p>x</p>"), "(f)(8)")
        assert messages(out) == [f8_passes("'(f)' 3 times, '(8)' 3 times") + RUN.format(d="(f)(8)", n=2, times="times")]

    async def test_run_sentence_says_one_time_for_a_single_run(self, make_client):
        # WO-36 (O141e): "1 time", not "1 times"; every other string unchanged.
        statute = F8_STATUTE + "<p>(g) As defined in subsection (f)(8).</p>"
        out = await strip(make_client, fielded_section(statute, "<p>x</p>"), "(f)(8)")
        assert messages(out) == [f8_passes("'(f)' 2 times, '(8)' 2 times") + RUN.format(d="(f)(8)", n=1, times="time")]
        assert messages(out)[0].endswith(
            " '(f)(8)' also occurs 1 time as one run, which may be the provision's own label or a cross-reference "
            "to it."
        )

    async def test_a_run_only_in_the_notes_adds_no_run_sentence(self, make_client):
        out = await strip(make_client, fielded_section(F8_STATUTE, "<p>See (f)(8).</p>"), "(f)(8)")
        assert "also occurs" not in messages(out)[0]

    async def test_the_check_passes_on_a_cross_reference_and_claims_nothing(self, make_client):
        # O134d: the chain can complete on "13103(f)" and an unrelated "(8)" — it still
        # passes, and the passing string says existence was not determined.
        statute = "<p>(a) As in section 13103(f) of this title.</p><p>(8) Unrelated.</p>"
        out = await strip(make_client, fielded_section(statute, "<p>x</p>"), "(f)(8)")
        assert "was not determined" in messages(out)[0]


class TestPathFails:
    async def test_a_component_absent_everywhere(self, make_client):
        # 17 U.S.C. 107(a)(1) (E50): the section has no "(a)".
        statute = "<p>Notwithstanding sections 106 and 106A, fair use (1) of a work (2) is not an infringement.</p>"
        out = await strip(make_client, fielded_section(statute, "<p>(a) in notes.</p>"), "(a)(1)")
        assert messages(out) == [
            FAILS.format(d="(a)(1)", c=C, comp="(a)", reason=REASON_ABSENT.format(comp="(a)", c=C))
        ]

    async def test_the_first_absent_component_in_suffix_order_is_named(self, make_client):
        statute = "<p>(b) Only b. (2) Only two.</p>"
        out = await strip(make_client, fielded_section(statute, "<p>x</p>"), "(z)(2)(q)")
        assert messages(out) == [
            FAILS.format(d="(z)(2)(q)", c=C, comp="(z)", reason=REASON_ABSENT.format(comp="(z)", c=C))
        ]

    async def test_every_component_present_and_the_chain_broken(self, make_client):
        # The measured § 13104(f)(9) shape: "(9)" occurs, but only before the first "(f)".
        statute = "<p>(e) Earlier.</p><p>(9) Nine, before f.</p><p>(f) Definitions.</p><p>(8) Eight.</p>"
        out = await strip(make_client, fielded_section(statute, "<p>(f)(9) in notes.</p>"), "(f)(9)")
        assert messages(out) == [
            FAILS.format(d="(f)(9)", c=C, comp="(9)", reason=REASON_CHAIN.format(comp="(9)", prefix="(f)", c=C))
        ]

    async def test_three_level_chain_names_the_concatenated_prefix(self, make_client):
        statute = "<p>(A) early.</p><p>(a) Rules.</p><p>(4) Fees.</p><p>(b) Other.</p>"
        # "(A)" matches "(a)" case-insensitively; after "(a)…(4)" there is no "(a)"/"(A)" left.
        out = await strip(make_client, fielded_section(statute, "<p>x</p>"), "(a)(4)(A)")
        assert messages(out) == [
            FAILS.format(d="(a)(4)(A)", c=C, comp="(A)", reason=REASON_CHAIN.format(comp="(A)", prefix="(a)(4)", c=C))
        ]

    async def test_the_chain_steps_past_the_end_of_the_previous_match(self, make_client):
        # Repeated component: the second "(1)" must be found after the first one ends.
        statute = "<p>(a) One.</p><p>(1) Only one paragraph one.</p>"
        out = await strip(make_client, fielded_section(statute, "<p>x</p>"), "(a)(1)(1)")
        assert messages(out) == [
            FAILS.format(d="(a)(1)(1)", c=C, comp="(1)", reason=REASON_CHAIN.format(comp="(1)", prefix="(a)(1)", c=C))
        ]

    async def test_notes_are_not_counted_for_a_compound(self, make_client):
        # Labels in the notes neither rescue the check nor are mentioned.
        statute = "<p>(b) Only b.</p>"
        out = await strip(make_client, fielded_section(statute, "<p>(f) and (8) and (f)(8).</p>"), "(f)(8)")
        assert messages(out) == [
            FAILS.format(d="(f)(8)", c=C, comp="(f)", reason=REASON_ABSENT.format(comp="(f)", c=C))
        ]
        assert "notes" not in messages(out)[0]


class TestMixed:
    async def test_range_passes_in_any_order(self, make_client):
        # Order is not used for a mixed suffix: "(3)" before "(a)" still passes.
        statute = "<p>(3) Three first.</p><p>(a) Then a.</p><p>(1) One.</p>"
        out = await strip(make_client, fielded_section(statute, "<p>x</p>"), "(a)(1)-(3)")
        assert messages(out) == [
            MIXED_PASSES.format(d="(a)(1)-(3)", c=C, counts="'(a)' 1 time, '(1)' 1 time, '(3)' 1 time")
        ]

    async def test_mixed_gets_no_run_sentence_even_when_the_run_occurs(self, make_client):
        statute = "<p>(a) A.</p><p>(b) B.</p><p>See (a), (b).</p>"
        out = await strip(make_client, fielded_section(statute, "<p>x</p>"), "(a), (b)")
        assert messages(out) == [MIXED_PASSES.format(d="(a), (b)", c=C, counts="'(a)' 2 times, '(b)' 2 times")]

    async def test_mixed_fails_when_a_component_is_absent(self, make_client):
        statute = "<p>(a) A.</p><p>(1) One.</p>"
        out = await strip(make_client, fielded_section(statute, "<p>(3)</p>"), "(a)(1)-(3)")
        assert messages(out) == [
            FAILS.format(d="(a)(1)-(3)", c=C, comp="(3)", reason=REASON_ABSENT.format(comp="(3)", c=C))
        ]

    async def test_a_space_between_groups_is_mixed_not_a_path(self, make_client):
        statute = "<p>(8) Eight first.</p><p>(f) F later.</p>"
        out = await strip(make_client, fielded_section(statute, "<p>x</p>"), "(f) (8)")
        assert "was not determined" in messages(out)[0]


class TestNotLocated:
    async def test_no_field_markers(self, make_client):
        out = await strip(make_client, fx.SECTION_HTML, "(f)(8)")
        assert out["structure"]["omitted"] is True
        assert messages(out) == [NOT_CHECKED.format(d="(f)(8)", c=C, first="(f)")]

    async def test_markers_without_a_statute_field(self, make_client):
        html = (
            fielded_section(F8_STATUTE, "<p>x</p>")
            .replace("field-start:statute", "field-start:body")
            .replace("field-end:statute", "field-end:body")
        )
        out = await strip(make_client, html, "(a)(1)-(3)")
        assert messages(out) == [NOT_CHECKED.format(d="(a)(1)-(3)", c=C, first="(a)")]


class TestSingleDesignatorUnchanged:
    """The three WO-19 strings and the notes count stay byte-identical for a suffix that
    is exactly one parenthesized group (17 U.S.C. 107(b) and 108(b) as measured)."""

    async def test_107b_zero_with_notes_count(self, make_client):
        statute = "<p>Notwithstanding sections 106 and 106A, fair use is not an infringement. (a) One.</p>"
        out = await strip(make_client, fielded_section(statute, "<p>(b) x (b) y</p>"), "(b)")
        assert messages(out) == [
            SUBSECTION_ZERO.format(d="(b)", c=C, notes=SUBSECTION_ZERO_NOTES.format(n=2, c=C, d="(b)"))
        ]

    async def test_107b_zero_with_no_notes(self, make_client):
        out = await strip(make_client, fielded_section("<p>(a) One.</p>", "<p>x</p>"), "(b)")
        assert messages(out) == [SUBSECTION_ZERO.format(d="(b)", c=C, notes=SUBSECTION_ZERO_NO_NOTES)]

    async def test_108b_nonzero(self, make_client):
        out = await strip(make_client, fielded_section("<p>(a) A.</p><p>(b) B. (B) b.</p>", "<p>x</p>"), "(b)")
        assert messages(out) == [SUBSECTION_NONZERO.format(d="(b)", c=C, n=2, times="times")]

    async def test_a_suffix_with_no_complete_group_is_counted_as_one_literal(self, make_client):
        # Outside both contracts; served as before (O134a–c): one literal.
        out = await strip(make_client, fielded_section("<p>(a) A.</p>", "<p>x</p>"), "(b")
        assert (
            messages(out)[0].startswith("Subsection suffix '(b' was stripped")
            and "'(b' occurs 0 times" in (messages(out)[0])
        )


class TestEverythingElseUnchanged:
    async def test_envelope_find_and_structure_are_untouched(self, make_client):
        html = fielded_section(F8_STATUTE, "<p>x</p>")
        compound = await strip(make_client, html, "(f)(8)", find="(8)")
        client = make_client(section_handler(fx.search_response([fx.usc_hit()]), htm_text=html))
        bare = await tools.get_us_code_section(client, citation=C, find="(8)")
        n = compound["normalization"]
        assert set(n) == {
            "normalized_citation",
            "citation_basis",
            "stripped_subsection",
            "stripped_note",
            "messages",
            "last_component_occurrences",  # WO-38 (1)
        }
        assert n["normalized_citation"] == C and len(n["messages"]) == 1
        for key in ("structure", "find", "text", "provenance"):
            assert compound[key] == bare[key]

    async def test_with_note_strip_the_order_is_kept(self, make_client):
        out = await strip(make_client, fielded_section(F8_STATUTE, "<p>x</p>"), "(f)(8)", max_chars=100)
        assert len(messages(out)) == 1
        client = make_client(
            section_handler(fx.search_response([fx.usc_hit()]), htm_text=fielded_section(F8_STATUTE, "<p>x</p>"))
        )
        both = await tools.get_us_code_section(client, citation=f"{C}(f)(8) note")
        assert both["normalization"]["messages"][0].startswith("Subsection suffix '(f)(8)' was stripped")
        assert both["normalization"]["messages"][1].startswith("Trailing 'note' was stripped")

    async def test_reading_call_still_checks_from_the_derived_structure(self, make_client):
        out = await strip(make_client, fielded_section(F8_STATUTE, "<p>x</p>"), "(f)(9)", start_char=5, max_chars=10)
        assert out["structure"]["omitted"] is True
        assert messages(out) == [
            FAILS.format(d="(f)(9)", c=C, comp="(9)", reason=REASON_ABSENT.format(comp="(9)", c=C))
        ]


class TestFailureSurfacesAsItself:
    @pytest.mark.parametrize("status", [500, 503, 429])
    async def test_text_fetch_failure_carries_no_strip_count(self, make_client, status):
        def handler(request):
            if request.url.path == "/search":
                return fx.json_response(fx.search_response([fx.usc_hit()]))
            return httpx.Response(status, text="upstream broke")

        out = await tools.get_us_code_section(make_client(handler), citation=f"{C}(f)(8)")
        assert out["outcome"] not in ("success", "not_found")
        served = json.dumps(out)
        assert "occurs" not in served and "does not exist" not in served and "was not determined" not in served
