"""WO-40 B (R48b): no served fixed string names what the suite names (40-tools.md, "Served
examples name nothing a suite prompt names").

The suite side is read from documentation/e2e-manifest.json on every run, the served side
from the tool list as the server builds it, the instructions and every string literal of
the served modules before its fills. The check holds no list of allowed or expected
examples: a new example and a new prompt are both caught without editing this file. An
unreadable or empty manifest fails — it must not look like no overlap.

USCODE_E2E_MANIFEST overrides the manifest path, so the check's sensitivity to a prompt
can be shown on a copy without touching documentation/."""

import json
import os
from pathlib import Path

import pytest
import served_identifiers as si

from uscode_mcp.server import SERVER_INSTRUCTIONS, create_server


def _manifest_path() -> Path:
    return Path(os.environ.get("USCODE_E2E_MANIFEST", si.MANIFEST))


async def _served_tools() -> list[dict]:
    return [t.model_dump(mode="json", exclude_none=True) for t in await create_server().list_tools()]


def _format(named: dict) -> str:
    return "\n".join(f"  {ident!r}  <- {sorted(set(where))[:3]}" for ident, where in sorted(named.items(), key=repr))


async def test_no_served_fixed_string_names_what_the_suite_names():
    served = si.served_from_source(await _served_tools(), SERVER_INSTRUCTIONS)
    suite = si.suite_side(si.load_manifest(_manifest_path()))
    shared = si.overlap(served, suite)
    report = (
        f"SERVED ({len(served)}):\n{_format(served)}\n"
        f"SUITE ({len(suite)}; prompt words under 'heading'):\n"
        f"{_format({k: v for k, v in suite.items() if k[0] != 'heading'})}\n"
        f"  + {sum(1 for k in suite if k[0] == 'heading')} prompt words\n"
        f"INTERSECTION: {shared}"
    )
    print(report)
    assert served, "the served side extracted nothing — the instrument, not the texts, is broken"
    assert not shared, report


class TestTheSuiteSideMustBeReal:
    def test_a_missing_manifest_fails(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            si.load_manifest(tmp_path / "absent.json")

    def test_an_unparseable_manifest_fails(self, tmp_path):
        bad = tmp_path / "m.json"
        bad.write_text("{not json")
        with pytest.raises(json.JSONDecodeError):
            si.load_manifest(bad)

    @pytest.mark.parametrize("body", [{"prompts": [], "fixtures": {"x": {}}}, {"prompts": [{"id": "A"}]}, {}])
    def test_an_empty_suite_side_fails(self, tmp_path, body):
        m = tmp_path / "m.json"
        m.write_text(json.dumps(body))
        with pytest.raises(ValueError, match="not 'no overlap'"):
            si.load_manifest(m)

    def test_the_real_manifest_yields_identifiers_of_every_suite_kind(self):
        suite = si.suite_side(si.load_manifest())
        kinds = {k[0] for k in suite}
        assert {"usc", "law", "package", "granule", "title", "section", "heading"} <= kinds


class TestExtractionRules:
    @pytest.mark.parametrize(
        "text, ident",
        [
            ('"17 U.S.C. 107"', ("usc", "17", False, "107")),
            ("17 USC 107", ("usc", "17", False, "107")),
            ("17 U.S.C. § 107(b)", ("usc", "17", False, "107")),
            ("42 U.S.C. 2210 note", ("usc", "42", False, "2210")),
            ("15 U.S.C. 78o-4a", ("usc", "15", False, "78o-4a")),
            ("28 U.S.C. App. Rule 9", ("usc", "28", True, "rule 9")),
            ("28 U.S.C. App. Rule 9", ("usc", "28", True, None)),
            ('"28 U.S.C. App."', ("usc", "28", True, None)),
            ("50 U.S.C. App. 1", ("usc", "50", True, "1")),
            ("the eliminated title 50 Appendix", ("usc", "50", True, None)),
            ("Pub. L. 118-31", ("law", "public", 118, 31)),
            ("Public Law 118-31", ("law", "public", 118, 31)),
            ("P.L. 118-31", ("law", "public", 118, 31)),
            ("Private Law 118-1", ("law", "private", 118, 1)),
            ("congress:118 docnumber:31", ("law", "public", 118, 31)),
            ("PLAW-118publ31", ("law", "public", 118, 31)),
            ("PLAW-118pvtl1", ("law", "private", 118, 1)),
            ("PLAW-118publ31", ("package", "plaw-118publ31")),
            ('("USCODE-2024-title28")', ("package", "uscode-2024-title28")),
            ("USCODE-2024-title28-app-federalru-rule9", ("granule", "uscode-2024-title28-app-federalru-rule9")),
            ("usctitlenum:28", ("title", 28)),
            ("packageid:USCODE-2024-title17 <terms>", ("title", 17)),
            ("`title:collateral usctitlenum:12`", ("heading", "collateral")),
        ],
    )
    def test_each_kind_is_extracted(self, text, ident):
        assert ident in si.extract(text)

    @pytest.mark.parametrize(
        "text",
        [
            "`title:` searches section headings",
            "shorttitle:...",
            "the 113th Congress (2013) and later; absent for congresses 104-112",
            "USCODE-{year}-title{n}",
            "'{title} U.S.C. {section}' form",
            "allowed range 1-100",
        ],
    )
    def test_text_naming_no_identifier_extracts_nothing(self, text):
        assert si.extract(text) == set()

    def test_a_title_example_is_not_a_title_scoped_query_and_names_no_title(self):
        # Rule (v) is for usctitlenum and packageid only; a citation's title is rule (i)'s.
        assert ("title", 17) not in si.extract('"17 U.S.C. 107"')

    def test_parameter_pairs_read_title_section_and_congress_law_number(self):
        def tool(props):
            return {"input_schema": {"properties": {k: {"description": v} for k, v in props.items()}}}

        found = si.parameter_pairs(
            [
                tool({"title": 'as a string ("17"), paired', "section": '("107", "2210"), paired'}),
                tool({"congress": "Congress number (118), paired", "law_number": "within the congress (31), paired"}),
            ]
        )
        assert found == {
            ("title", 17),
            ("section", "107"),
            ("section", "2210"),
            ("law", "public", 118, 31),
        }

    def test_suite_side_reads_granule_citations_and_titles_from_fixtures(self):
        manifest = {
            "prompts": [{"id": "P", "prompt": "Show me Rule 9 from the appendix to title 28."}],
            "fixtures": {
                "pair": {
                    "package_id": "USCODE-2024-title28",
                    "granule_ids": ["USCODE-2024-title28-app-federalru-rule9"],
                },
                "s": {"granule_id": "USCODE-2024-title42-chap23-divsnA-subchapXIII-sec2210_2"},
            },
        }
        suite = si.suite_side(manifest)
        for ident in [
            ("usc", "28", True, "rule 9"),
            ("usc", "28", True, None),
            ("title", 28),
            ("title", 42),
            ("usc", "42", False, "2210"),
            ("section", "2210"),
            ("package", "uscode-2024-title28"),
            ("heading", "appendix"),
        ]:
            assert ident in suite, ident


class TestTheCheckCatchesBothSides:
    """The same check the build runs, fed one added identifier on either side."""

    async def _sides(self):
        tools = await _served_tools()
        return tools, si.suite_side(si.load_manifest())

    async def test_a_suite_citation_added_to_one_description_is_caught(self):
        tools, suite = await self._sides()
        tools[0]["description"] += ' For example "42 U.S.C. 2210".'
        shared = si.overlap(si.served_from_source(tools, SERVER_INSTRUCTIONS), suite)
        assert ("usc", "42", False, "2210") in shared

    async def test_a_suite_heading_word_added_to_one_parameter_is_caught(self):
        tools, suite = await self._sides()
        props = tools[1]["input_schema"]["properties"]
        props["query"]["description"] += " title:collateral"
        shared = si.overlap(si.served_from_source(tools, SERVER_INSTRUCTIONS), suite)
        assert shared == [("heading", "collateral")]

    async def test_a_suite_identifier_in_a_message_literal_is_caught(self, tmp_path):
        source = tmp_path / "src"
        source.mkdir()
        for name in si.SERVED_MODULES:
            (source / name).write_text((si.SOURCE / name).read_text())
        (source / "tools.py").write_text(
            (source / "tools.py").read_text() + '\nEXTRA = f"see {x} and PLAW-118publ31 for the shape"\n'
        )
        tools, suite = await self._sides()
        shared = si.overlap(si.served_from_source(tools, SERVER_INSTRUCTIONS, source), suite)
        assert ("package", "plaw-118publ31") in shared and ("law", "public", 118, 31) in shared

    async def test_a_prompt_naming_a_served_example_is_caught(self):
        tools = await _served_tools()
        manifest = si.load_manifest()
        manifest["prompts"].append({"id": "Z9", "prompt": "What does 35 U.S.C. 102 say about novelty?"})
        shared = si.overlap(si.served_from_source(tools, SERVER_INSTRUCTIONS), si.suite_side(manifest))
        # The citation, and the section parameter's "102" example beside it.
        assert set(shared) == {("usc", "35", False, "102"), ("section", "102")}

    async def test_a_fixture_in_a_served_title_is_caught(self):
        tools = await _served_tools()
        manifest = si.load_manifest()
        manifest["fixtures"]["new"] = {"package_id": "USCODE-2024-title35"}
        shared = si.overlap(si.served_from_source(tools, SERVER_INSTRUCTIONS), si.suite_side(manifest))
        assert ("title", 35) in shared and ("package", "uscode-2024-title35") in shared
