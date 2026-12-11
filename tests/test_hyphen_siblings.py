"""WO-37 (F26, O144): a section's hyphenated siblings are not the section
(40-tools.md, "Same-citation families are read from ids", consequence (5)).

The citation field's token match returns `sec78o-1` … `sec78o-11` and `sec78o-4a`
beside `sec78o`; the candidate list on a section citation is the hits whose id ends in
`-sec{X}` or `-sec{X}_{N}`, case-insensitive. Ids below are the shapes measured in the
E51 sample and the WO-37 before probe (runs/2026-12-11-wo37/before.json)."""

import fx
import httpx
import pytest
from test_tools_uscode import section_handler

from uscode_mcp import tools

P15 = "USCODE-2024-title15-chap2B"
SIBLING_SUFFIXES = ["1", "2", "3", "4", "4a", "5", "6", "7", "8", "9", "10", "11"]


def hit(granule_id, package_id="USCODE-2024-title15", date_issued="2025-01-06", title=None):
    return fx.usc_hit(
        package_id=package_id, granule_id=granule_id, date_issued=date_issued, title=title or granule_id.split("-")[-1]
    )


def family(n_siblings, section="78o", parent=P15):
    return [hit(f"{parent}-sec{section}")] + [hit(f"{parent}-sec{section}-{s}") for s in SIBLING_SUFFIXES[:n_siblings]]


async def lookup(make_client, hits, citation, count=None, **kwargs):
    client = make_client(section_handler(fx.search_response(hits, count=count)))
    return await tools.get_us_code_section(client, citation=citation, max_chars=50, **kwargs)


class TestTheSectionResolves:
    @pytest.mark.parametrize("n_siblings", [1, 2, 5, 12])
    async def test_family_of_two_through_thirteen(self, make_client, n_siblings):
        out = await lookup(make_client, family(n_siblings), "15 U.S.C. 78o")
        assert out["outcome"] == "success"
        assert out["provenance"]["granule_id"] == f"{P15}-sec78o"

    async def test_the_section_need_not_be_first_on_the_page(self, make_client):
        hits = family(12)
        hits.reverse()
        out = await lookup(make_client, hits, "15 U.S.C. 78o")
        assert out["provenance"]["granule_id"] == f"{P15}-sec78o"

    async def test_a_hyphenated_citation_against_a_longer_sibling(self, make_client):
        parent = "USCODE-2024-title42-chap21-subchapVI"
        hits = [hit(f"{parent}-sec2000e-2"), hit(f"{parent}-sec2000e-2a"), hit(f"{parent}-sec2000e-2-1")]
        out = await lookup(make_client, hits, "42 U.S.C. 2000e-2")
        assert out["outcome"] == "success"
        assert out["provenance"]["granule_id"] == f"{parent}-sec2000e-2"

    async def test_a_lettered_neighbour_is_not_the_section_either(self, make_client):
        hits = [fx.usc_hit(), fx.usc_hit(granule_id="USCODE-2024-title17-chap1-sec107a")]
        out = await lookup(make_client, hits, "17 U.S.C. 107")
        assert out["provenance"]["granule_id"] == "USCODE-2024-title17-chap1-sec107"

    @pytest.mark.parametrize("citation", ["15 U.S.C. 78O", "15 u.s.c. 78o"])
    async def test_mixed_case_section(self, make_client, citation):
        out = await lookup(make_client, family(12), citation)
        assert out["outcome"] == "success"
        assert out["provenance"]["granule_id"] == f"{P15}-sec78o"

    async def test_mixed_case_id(self, make_client):
        hits = [hit(f"{P15}-SEC78O"), hit(f"{P15}-sec78o-1")]
        out = await lookup(make_client, hits, "15 U.S.C. 78o")
        assert out["provenance"]["granule_id"] == f"{P15}-SEC78O"

    async def test_a_filtered_resolution_is_a_plain_single_hit_resolution(self, make_client):
        filtered = await lookup(make_client, family(12), "15 U.S.C. 78o")
        plain = await lookup(make_client, family(0), "15 U.S.C. 78o")
        assert filtered.keys() == plain.keys()
        for key in filtered:
            if key == "possibly_superseded":
                continue
            assert filtered[key] == plain[key], key
        assert filtered["possibly_superseded"]["status"] == plain["possibly_superseded"]["status"]
        assert "count_unfiltered" not in filtered and "candidates" not in filtered


class TestSecondSections:
    PARENT = "USCODE-2024-title28-partV-chap123"

    async def test_the_real_pair_stays_ambiguous_without_siblings(self, make_client):
        hits = [hit(f"{self.PARENT}-sec1932"), hit(f"{self.PARENT}-sec1932_2")]
        out = await lookup(make_client, hits, "28 U.S.C. 1932")
        assert out["outcome"] == "ambiguous"
        assert out["count"] == 2 and "count_unfiltered" not in out
        assert {c["granule_id"] for c in out["candidates"]} == {f"{self.PARENT}-sec1932", f"{self.PARENT}-sec1932_2"}

    async def test_the_real_pair_is_kept_and_its_siblings_set_aside(self, make_client):
        hits = [
            hit(f"{self.PARENT}-sec1932"),
            hit(f"{self.PARENT}-sec1932-1"),
            hit(f"{self.PARENT}-sec1932_2"),
            hit(f"{self.PARENT}-sec1932a"),
        ]
        out = await lookup(make_client, hits, "28 U.S.C. 1932")
        assert out["outcome"] == "ambiguous"
        assert out["count"] == 2 and out["count_unfiltered"] == 4 and out["capped"] is False
        assert out["candidates_shown"] == 2
        assert {c["granule_id"] for c in out["candidates"]} == {f"{self.PARENT}-sec1932", f"{self.PARENT}-sec1932_2"}
        assert out["message"].startswith("2 DISTINCT PROVISIONS SHARE THIS CITATION")

    async def test_filtered_pair_on_an_incomplete_page_is_capped(self, make_client):
        hits = [hit(f"{self.PARENT}-sec1932"), hit(f"{self.PARENT}-sec1932_2"), hit(f"{self.PARENT}-sec1932-1")]
        out = await lookup(make_client, hits, "28 U.S.C. 1932", count=250)
        assert out["outcome"] == "ambiguous"
        assert out["count"] == 2 and out["count_unfiltered"] == 250 and out["capped"] is True
        assert out["message"].endswith(
            " The candidate list is capped at one search page: showing 2 of at least 2 — the section filter ran "
            "over the first page only, of 250 hits matching the citation's tokens."
        )


class TestTheFilterNeverMakesAMiss:
    async def test_nothing_kept_on_a_capped_page_serves_the_unfiltered_list(self, make_client):
        hits = [hit(f"{P15}-sec78o-{s}") for s in SIBLING_SUFFIXES]
        out = await lookup(make_client, hits, "15 U.S.C. 78o", count=140)
        assert out["outcome"] == "ambiguous"
        assert out["count"] == 140 and "count_unfiltered" not in out
        assert out["capped"] is True
        assert {c["granule_id"] for c in out["candidates"]} == {h["granuleId"] for h in hits}

    async def test_nothing_kept_is_byte_identical_to_the_unfiltered_envelope(self, make_client):
        # The id does not carry the section as cited: today's list, untouched.
        hits = [hit(f"{P15}-sec78p"), hit(f"{P15}-sec78q")]
        out = await lookup(make_client, hits, "15 U.S.C. 78o")
        assert out["outcome"] == "ambiguous"
        assert set(out) == {
            "outcome",
            "normalized_citation",
            "query",
            "year",
            "count",
            "candidates_shown",
            "capped",
            "message",
            "candidates",
        }

    async def test_a_single_hit_that_is_not_the_section_still_resolves(self, make_client):
        out = await lookup(make_client, [hit(f"{P15}-sec78o-1")], "15 U.S.C. 78o")
        assert out["outcome"] == "success"
        assert out["provenance"]["granule_id"] == f"{P15}-sec78o-1"


class TestComposition:
    async def test_year_filter_stands_and_the_section_filter_composes(self, make_client):
        hits = []
        for year in (2023, 2024):
            pkg = f"USCODE-{year}-title15"
            parent = f"{pkg}-chap2B"
            hits += [
                hit(f"{parent}-sec78o", package_id=pkg, date_issued=f"{year}-01-03"),
                hit(f"{parent}-sec78o-1", package_id=pkg, date_issued=f"{year}-01-03"),
                hit(f"{parent}-sec78o-4a", package_id=pkg, date_issued=f"{year}-01-03"),
            ]
        out = await lookup(make_client, hits, "15 U.S.C. 78o", year=2024)
        assert out["outcome"] == "success"
        assert out["provenance"]["granule_id"] == "USCODE-2024-title15-chap2B-sec78o"

    async def test_appendix_rules_keep_consequence_three(self, make_client):
        app = "USCODE-2024-title28-app-federalru"
        hits = [hit(f"{app}-rule4"), hit(f"{app}-dup1-rule4"), hit(f"{app}-rule4.1")]
        out = await lookup(make_client, hits, "28 U.S.C. App. Rule 4")
        assert out["outcome"] == "ambiguous"
        assert out["count"] == 2 and out["count_unfiltered"] == 3
        assert out["message"].startswith("2 DISTINCT PROVISIONS")

    async def test_a_numbered_appendix_section_is_a_section_citation(self, make_client):
        app = "USCODE-2014-title50-app-tradingwi"
        hits = [hit(f"{app}-sec5", package_id="USCODE-2014-title50"), hit(f"{app}-sec5-1")]
        out = await lookup(make_client, hits, "50 U.S.C. App. 5")
        assert out["outcome"] == "success"
        assert out["provenance"]["granule_id"] == f"{app}-sec5"


class TestFailuresSurfaceAsThemselves:
    @pytest.mark.parametrize("status", [500, 503])
    async def test_a_failed_search_is_not_filtered_into_anything(self, make_client, status):
        client = make_client(lambda request: httpx.Response(status, text="internal error"))
        out = await tools.get_us_code_section(client, citation="15 U.S.C. 78o")
        assert out["outcome"] not in ("success", "ambiguous", "not_found")

    async def test_no_extra_upstream_request(self, make_client):
        seen = []
        client = make_client(section_handler(fx.search_response(family(12)), seen=seen))
        out = await tools.get_us_code_section(client, citation="15 U.S.C. 78o", max_chars=50)
        assert out["outcome"] == "success"
        citation_searches = [
            r for r in seen if r.url.path == "/search" and "collection:USCODE" in fx.request_body(r)["query"]
        ]
        assert len(citation_searches) == 1
