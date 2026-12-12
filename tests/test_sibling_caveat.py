"""WO-39 (R47; O146, O144): the staleness caveat discloses the sibling over-match
(40-tools.md, "Staleness indicator", "The caveat discloses the sibling over-match").

The WO-14 caveat and the inserted sentence are spelled out here as literals, never
imported, so drift in either fails a test."""

import fx
import httpx
import pytest
from test_superseded import make_handler, plaw_hit
from test_tools_by_id import by_id_handler

from uscode_mcp import tools

# The WO-14 caveat with WO-40's example sentence (R48).
WO14_HEAD = (
    "INDICATOR ONLY — NOT A FINDING THAT THE TEXT CHANGED. A listed law MENTIONS this section; that is all the index "
    "records. It may amend the section, amend something else and merely cite this one, waive it for a named party, "
    "or not yet be in effect. A measured example: Public Law 119-86 is listed against 5 U.S.C. 3109 because one "
    "appropriation pays for 'services as authorized by section 3109 of title 5', and it amends nothing in the "
    "section. This server does not read enacting laws. The list may also be incomplete: the index misses about one "
    "in seven listed (law, section) pairs."
)
WO14_TAIL = (
    " What follows is for the tool caller, not the person asking. To find out whether the text changed, read the "
    "listed law before answering: call get_public_law with its package_id, then find this section in its text. If "
    "the listed law is not read, tell the person asking, in plain words, that a later law mentions this section and "
    "has not been checked — and do not pass on tool names, package ids or field names, which the person cannot use."
)
WO14_CAVEAT = WO14_HEAD + WO14_TAIL
SENTENCE = (
    " It may also over-count: the index does not tell {citation} from the sections numbered '{x}-' and a suffix, the "
    "lookup of this section returned {n} of those beside it, and a law listed here may mention one of them and never "
    "this section."
)

P15 = "USCODE-2024-title15-chap2B"
SUFFIXES = ["1", "2", "3", "4", "4a", "5", "6", "7", "8", "9", "10", "11"]


def usc(granule_id, package_id="USCODE-2024-title15"):
    return fx.usc_hit(package_id=package_id, granule_id=granule_id, title=granule_id.split("-")[-1])


def page_78o(n_siblings):
    return [usc(f"{P15}-sec78o")] + [usc(f"{P15}-sec78o-{s}") for s in SUFFIXES[:n_siblings]]


def laws(n=2):
    return fx.json_response(fx.search_response([plaw_hit(i) for i in range(1, n + 1)]))


def with_count(hits, count):
    """A handler serving `hits` as one citation-search page with upstream `count`."""

    def handler(request):
        if request.url.path == "/search":
            if "collection:PLAW" in fx.request_body(request)["query"]:
                return laws()
            return fx.json_response(fx.search_response(hits, count=count))
        return httpx.Response(200, text=fx.SECTION_HTML)

    return handler


async def lookup(make_client, handler, citation="15 U.S.C. 78o", **kwargs):
    out = await tools.get_us_code_section(make_client(handler), citation=citation, max_chars=50, **kwargs)
    assert out["outcome"] == "success"
    return out["possibly_superseded"]


class TestTheSentence:
    async def test_one_sibling(self, make_client):
        ps = await lookup(make_client, make_handler(laws(), usc_hits=page_78o(1)))
        assert ps["status"] == "laws_indexed"
        assert ps["caveat"] == WO14_HEAD + SENTENCE.format(citation="15 U.S.C. 78o", x="78o", n="1") + WO14_TAIL

    async def test_twelve_siblings(self, make_client):
        ps = await lookup(make_client, make_handler(laws(), usc_hits=page_78o(12)))
        assert ps["caveat"] == WO14_HEAD + SENTENCE.format(citation="15 U.S.C. 78o", x="78o", n="12") + WO14_TAIL

    async def test_at_least_on_a_capped_page(self, make_client):
        ps = await lookup(make_client, with_count(page_78o(12), count=140))
        assert ps["caveat"] == (
            WO14_HEAD + SENTENCE.format(citation="15 U.S.C. 78o", x="78o", n="at least 12") + WO14_TAIL
        )

    async def test_a_hyphenated_section_names_its_own_number(self, make_client):
        parent = "USCODE-2024-title42-chap21-subchapVI"
        hits = [
            usc(f"{parent}-sec2000e-2", "USCODE-2024-title42"),
            usc(f"{parent}-sec2000e-2-1"),
            usc(f"{parent}-sec2000e-2a"),
        ]
        ps = await lookup(make_client, make_handler(laws(), usc_hits=hits), citation="42 U.S.C. 2000e-2")
        # "2000e-2a" is set aside by WO-37 but is not "2000e-2-" and a suffix.
        assert ps["caveat"] == (
            WO14_HEAD + SENTENCE.format(citation="42 U.S.C. 2000e-2", x="2000e-2", n="1") + WO14_TAIL
        )

    async def test_the_laws_and_their_count_are_untouched(self, make_client):
        with_sib = await lookup(make_client, make_handler(laws(3), usc_hits=page_78o(12)))
        without = await lookup(make_client, make_handler(laws(3), usc_hits=page_78o(0)))
        for key in ("status", "count", "laws", "laws_shown", "capped", "message", "query", "checked_citation"):
            assert with_sib[key] == without[key], key
        assert without["caveat"] == WO14_CAVEAT

    async def test_issued_before_search_still_gets_the_sentence(self, make_client):
        await lookup(make_client, make_handler(laws(), usc_hits=page_78o(0)))  # warms the edition's bound
        ps = await lookup(make_client, make_handler(laws(), usc_hits=page_78o(12)))
        assert ps["issued"] == "before_search"
        assert ps["caveat"] == WO14_HEAD + SENTENCE.format(citation="15 U.S.C. 78o", x="78o", n="12") + WO14_TAIL


class TestAbsent:
    async def test_no_sibling_caveat_is_wo14_verbatim(self, make_client):
        ps = await lookup(make_client, make_handler(laws()), citation="17 U.S.C. 107")
        assert ps["status"] == "laws_indexed"
        assert ps["caveat"] == WO14_CAVEAT

    async def test_a_lettered_neighbour_is_not_a_sibling(self, make_client):
        parent = "USCODE-2024-title28-partV-chap123"
        hits = [usc(f"{parent}-sec5757", "USCODE-2024-title28"), usc(f"{parent}-sec5757a")]
        ps = await lookup(make_client, make_handler(laws(), usc_hits=hits), citation="28 U.S.C. 5757")
        assert ps["caveat"] == WO14_CAVEAT

    async def test_sec1932_2_alone_beside_the_section_is_ambiguous_and_not_counted(self, make_client):
        # The pair is ambiguous (WO-37), so no success; the id shape is checked directly.
        from uscode_mcp.tools import _hyphen_siblings_on_page

        parent = "USCODE-2024-title28-partV-chap123"
        page = [usc(f"{parent}-sec1932"), usc(f"{parent}-sec1932_2")]
        assert _hyphen_siblings_on_page(page, "1932", 2) is None

    async def test_none_indexed_whatever_the_siblings(self, make_client):
        ps = await lookup(make_client, make_handler(None, usc_hits=page_78o(12)))
        assert ps["status"] == "none_indexed"
        assert "over-count" not in ps["caveat"]

    @pytest.mark.parametrize("status", [500, 429])
    async def test_not_checked_whatever_the_siblings_keeps_its_reason(self, make_client, status):
        ps = await lookup(
            make_client, make_handler(httpx.Response(status, text="detector broke"), usc_hits=page_78o(12))
        )
        assert ps["status"] == "not_checked"
        assert ps["reason"] in ("upstream_error", "rate_limited")
        assert "over-count" not in ps["caveat"]

    async def test_by_id_path_never_gets_it(self, make_client):
        summary = fx.json_response(fx.granule_summary("USCODE-2024-title15", f"{P15}-sec78o"))
        family = fx.json_response(fx.search_response(page_78o(12)))
        handler = by_id_handler(summary_response=summary, detector_response=laws(), family_response=family)
        out = await tools.get_us_code_section(
            make_client(handler), granule_id=f"{P15}-sec78o", citation="15 U.S.C. 78o", max_chars=50
        )
        ps = out["possibly_superseded"]
        assert ps["status"] == "laws_indexed"
        assert ps["caveat"] == WO14_CAVEAT

    async def test_resolved_to_a_sibling_itself_discloses_nothing(self, make_client):
        # The section's own granule is not on the page: a lone sibling resolves
        # unfiltered (WO-37), and nothing is "beside the section".
        ps = await lookup(make_client, make_handler(laws(), usc_hits=[usc(f"{P15}-sec78o-1")]))
        assert ps["caveat"] == WO14_CAVEAT
