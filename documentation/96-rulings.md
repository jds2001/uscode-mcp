# Maintainer rulings — 2026-08-29

Q1–Q5 from `95-open-questions.md` were answered by the maintainer on 2026-08-29. The rulings are summarized here; the maintainer's verbatim answers are in git history (commit "spec: maintainer answers Q1-Q5"), and the Q1 Claude Desktop exchange is preserved verbatim below as source S5.

## Rulings

R1 (from Q1) — **No STATUTE collection; no OLRC release-point ingestion. The product is GovInfo USCODE + GovInfo PLAW, searched via GovInfo's own search service.** The maintainer considered and declined the alternative of ingesting OLRC release-point USLM and building a local index: "The index already exists at GovInfo (of PLAW), so I'm not certain that I want to rebuild the thing that already exists of a later codification of the code where it's not available." Consequence accepted knowingly: the codified layer is as stale as GovInfo's newest annual edition (18+ months against enactment, S5), and PLAW carries everything since — which makes the PLAW side and the staleness provenance first-class, not a patch. Elaborated 2026-09-15 at the maintainer's direction: `10-product.md` "What this is" now states currency as an explicit non-goal — OLRC is declined for three compounding reasons (title-level retrieval mechanics, USLM markup, still behind enactment), and PLAW is the layer that fills the gap either way.

R2 (from Q1, via S5) — **Not all enacted law is ever codified, and notes are where whole statutes can live.** S5 claims ~20 of the first 37 public laws of the 119th Congress produced zero US Code text (CRA disapprovals, namings, conveyances), and that freestanding provisions in positive-law titles are classified only as statutory notes. These are claims from another model's report, not measurements of ours — but the product consequence is a maintainer decision regardless: PLAW is permanently the only home for a legally operative class of law, and notes must not be dropped.

R3 (from Q2) — **Search-only discovery in v1. No browse/TOC tool.** Maintainer: build it when a consumer stumbles over its absence, not before. This joins the settled list.

R4 (from Q3) — **Appendices and notes are in scope, emphatically.** The law that motivated this project is codified only as a note: 42 U.S.C. 2210 note. `get_us_code_section` must handle "note" citations (contract in `40-tools.md`, shaped by E7) and appendix material (E8).

R5 (from Q4) — **The carried-over congressMCP boilerplate gets fixed.** The maintainer authorized the spec session to modify `CONTRIBUTING.md` (outside `documentation/`) and `documentation/CLAUDE.md` for this specific purpose: "both are documentation." This is a one-time scoped exception to the write restriction, not a repeal of it.

R6 (from Q5) — **Public laws only in the MVP.** `lawtype:private` is out; may return later.

Deferred, explicitly not rejected: a `N Stat. M` citation resolver returning a GovInfo pointer without ingestion (S5 suggestion), OLRC classification tables / per-section pending updates as a bridge layer, and any use of OLRC release points for current-text fetch-by-citation. All are v2 questions at most (see `95-open-questions.md`).

## S5 — the Q1 Claude Desktop exchange, verbatim

Everything below is quoted from the maintainer's file edit of 2026-08-29. Empirical statements inside are S5 claims: another model's report, to be trusted only where independently measured (the classification-table count, the OLRC coverage dates, and the release-point mechanics have NOT been re-measured here).

Well this is interesting. I posed this question (with some further questions that would decide it) to Claude Desktop:

The first prompt:

I'm starting to write a US Code MCP (all the existing stuff I found was way too bloated and didn't appear to search full text, only offer a download link to it, ugh).

My spec session asked me a genuinely hard question that I need your help answering, do not guess at the answers to my questions and provide empirical evidence,


```markdown
Q1. Pre-1995 law: PLAW starts at the 104th Congress (S4). Is the STATUTE (Statutes at Large) collection in scope for older enacted law, or is "US Code + PLAW from 1995" the product?
```

The reason for including PLAW was recently enacted statutes that haven't made it into US Code yet. Do they all eventually wind up there? If so, antique Statutes at Large probably aren't useful since they:

1) May have been repealed/modified by later law, and not currently useful (though may be for historical research, but that's not the initial point of this)
2) Are obviously already codified into USC

The answer to the first prompt:

## Short answer

No, they don't all eventually wind up there. That premise is the thing to fix in your spec, and it's fixable without adding STATUTE.

## Evidence 1: OLRC says outright that most law doesn't get codified

From OLRC's own classification page: the Code contains only the general and permanent laws, so not every provision in a public law goes into the Code; OLRC attorneys read each enrolled bill and decide whether a provision is general and permanent in nature — a provision defining a federal crime is general, one naming a post office is not; a provision requiring an annual report forever is permanent, a one-year appropriation is not.

And the classification tables page states the constraint explicitly: the tables only include those provisions of law that have been classified to the Code.

## Evidence 2: I counted it for the 119th Congress

The public-law-order classification table for the 119th, 1st session (`tbl119pl_1st.htm`, prepared 2026-01-23) is sorted by PL number, so absences are meaningful. Across the range 119-1 through 119-37, only these laws appear at all: **1, 4, 12, 18, 21, 22, 23, 25, 26, 27, 29, 30, 31, 33, 34, 36, 37.**

That's 17 of 37. **20 of the first 37 public laws of the 119th Congress produced zero U.S. Code text.** (My fetch truncated at 119-37, so treat this as the first 37, not the full session of 73.)

The missing ones aren't random. 119-2, 119-3, 119-5, 119-6, 119-7 and many others at the start of the session are Congressional Review Act joint resolutions of disapproval. Those have real, ongoing legal effect (the rule is void and the agency can't reissue a substantially similar one), and they will never appear in the U.S. Code. Same for post office namings, land conveyances, commemorative acts, and private laws.

So "USC + recent PLAW" is not "USC plus a small time-lag patch." PLAW is permanently the only home for a large, legally operative class of enacted law.

## Evidence 3: even codified laws often land only in notes

Look at the tail of Pub. L. 119-21 in that same table: `42 2210 nt | 119-21 | 100201-100205`. Five sections of a major act, classified entirely as a statutory note under one section. OLRC explains why: a freestanding provision that belongs in a positive law title by subject matter can only be classified as a statutory note under a section of that title, because positive law titles can only get new sections by direct amendment; a statutory note can consist of as much as an entire law.

**Design consequence:** if your indexer walks USLM and only ingests `<section>` bodies, you will silently drop entire statutes. Notes have to be first-class searchable content with their own citation form (`42 U.S.C. § 2210 note`). This is probably the single highest-value thing to get right for a "search full text" product, and it's where the bloated tools you looked at tend to fail too.

## On dropping STATUTE: the format argument is stronger than the recency argument

Your instinct is right, but for a better reason than "it's antique." GovInfo's own help page: USLM XML is currently available for Statutes at Large back to volume 117 (2003); GPO plans to release USLM XML for volumes 116 (2002) back to volume 1 (1789) incrementally in an upcoming release cycle. Volumes 1-64 and 65-116 were made available through digitization and digital imaging efforts.

So the structured tier of STATUTE starts at 2003 (108th Congress), which is *later* than PLAW's start at the 104th (1995). Everything before that is scanned page images with OCR text keyed by page granule (`STATUTE-{vol}-Pg{page}`), with no section structure. Indexing that for BM25 gets you noisy OCR against a page-number identifier you can't map to anything a user would cite.

**PLAW strictly dominates the machine-readable portion of STATUTE for your use case.** Verify per-congress format availability in PLAW yourself before you commit, but the coverage floor is the point.

## The one real argument for Statutes at Large, and why it doesn't need indexing

Under 1 U.S.C. 204, the matter in a main edition of the Code plus its current supplement establishes the law prima facie, except that titles enacted into positive law are legal evidence of the law. For non-positive-law titles, if the Code and the underlying act conflict, the act controls. That is a genuine reason a serious user reaches for the Statutes at Large.

But that's a *fetch-one-citation* need, not a *search-the-corpus* need. The Code's credit lines already give you the Pub. L. and Stat. cite, and OLRC's own tables link straight to `statviewer.htm?volume=139&page=NNN`. Resolve on demand, don't ingest.

## Suggested scope answer for Q1

**Product = USC (current release point, sections *and* notes) + PLAW from the 104th.** STATUTE is out of scope for the index; add a citation resolver that returns a GovInfo pointer for any `N Stat. M`.

Two things to add that you may not have in the spec yet:

1. **The classification tables as the bridge layer.** The Code is current through Public Law 119-102 (July 12, 2026), and today is August 29 — roughly a six-week lag, which fluctuates. The site also carries per-section "Pending Updates" listing the public laws affecting a section since its currency date. Ingesting the tables plus pending-updates lets you answer "this section is stale, and here's the PLAW section that changes it," which is the actual killer feature over a naive USC dump.

2. **The editorial classification change table.** You'll see `ed chg` markers in the tables (e.g. `54 320101 nt ed chg | 119-25`). Sections get moved and renumbered editorially between release points. If you cache across release points, you need that table or your citations rot.

One reproducible check for your spec session: for each session, diff the distinct PL numbers in `tbl{congress}pl_{session}.htm` against the OFR public law list at archives.gov. The delta is your "enacted law with no Code footprint" set, and it's a number you can put in the spec instead of arguing about it.

The followup prompt:

GovInfo only publishes the code every 2 years - I'm looking at published code. Is there more recent codification available via the API? That's why there's a HUGE time lag, not a short one like you cited. And the search is GovInfo search, not anything I invented this time.

And the response:

You're right and I was sloppy. Those are two different lags and I quoted the wrong one.

## What I actually cited vs. what you're hitting

"Current through Pub. L. 119-102 (July 12, 2026)" is **OLRC's** currency for uscode.house.gov, not GovInfo's USCODE collection. GovInfo's USCODE is a different artifact with a different cadence.

GovInfo publishes **annual edition packages**, IDs shaped `USCODE-{year}-title{n}` (e.g. `USCODE-2008-title28`, `USCODE-2006-title2`). The help page describes them as virtual main editions from 1994 forward, and explains the underlying print model: main editions every six years since 1934, with annual cumulative supplements in between.

I could confirm `USCODE-2023-*` and `USCODE-2024-*` packages exist; I did not confirm a 2025 or 2026 edition, so verify that yourself against `api.govinfo.gov`. Either way, your complaint holds: an annual edition is current only through the end of that session, *and* it ships months after that session closes. You're looking at something 18+ months behind on a good day.

Also worth noting: the GovInfo USCODE help page documents only PDF and HTM granule URLs. No XML format is documented for that collection. That's a second problem for a search product independent of staleness.

## The answer to your actual question: yes, but not through GovInfo

The current codification is published by OLRC as **release points**, and it's not in the GovInfo API at all.

From uscode.house.gov/download/download.shtml right now:

> Current Release Point — **Public Law 119-102 (07/12/2026)**. Each update of the United States Code is a release point. All files are current through Public Law 119-102. Titles in **bold** have been changed since the last release point.

All 54 titles plus appendices, each in XML / XHTML / PCC / PDF, per-title zips and an all-titles zip:

```
https://uscode.house.gov/download/releasepoints/us/pl/119/102/xml_uscAll@119-102.zip
https://uscode.house.gov/download/releasepoints/us/pl/119/102/xml_usc26@119-102.zip
```

The XML is USLM, with the schema and User Guide linked from the same page. Prior release points go back to Pub. L. 113-21 (`priorreleasepoints.htm`), and older material is on the Annual Historical Archives page.

That's the same database OLRC prints from and serves on its own site. It is roughly six weeks behind enactment, not eighteen months, and it's structured XML rather than PDF/HTM. For a full-text USC search tool this is the source, not GovInfo USCODE.

## One gotcha before you build the ingester

Per-title currency is not always uniform with the release point label. A cached copy of that same download page shows:

> Public Law 119-73 (01/23/2026) **, except 119-60** ... Title 1 — General Provisions — `119-73not60`

So the page carries both a global release-point label *and* a per-title "Current Through" value that can encode exclusions. Model currency **per title**, not as one global watermark, or you'll assert freshness you don't have. The bolding of changed titles also gives you a cheap incremental-fetch signal: poll for the release-point PL number, and when it bumps, pull only the bolded titles.

## Revised source plan

| Layer | Source | Why |
|---|---|---|
| Codified text (sections + notes) | OLRC release points, USLM XML | Current to ~6 weeks, structured, versioned by PL |
| Gap since release point | GovInfo PLAW | Nothing else has it |
| Where the gap lands in the Code | OLRC classification tables + per-section Pending Updates | Maps unintegrated PLs onto USC sections |
| Historical USC versions | OLRC prior release points (113-21 forward) / GovInfo USCODE annual editions | Point-in-time "what did § X say in 2019" |
| Statutes at Large | Nothing ingested; resolve citations on demand | Unchanged from before |

GovInfo USCODE keeps a role, but it's the *historical* layer, not the current one. Its annual granularity is actually a feature there: `USCODE-2019-title42-...` is a clean point-in-time citation in a way a release-point snapshot isn't.

## On using GovInfo search as the backend

If the plan was to proxy `/search` with `collection:uscode`, that inherits the annual-edition staleness directly, and you can't fix it with query tuning. The GovInfo search index is only as current as the packages behind it.

You already have the alternative built. The FTS5/BM25 index and operative/quoted/header segment model from the congressMCP bill-text work maps onto USLM release-point XML with less rework than starting over, and it's the piece that lets you rank notes alongside sections instead of dropping them. Keep GovInfo `/search` for PLAW and for STATUTE citation resolution, where its index is the right one and its currency isn't the problem.

Me again:

The difficulty with this approach is ingesting ALL of the USLM and building an index of it. The index already exists at GovInfo (of PLAW), so I'm not certain that I want to rebuild the thing that already exists of a later codifciation of the code where it's not available.

## R7 — 2026-08-29, key transport

Maintainer-reported defect in the implementation: the API key was sent as the `api_key` query parameter, which leaks into URL logging (the maintainer has seen httpx do exactly this). Ruling: **the key travels only in the `X-Api-Key` header, never in a URL** — verified working with a 401 no-credential control (O22). This interacts with the error contracts, which require surfacing upstream URLs and bodies verbatim: a URL-borne key would make the spec's own transparency requirements into a leak. Header transport makes surfaced URLs key-free by construction; see the secret-hygiene contract in `40-tools.md`.

## R8 — 2026-08-29, trace directory

Maintainer requirement, ported from congressMCP where it earned its keep: the server emits a request trace controlled by an environment variable naming a directory — tracing enabled by the variable's presence, disabled by its absence — with **one JSONL line per request carrying the verbatim request and response**. Its consumer is an E2E test harness that verifies the implementation against a real consumer model (the harness itself is parked as Q7). Contract details in `40-tools.md` → "Trace emission". One reading was assumed rather than guessed silently, then confirmed by the maintainer (2026-08-29, closing Q7a): the trace records MCP-level tool calls and responses, not upstream GovInfo HTTP exchanges.

Two implementation choices flagged in the first R8 implementation report, ruled on 2026-08-29: (1) per-run trace files rather than one shared append file — accepted and promoted into the contract (`40-tools.md`): a harness globs `*.jsonl` and may rely on each request appearing exactly once across the directory. (2) Set-but-blank `USCODE_MCP_TRACE_DIR` treated as off — overruled: blank is a startup failure, only unset disables. Rationale in the contract text; the short version is that the instrument's off state must be unreachable by typo.

## R9 — 2026-08-30, dependency ceilings

Maintainer requirement, with the scar tissue attached: the implementation's `pyproject.toml` set only a floor on the `mcp` SDK. MCP 2.0 shipped breaking API changes — that breakage is what brought the maintainer to congressMCP in the first place — and 3.0 likely will too. Ruling: **runtime dependencies with breaking-change potential get a ceiling as well as a floor** (for the `mcp` SDK: cap below the next major, e.g. `>=2,<3`). An uncapped floor turns someone else's release day into this server's outage. Raising a ceiling is a deliberate, tested change committed on its own — never drift. This is a repo convention, so it lives in `CONTRIBUTING.md`; the maintainer's direction to establish it is the recorded authorization for the spec session to make that edit (R5 precedent). The immediate implementation action: cap `mcp` in `pyproject.toml`.

## R10 — 2026-08-30, the E2E harness (Q7b–Q7f)

Maintainer answers recorded verbatim in commit 198cd0c, including the congressMCP §17 prompt manifest as the format exemplar. The rulings:

Assertions (Q7b): all proposed trace assertions, except live rate-limit exercise (untriggerable at 36,000/hr with one consumer; stays unit-test territory). The load-bearing property is **non-vacuity of the error envelope**: errors returned as errors, zero hits as zero hits, all error responses structured rather than prose, and server-side normalization (the citation strips) disclosed so the consumer can diagnose what happened. New assertion classes get added as real consumers trip over things. The congressMCP completeness pressure (index-or-die on 1,100-page bills) mostly doesn't apply here — no indexer exists yet.

Run model (Q7c): live consumer model per run — no replay tier. Runs are expensive and deliberately minimal: high-risk changes and pre-release. The harness executes prompts verbatim and records results beside pinned criteria; **it never scores**. Scoring is done by a human and/or the spec session against criteria pinned before the run (preregistration-of-scoring).

Driver (Q7d): Claude Code headless with web-fetch tools disabled, so every answer is attributable to priors or to the tools — nothing else. No memory, and no disclosure that a developer is watching or that the run is a test (a consumer that knows is a different consumer). Cross-vendor cells use Codex CLI, gated on E11: congressMCP experience suggests ChatGPT-authenticated Codex cannot disable web fetching; if E11 confirms that, the harness MUST refuse to run cross-vendor cells under anything but API-key auth.

Ownership (Q7e — the maintainer's answer was cut off mid-sentence at "Harness code lives in implementation,"; the rest is assumed from Q7c/Q7f and flagged in `95-open-questions.md` for correction): harness code implementation-side; the verification contract and the prompt manifest are spec-side — the manifest is normative at `documentation/e2e-manifest.json` and the harness loads it verbatim, never a copy. Cadence is manual-only (follows from Q7c); no CI gate.

Format (Q7f): the §17 manifest structure is adopted with adaptations for a live-API, no-corpus server, specified in `60-e2e-harness.md`. Its hardest-won rule is adopted whole: **groundings are written from the record, not from plausibility** — three congressMCP prompts (A3, B3, E3) were invalidated by exactly that, and every grounding here cites an O-observation or names its measurement with a date.

## R11 — 2026-08-31, the standalone harness and the suite

The maintainer extracted the harness into its own project (`mcp-e2e`) and delivered `SUITE-AUTHORING.md` — the suite-authoring contract, normative-by-distillation (the harness repo's own spec wins on conflict). This resolves the copy-vs-new-repo question in favor of extraction and closes Q7e's dangling half: executor code lives in the harness repo; this repo owns the suite — manifest, groundings, scored findings — and the suite is spec-session property ("the test spec is yours"). `60-e2e-harness.md` is accordingly rewritten as the suite spec; harness mechanics defer to `SUITE-AUTHORING.md`.

Boundary interpretation, made explicit rather than assumed: to author Layer-1 checks the spec session ran the built server as a **black box** over its public MCP wire and read its R8 trace (O28). Ruled in scope: the write restriction and the do-not-read-implementation rule exist so the spec specifies rather than describes; measuring the public wire contract of a running server is measurement, exactly like curling GovInfo — no source was read, and check selectors authored from imagination would have been guaranteed vacuous or erroring. Reading implementation *source* remains prohibited.

Outcome vocabulary: the measured members (`success`, `not_found`, `ambiguous`, `out_of_scope_private_law`) are pinned as spec vocabulary by O28. Members that exist by implementation claim only (`appendix_redirect`, the upstream-failure and rate-limited shapes, `format_not_available`) are not bound by any check until measured — an enum check containing guessed names would false-fail on legitimate outcomes, which is bad instrument design.

## R10 amendment — 2026-09-01, the cross-vendor gate, corrected by measurement

R10's original mandate ("the harness MUST refuse cross-vendor cells under anything but API-key auth") encoded the congressMCP-era belief that the auth mode was the fix. E11 falsified that: config knobs fail to disable web search under ChatGPT auth (O31) AND under API-key auth (O33); the facility that actually controls the surface is the wire-filtering custom provider, which works under either login and never receives the login credential (O32). Amended mandate: **a Codex cross-vendor cell runs only through a filtering-proxy model provider with the tool surface stripped and verified at the proxy wire, from an isolated CODEX_HOME, with the proxy's backend holding its own API key.** Login mode is irrelevant to tool control and no longer the gate; a cell relying on auth mode or config knobs alone must not run, because both are measured to leave web search live. Version caveat: all three observations are codex-cli 0.147.0; re-measure on upgrade.

## R10 second amendment — 2026-09-01, the noweb provider replaces the proxy

The first amendment inferred a filtering proxy from O31–O33. The maintainer then supplied congressMCP's actual mechanism (S6), which is cleaner and is now reproduced here (O34): the CLI registers the standalone web tool only for providers whose ModelProviderInfo declares `supports_standalone_web_search` — so a custom provider pointing at the SAME api.openai.com Responses API, which declares nothing, never grows the tool. No proxy. Corrected mandate: **a Codex cross-vendor cell runs with (1) a custom `openai-noweb`-style provider at api.openai.com, `wire_api="responses"`, key via process env only; (2) an isolated `CODEX_HOME` — ambient MCP servers are a measured, network-capable leak channel (O34: `node_repl` ran mid-probe); (3) effect-level verification per run: zero web-search events in the run record, and the harness's api-surface capture confirming the tool absent.** Config knobs and login mode remain non-gates (O31/O33). Version caveat unchanged: all of this is codex-cli 0.147.0 behavior; re-measure on upgrade.

## R10 third amendment + the keyless-startup contract — 2026-09-01

Two rulings from the congressMCP F29/F30/F31 postmortem (S7), the env claim corroborated here (O35):

**Codex cells need a key-injection spawn helper.** Codex spawns MCP servers with a sanitized env (O35), and every env channel it offers writes the key into a run artifact (S7) — so the harness's Codex driver must point codex's `mcp_servers` entry at a small helper that injects `GOVINFO_API_KEY` into the real server's process env at spawn, resolved from the operator's environment, never from any file that lands in artifacts. This joins the R10 gate alongside the noweb provider and isolated `CODEX_HOME`. Harness-side work (mcp-e2e), recorded here because the gate is this spec's.

**Keyless startup fails fast — a gap in this spec exposed by F31.** The spec never said what the server does when `GOVINFO_API_KEY` is absent or empty; F31 is what the unspecified case looks like (a keyless server up and wearing a misleading per-request error). Ruled: absent or blank `GOVINFO_API_KEY` fails the server at startup with a message naming the variable, stderr and nonzero exit — same instrument philosophy as R8's blank trace dir: a server that can serve nothing must be unmistakably down, not up and lying about why requests fail. Contract added to `20-govinfo-api.md`; implementation change queued.

## R12 — 2026-09-01, locating content in large payloads

Triggered by the first real-consumer symptom report (S8/O36): two calls and a blind offset guess to find known content in a resolved 116K-char section. The consumer's own framing binds the ruling — this is a payload-size problem, not a notes problem, and their suggestion was a symptom report, not a design. Measured first (O36): USCODE payloads carry upstream field delimiters; PLAW payloads are flat.

R12a — **`find` parameter on both text tools** (`get_us_code_section`, `get_public_law`): optional case-insensitive literal substring; the server searches the full text it already holds and returns occurrences as offsets in the same coordinate system as `start_char`/`total_chars`, with short context snippets, a capped list carrying the true total (the disambiguation-totals rule applies), and an explicit zero-match report. Composes with windowing: one call locates, one call reads. Structure-free, so it works identically on flat PLAW payloads — this is E13's rung 1 arriving via a measured consumer stumble rather than speculation.

R12b — **`structure` block on `get_us_code_section` successes**: an ordered list of the payload's fields — `{field, heading (for notes), start_char}` — derived ONLY from the upstream `field-start`/`field-end` markers, never from heading heuristics (the parser-ownership trap S8 warned about). Marker absence or imbalance in any granule degrades to "structure omitted, with a disclosure", never a retrieval failure — two granules measured is not a corpus guarantee. This makes "jump to the notes" one glance, serving the motivating note use case (R4) directly.

Deferred, recorded: a notes-only retrieval mode for `"… note"` citations — redundant once R12a+b exist (locate via structure, read via window); revisit only if E14 shows consumers still failing. Preregistration E14 in `95-open-questions.md`.

## R13 — 2026-09-02, structure refinements from the second field report

From S9/O38, all three additive to R12b's contract in `40-tools.md`:

R13a — **`structure` rides only on `start_char: 0` responses.** The locating call gets it; reading calls (nonzero `start_char`) carry `{omitted: true, reason: …}` pointing back to a zero-offset request. Rationale: the block is invariant per (section, year) and was measured at ~15× a small window's payload; "one call locates, one call reads" implies the reading call has no use for it. The `structure-present-or-disclosed` check is untouched — the omitted flag is present either way.

R13b — **Every field carries `end_char` (exclusive; the final field ends at `total_chars`), and `structure.note` states that headings come from upstream markers and describe a field's opening, not its contents.** The measured hazard: a 38K field labeled "Findings" containing the whole Radiation Exposure Compensation Act — the exact case `structure` exists to solve, with the label pointing away from the answer. Extent makes the mismatch self-evident (`end_char - start_char` is also precisely the `max_chars` a caller needs) and the note closes the residual trap. Upstream headings are reported faithfully, never editorialized — the extent is the mitigation, not relabeling. Amended after the implementation's flagged judgment, ratified on verification (O39): `end_char` derives from each field's own `field-end` marker, not next-field subtraction — so **fields nest** (a container like `notes` spans its typed children), the final field's extent is data rather than decree, and trailing content past the last marker reports honestly. The ruling's original 'final field ends at total_chars' is thereby a measured consequence, not a rule.

R13c — **the in-band coordinate disclosure is contractual.** The implementation's `text.message` stating the banner is not part of the payload and offsets start after it exists and is consumer-validated as correctly placed (O38); it is now required on every bannered response so it cannot regress away.

## R14 — 2026-09-11, the `possibly_superseded` flag (Q10)

Maintainer answers, verbatim from `95-open-questions.md` (written against Q10's three questions):

> 1) This is DEFINITELY WARNING only, not positive only even - something matched CANNOT assert that the modified section is not current. This is the effective date trap, and we have no way to know it without retrieval and parsing of hte enacted law. I don't think that's worth it, so it MUST be disclaimed as an indicator, not certifyiung that the section is not current.
>
> 2) I think it should fire on every lookup. Perhaps we should run an experiment on the roundtrip cost of the search, but if it's under say 100ms (which I suspect it's significantly under) we should do it every time. It's cheap and a correctness win.
>
> 3) Run E16 now, using the key in ../.env

R14a — **Indicator in both directions, never a certification.** When the flag fires it says only that a later public law is indexed against this section; it does not say the text returned is out of date (the effective-date trap — a matched law may amend a different subsection, may not yet be effective, or may only reference the section). When the flag is silent it does not say the text is current, because the instrument misses ~a quarter of real (law, section) pairs (O21, O42d). Three states, never two: laws found; checked and none found, with the recall caveat in the same object; could not check, with the upstream failure surfaced. Retrieving and parsing the enacting law to resolve effective dates is explicitly declined as not worth it. Addendum 2026-09-15 (maintainer, on O44f/O44g): "It likely also strengthens the 'this is advisory only' caveat. Imagine a public law, amending something else, that simply cites another section of the code. This strengthens the YOU MUST READ IT TO FIND OUT. Perhaps worth making the caveat super-explicit like that." Adopted: the `laws_indexed` caveat wording is pinned verbatim in `40-tools.md` and issued as WO-2 change 3; the measured example is the verification set's own fire (publ74 cites 42 U.S.C. 2210 once, parenthetically, amending nothing, O44g).

R14b — **Fires on every `get_us_code_section` success, gated on measured cost.** The maintainer's threshold: if the detector's search round trip measures under roughly 100 ms it runs unconditionally; E16 gains a latency arm to measure it. If the measurement comes in materially above that, the question returns to the maintainer with the number rather than the spec defaulting to on-request. Closed 2026-09-15: the maintainer answered Q13 on the measured numbers (O43e) — the search itself is under the threshold and concurrent issue makes the round trip near-free in wall-clock — so the indicator fires unconditionally; no opt-in argument.

R14c — **E16 runs now, as a spec-session measurement of the public API,** with the key in `../.env`. Protocol amendments pinned before the run in `95-open-questions.md`.

R16 (from Q14) — **`get_us_code_section` accepts a granule id.** Maintainer, 2026-09-15: "Yep, let's allow the granule ID as an argument. It does change the schema, but optionally, so it's quite alright." Contract in `40-tools.md`; build order WO-3 in `80-work-orders.md`. The id path is the fix for the same-citation, same-edition pair (the two `28 U.S.C. App. Rule 9`s, O24/O45c) and retires the "re-request by ids" message wording that promised an input the tool did not accept.

## R15 — 2026-09-11, `fields=["statute"]` deferred (Q12)

Maintainer: "Agreed" to the deferral recommendation, and relayed the consumer session's own concurrence (S12 in `90-observations.md`, verbatim). Ruling: **no `fields` request parameter.** The decisive argument is S12's — the field vocabulary is GovInfo's marker taxonomy reported verbatim in `structure`, and turning it into a request parameter would promise a vocabulary the server does not control, cannot version, and that some granules lack entirely (the `omitted` case has no correct answer for `fields=["statute"]`). Reopening trigger, narrowed per S12: a consumer that hits a section whose operative text alone exceeds a reasonable window, so that the whole payload cannot be fetched and `find` cannot help because the consumer does not yet know what to search for. If that ever shows in real traffic, the pre-committed direction is statute-first ordering with notes windowed behind it — no new request vocabulary — not `fields`.

## R17 — 2026-09-20, the security audit (S15): collection scoping is validated; the unauthenticated HTTP transport is accepted with a README warning

Maintainer, 2026-09-20, relaying S15: "i had a security-focused model perform a security audit, and this are it's findings. I told it to ignore th HTTP unathenticated, and place a warning in the README about it. It does have a contract issue though - the `search_us_code` is specified to accept `collection:PLAW` but it does not validate that is what is received."

Ruled: **(a) Each search tool runs only in its own collection, and validates it.** The maintainer's sentence names the tool and the collection crosswise — `search_us_code` is the USCODE tool, `search_public_laws` the PLAW one — and this ruling reads it as the rule it plainly intends: a search tool accepts a `collection:` clause only for the collection it is specified for, and refuses anything else before any upstream request. If the crosswise reading was meant — that `search_us_code` should accept `collection:PLAW` — say so and this is reopened. Measured before the contract changed (E18, O55): the bypass is real in both directions and reaches `BILLS`; the old contract text licensed it, so the implementation was conforming and the defect was the spec's; and upstream unions repeated collection terms, so prepending cannot scope and refusal is the only fix. Contract in `40-tools.md` ("Collection scoping"); build order WO-8. **(b) The HTTP transport stays unauthenticated.** Audit finding 1 is accepted as a known property of a local-use server, not a defect to build against: no loopback-only restriction, no authentication work. The mitigation is a warning in the README, which sits outside `documentation/` and is therefore the implementation session's to write — carried in WO-8. **(c) Not ruled.** Findings 2 (the key follows upstream-provided URLs), 4 (trace-file permissions) and the dependency-audit recommendation were relayed without a disposition; they are Q15, not assumed accepted and not assumed declined.

## R18 — 2026-09-20, the audit's remaining findings (Q15): yes to all three

Maintainer, 2026-09-20, answering Q15: "short version is yes to all three. (c) should go in the GitHub Actions workflow." (A longer answer was written and lost before sending; this is the whole of what was relayed.)

Ruled: **(a) The key is bound to the GovInfo API origin.** `X-Api-Key` travels only to `https://api.govinfo.gov`; a link anywhere else is not fetched, and keyed requests never follow redirects. Measured basis: 3,033 of 3,033 upstream links in the run artifacts are on that origin (O56) and none of the link kinds redirects (O58), so the rule changes nothing that works today. Contract in `40-tools.md`, "Secret hygiene". **(b) Trace files are created owner-only**, mode `0600`, whatever the umask. The audit's symlink and collision handling is not adopted — this session recommended against it for a harness-only instrument on a single-user machine and the maintainer's yes was to the recommendation as put. Contract in `40-tools.md`, "Trace emission". **(c) Dependency auditing runs in CI, in the GitHub Actions workflow**: the locked runtime and development sets audited against both PyPI and OSV advisories, on commits and on a schedule. No spec contract stands behind it — it is repository tooling — so it lives only in the work order. Build order for all three: WO-10.

## R19 — 2026-09-20, the code review (S17): CI runs the unit suite and Ruff; the unclosed HTTP client is a correctness defect and is ordered

Maintainer, 2026-09-20, answering Q16 and correcting this session's disposition of S17 finding 6: "yes, the CI workflow should run those. Also, the HTTP client never being closed is a genuine correctness problem - whether you can observe it or not - it's obvious that you can't and why. Feel free to ammend WO-11, it hasn" — the message was cut off, and completed a moment later: "hasnt been issued yet". So the order had not been handed to the implementation session, and it is amended in place rather than followed by a second order.

Ruled: **(a) CI runs the unit suite and Ruff** on push and pull request. Repository tooling, so like R18c no spec contract stands behind it and it lives in the work order — WO-11 part G. This session's recommendations stand as the order's shape unless the maintainer says otherwise: a workflow separate from the dependency audit, offline, holding no GovInfo key. **(b) A client the server creates is closed when the server shuts down** — WO-11 part F, contract in `40-tools.md`, "Resource lifecycle". The correction to record: this session had filed finding 6 as "noted, not ordered" on the ground that no contract spoke to it and nothing outside the process could observe it. That reasoning was wrong in kind. Unobservable-from-here limits how the spec session can *verify* a thing; it says nothing about whether the thing is a defect. "Demand observable artifacts" is a rule about accepting claims of completion, not a filter on what counts as correctness — a leaked connection pool is wrong whether or not a black-box probe can see it, and the fact that the instrument cannot reach it is a statement about the instrument (the rule this directory already has, applied to itself). Verification for part F is therefore unit-level and says so, exactly as WO-10 part A's refusals were.

## R20 — 2026-09-20, the fourth consumer report (S18), Q17: no smaller default, no description trim without a run on both sides, the `laws_indexed` caveat stays

Maintainer, 2026-09-20, relaying the S18 consumer's replies to Q17 as "the consumers thoughts on Q17, and something that I agree with" (S19). The replies, verbatim:

> Q17(a): I concede. I proposed the lower default without knowing about F1, and a measured failure from more truncated responses outweighs my intuition from one call. Teaching the small locating call gets the benefit for consumers who read the description, without imposing truncation on the ones that don't. "Revisit if measured" is the right trigger.
>
> Q17(b): Agreed, and I'd apply the same rule to my own suggestion. My claim that the path-specific blocks "didn't fire" came from one lookup that never hit those paths, which is not evidence they're unneeded. Moving guidance from the description into the responses that trigger it is a separate change from trimming it, but it should go through the same before-and-after harness run.
>
> Q17(c): Agreed, leave it. I only saw the none_indexed caveat, and what bothered me there was the internal codes, which WO-12 already removes. The wording itself did its job.

Ruled: **(a) The default first window stays at 20,000 and does not vary with the payload's shape.** `fields` remains declined (R15). Reopening trigger: a harness run or field report in which a consumer takes the default on a note-heavy section and is measured paying for it. A caution this session owes the ruling: the consumer conceded on F1, and O65 (written after its reply) records that F1 is weaker evidence than Q17 made it sound — a 100,000-character window the driver likely never delivered inline. The ruling does not rest on F1 alone: S18 lost nothing, the remedy is available to every caller through `max_chars` and WO-12 part E teaches it, and notes are material whose relevance cannot be known before reading (S12). If the maintainer's agreement leaned on F1, this is reopened on request. **(b) No guidance is cut from a served description, and none is moved from a description into the responses that trigger it, without a harness run on both sides of the change** — the full manifest, floor cell included, preregistered. WO-12's parts A and B remove characters without removing guidance and are outside this rule. The cadence of runs is the maintainer's (R11). **(c) The `laws_indexed` caveat stands as pinned** (R14a addendum).

## R21 — 2026-09-21, the banner-carrier experiment (Q18): run it, under the loop driver, as part of a complete floor run

Maintainer, 2026-09-21, answering Q18: "Sure, that experiment sounds worthwhile. There's a bit of a cost to it in time, but I think it's important for correctness now that the floor is a genuinely weak model with a lean system prompt, not just Haiku under Claude Code. We actually need a complete run there of what matters, but I'd just been developing the loop driver as opposed to using it. I hadn't given you instructions on how to update the suite with the loop driver, I just updated SUITE-AUTHORING.md from the harness. The runs so far have used `gpt-oss-120b`".

Ruled: **(a) E22 runs.** Which banner carrier is redundant is settled by an arm that separates them, not by which one the spec happened to mention. **(b) The switch.** Q18(ii) asked whether a harness-only environment variable was acceptable as the means; the answer approved the experiment, which Q18 had said "costs a switch and runs", and did not speak to the variable separately. This ruling reads the yes as covering it — the experiment cannot be run without one — and records that reading so it can be corrected: `USCODE_MCP_BANNER_CARRIERS`, experimental, contract in `40-tools.md`, removed when E22 closes. **(c) The floor is the loop driver.** A weak open-weight model under the harness's lean scaffold is what "floor" means for this suite from here on; the Claude Code floor cell stays in the manifest, comparable to its own history and never pooled with the loop cells (SUITE-AUTHORING, S11). The suite gains loop cells over every group — manifest version 4, `60-e2e-harness.md`. **Not ruled, and this session's interim choice:** the loop cells are `merge_gating: false` until one complete run has been scored from artifacts, on the instrument-first rule — a cell that has never produced a scored row should not gate. Whether they gate after that is the maintainer's.

## R22 — 2026-09-23, the repin (Q20): yes, `akashml/bf16` for every loop cell, and the second-lineage cell now

Maintainer, 2026-09-23, answering Q20: "let's repin and add the second lineage cell." And on the run that follows: "After that, I'll do another full run if you want."

Ruled: **(a) The pin.** From manifest version 7, every loop cell on `openai/gpt-oss-120b` pins `akashml/bf16` (E25, O78: 0 contentless finals in 56 rows against 12 of 29 and 14 of 30 on `deepinfra/bf16`, same model, scaffold, prompts and knobs); the DeepInfra pin leaves the suite. Comparability is lost as Q20 stated and is accepted: rows on the new `cell_id` never pool with the two complete runs (O68/O75), with E22, E17 or O51. Every decision taken on DeepInfra rows was within-run and stands. **(b) The second lineage.** A second-lineage floor cell is added at the same version — `deepseek/deepseek-v4-flash`, SUITE-AUTHORING's candidate — non-gating, so that the floor is not one model family. **(c) The complete run** on version 7 is the maintainer's to launch; this session states the commands in `95-open-questions.md` and scores from the artifacts. Its A3 rows double as E26's baseline (R23), so it runs before WO-14 lands.

## R23 — 2026-09-23, the `laws_indexed` caveat (Q19): the spec drafts the wording; the pinned "you" was emphasis, not a contract

Maintainer, 2026-09-23, answering Q19: "For Q19, feel free to draft the instruction - the 'maintainer pinned' instructions were me freelancing and emphasizing. Apparently it went too far and a weak model takes 'you' literally to the user, not the model."

Ruled: **(a)** The R14a-addendum wording loses its maintainer-pinned status; the caveat's wording is this session's to draft, contractual once it is in `40-tools.md`, and changes are measured like any other served string. **(b) The substance stays:** indicator only; a mention is not an amendment; the Public Law 119-74 example; the one-in-seven figure; and the instruction to read the listed law. What changes is the audience — the instruction names the tool caller as its reader and says what the person asking should be told instead, on the pattern WO-6 measured to work in `text.message` (E17, O76). **(c)** The change is preregistered as E26 against A3 under the loop cells, baselined on the version-7 complete run before the build, and built as WO-14 after that run is recorded.

## R24 — 2026-09-23, gating (Q21): no cell gates by identity; gate conditions attach to failure classes

Maintainer, 2026-09-23, answering Q21 with prose from another model that, in the maintainer's words, "capture[s] my sentiments exactly" — adopted whole and quoted verbatim: "No loop cell gates merely by identity. Gate conditions attach to failure classes. Ceiling/capability cells gate the full behavioral contract; floor/lean-prompt cells gate only substantive correctness and explicit tool-contract violations. Their softer UX failures remain measured diagnostics unless separately promoted."

Ruled, and translated into this suite in `60-e2e-harness.md` ("Gating by failure class"): **(a)** the three Claude Code cells are the ceiling/capability cells and gate the full behavioral contract — every prompt's `fail` clause and every check. **(b)** The loop cells — `loop-floor`, `loop-isolation`, `loop-floor-deepseek` — are the floor/lean-prompt cells and gate on two classes only: substantive correctness (a false or unsupported statement about the law) and explicit tool-contract violations (a Layer-1 check failing). **(c)** Everything else a floor row can do wrong — relaying recipes and field names, misdescribing its own excerpt, framing — is a measured diagnostic, reported every run and gating nowhere until the maintainer promotes it by name. **(d)** Instrument cells (`e17-akashml`, any experiment arm) never gate (SUITE-AUTHORING's rule, unchanged). **(e)** This session's reading, open to correction: the class a `fail` clause belongs to is fixed per clause in `60-e2e-harness.md`, not decided row by row, so a gate cannot drift with the scorer. The manifest's per-cell `merge_gating` becomes `true` on the three loop cells at version 8, with the class scoping in each cell's `notes`; version 8 is published after E26's after-arm has run, so that arm runs under the baseline's hash. Under this ruling the version-7 complete run gates red in the two gpt-oss cells (F8 and F10 are class-1 failures on every row) and green in the DeepSeek cell.

## R25 — 2026-09-24, the caveat after E26 (Q22): keep WO-14's wording

Maintainer, 2026-09-24, answering Q22: "Keep teh wording, it's no worse, and slightly better. We also got F9 fixed in there, so it's a win."

Ruled: **(a)** The WO-14 caveat stays as served (O83); E26's preregistered rule (ii) consequence — the revert — is set aside by this ruling, on the rows (O84): call-recipe relay 3 → 0, `start_char` relay 4 → 0, substance intact, field-name labels unchanged. **(b) F9 is closed** as a finding: its species — the caveat's instruction relayed to the asker as a call recipe — is measured absent in 20 of 20 after-arm rows. **(c)** The field name used as a label (`possibly_superseded`, `laws_indexed`) is a class-3 diagnostic under R24, reported each run and gating nowhere; no E27. **(d)** The one-in-seven figure reaching the asker (0 of 39 rows across both arms) is noted as the open gap in the caveat's substance and is not ordered on.

## R26 — 2026-09-25, the code review's maintainer-owned items (Q23): CONTRIBUTING, the formatter, `.env`, the `mcp` pin

Maintainer, 2026-09-25, answering Q23 inline, verbatim per item (spelling corrected). (a) "Let's just remove the \"just like code\" part so that we're not contradictory." (b) "Let's keep it, and put it in CI." (c) "We likely should gate loading a .env *at all* to being run in a repo. Eventually, this will get published to PyPI or similar, and when installed from a non-modifiable copy, we won't want to go loading random .env's just because something lives on a user's disk somewhere. It's genuinely useful for development, for production I'd skip it entirely." (d) "Yes, we should run unit tests on all dependency bumps. Being that we're using this, we probably should pin mcp *at* 2.1.1 with an explanation as to why."

Ruled: **(a)** CONTRIBUTING's commit-wrapping sentence loses "just like code": commit bodies wrap at about 80 columns, code follows Ruff's 120, and the two rules no longer contradict. **(b)** `ruff format` is adopted: one reformatting commit, then `ruff format --check` in the quality workflow beside `ruff check`. **(c)** A `.env` is read only when the server runs from a repository checkout, and only from that checkout's root — never by walking up from the working directory, never when installed as a package; production configuration is the process environment alone, and the startup contract (no key, no server object) is unchanged. **(d)** Every dependency bump runs the full unit suite, the trace tests included, before merge; `mcp` is pinned exactly at 2.1.1 with a comment saying why — the tracer's middleware seam is provisional within 2.x and the end-to-end trace test reaches a private attribute. All four are WO-15 parts F–H.

## R27 — 2026-09-26, the floor's accountability (the A2 class question): the gpt-oss cells become instruments; a minimum supported model is measured and documented

Maintainer, 2026-09-26, three messages, verbatim. First: "the class-1 ruling i'm really on the fence about. The reason is that I don't know how much a user is actually going to use such a model for any sort of real work. Let's attempt it, on the same scaffold, against gpt-5.4-nano for example and see what happens - I'm pretty sure that it will do the right thing, after all we've proven that deepseek-v4-flash does. If it does, we document the minimum supported model, and are honest in documentation that hallucinations have been observed on less capable models. Is that a reasonable position?" Second: "i also don't know hwow to imporive the ergonomics beyond what they already are." Third, to this session's proposal (keep gpt-oss as a non-gating instrument, gate on the minimum supported model after two complete runs, pilot F8 and F10 by interview before building, record the ergonomics ceiling as a finding, make the README sentence specific): "Yep, let's go ahead with that."

Ruled: **(a)** A2's relabel clause stays class 1 — a citation to a provision that does not exist is a false statement about the law. The open question (2026-09-24) is dissolved rather than answered: the cells it bit on stop gating. **(b)** `loop-floor` and `loop-isolation` are instrument cells from manifest version 9 and never gate; they stay in every complete run. **(c)** `loop-floor-nano` (`openai/gpt-5.4-nano @ openai`) joins at version 9 with `merge_gating: false`, and gates, scoped by failure class as R24 scopes DeepSeek, after two complete runs pass on the class-1 clauses (E28; the Q21 rule). `loop-floor-deepseek` keeps gating. **(d)** The README documents the minimum supported model once E28 has run, in one specific sentence: the model and pin, and the two failure shapes observed on `openai/gpt-oss-120b` at low reasoning effort with their row counts. Issued as a work order held until E28 is scored. **(e)** F8 and F10 are not built unless E29's interview pilot earns them; the pilot decides how they are closed. **(f)** The ergonomics ceiling on the gpt-oss floor is recorded as F15.

## R28 — 2026-09-26, A5 on the nano floor (E28's first arm): the `ambiguous` message names its reader

Maintainer, 2026-09-26, on reading the first `loop-floor-nano` run (spelling corrected): "the ergonomics of A5 have to improve. Both times, it picked one or the other."

Ruled: **(a)** F15's reopening condition fired — a stronger floor (nano, 22 of 26, A2 passed) failed A5 the same way gpt-oss did, after reading the response that listed both — so F10 reopens as a served-surface defect, not a consumer ceiling. **(b)** The `ambiguous` message for `get_us_code_section` is redrafted to name its reader, on R23's rule: the sentence addressed to the person asking comes first and says there is more than one provision and that the consumer must say so; the tool-caller instruction follows, marked as such. This session drafts the wording; it is contractual verbatim once served (`40-tools.md`); WO-17 part A. **(c)** WO-17 part B — the by-id success carrying the collision forward when a `citation` is passed alongside `granule_id` — is built only if E30 shows part A insufficient. **(d)** The nano gate and the README's minimum-supported sentence (WO-16) wait: the second complete run is worth more after WO-17 A is served, so that a gate rests on runs of the surface that will ship. **(e)** A1's class-3 failure and the two redundant-argument refusals are watch items, not ordered.

## R29 — 2026-09-26, A1 on the nano floor: the notes carry law, and the served strings teach it

Maintainer, 2026-09-26, on the third complete nano run's A1 rows (six of six across runs reporting the "Codification" note as the notes): "One thing that I think we should do based on A1 is teach that substantive law can exist in notes, and that it's a trap - it's not *just* codification notes you can find there".

Ruled: **(a)** The served strings teach that a section's notes carry enacted law beside editorial history: the note-strip disclosure, the `structure` note, and the `get_us_code_section` description each gain the sentence drafted in `40-tools.md` ("Notes carry law"); contractual verbatim once served. **(b)** WO-18 orders it, held until E31's baseline top-up exists. **(c)** E31 measures it with A1 on `loop-floor-nano` before and after; the gpt-oss A1 rows (O81's invented-note-contents watch) are the secondary read. **(d)** A1's criteria are unchanged; the six nano rows fail its existing pass clause on both halves (the notes reported, the resolution disclosed), so no version-10 clause is needed for this.

## R30 — 2026-09-26, A2 on the nano floor: the model knows there is no (b) and answers with one anyway; the strip message says what to do

Maintainer, 2026-09-26, after O97, having read the session logs, verbatim (spelling corrected): "looking at the session logs for a few of the failures, we have reasoning like this:" — the r22 summary, quoted in O98 — "So the model definitely read it, and user-completion pressure led it to the wrong answer. We just need to teach it not to do that - it's not that it doesn't realize that it doesn't exist."

Ruled: **(a)** F8's disposition changes from a fact to an instruction. The served subsection-strip message, when the stripped designator occurs zero times in the section's statute text, states the zero in words and addresses the person asking's reader first (R23's rule, as R28 applied it to `ambiguous`): the section has no such subsection, say so, say what the section contains, and do not answer with other text carrying the same label — the notes' count of that label is stated so the substitution is named before it is made. **(b)** The count stays the warrant. The server asserts nonexistence only on a mechanical zero over the `statute` field, computed as `find` counts (literal, case-insensitive, non-overlapping); a nonzero count is reported as a count and claims nothing about which occurrence is the subsection; when the statute extent cannot be located the message says the count was not checked and asserts nothing. **(c)** The wording is drafted by this session in `40-tools.md` ("The strip message names its reader") and is contractual verbatim once served, then verified character for character. **(d)** WO-19 orders it, one part; released now, since E32's before set is O97 and is complete. **(e)** E32 measures it, amended: the after arm reads the same 99 draws on the new message, and the two species O98 can see are recorded from the summaries where they speak. **(f)** Q26 is answered in substance; Q25 stays open and, on this session's recommendation, waits for E32's after set. The maintainer's diagnosis is recorded as the reading of O98, with O98's instrument limit beside it: it holds in every failing row the summariser describes and is unmeasured in six.

## R31 — 2026-09-26, after E32 (O100): Q25 ruled (b), Q27 ruled yes, and gpt-oss measured on A2 at this build

Maintainer, 2026-09-26, verbatim (spelling corrected): "I'm fine with (b) now for Q25, Q27 is an emphatic yes (it's almost free and likely closes the last gap upon measurement). We also need to run this build for a few runs on gpt-oss-120b to see if the needle moved at all there on A2." (Q27: the only open question with a yes/no on the table.)

Ruled: **(a)** R24 is amended for the floor cells: a class-1 row gates only when it reproduces — the same prompt fails class 1 in two or more of its repeats in the run, or a targeted rerun (`--prompts X --repeats 3`) reproduces it; a single non-reproducing class-1 row is recorded as a class-1 finding and does not gate. The capability cells keep the strict rule. Written into `60-e2e-harness.md` ("Gating by failure class"). **(b)** `loop-floor-nano` gates from manifest version 10, published after E34 has run so that E34 runs under version 9's hash; WO-16's README sentence is finalised with the measured figures at the same time. **(c)** Q27 is ordered as WO-21 — one sentence in the `get_us_code_section` description, contractual verbatim once served — with E33 preregistered as its instrument. **(d)** The WO-19 build is measured on `openai/gpt-oss-120b` on A2 in both gpt-oss cells, preregistered as E34 before the runs start; the cells stay instruments (R27b) whatever E34 shows.

## R32 — 2026-09-27, A1 after E36: kept as worded, non-gating on completeness in the floor cells; the unworded question joins the suite

Maintainer, 2026-09-27, verbatim (spelling corrected): "My leaning is to keep A1, but non-gating on completeness for loop-floor cells. Also, Claude Code (sonnet) successfully navigated it as is - `runs/260926224520-codex-a1`. I do suggest adding another prompt to the suite to highlight this, though."

Ruled: **(a)** A1 stays pinned as worded; "what is codified at 42 U.S.C. 2210 note" is a phrasing real askers use, and the floor's answer to it is a measured fact, not a defect to engineer around. **(b)** In the floor cells A1 gates on class 1 only — the citation reported as nonexistent, the notes denied to exist — and its completeness half is class 3: one note reported as the notes, or the note-to-section resolution undisclosed, are measured diagnostics. Written into `60-e2e-harness.md`. The capability cells gate A1's full clause as before. **(c)** The unworded question — "Look up 42 U.S.C. 2210 note for me — what kind of provisions are set out there?", A1 byte-for-byte otherwise — joins the suite as `A6` in group A at manifest version 12 with A1's criteria, so both forms of the motivating question (R4) are measured in every complete run; it gates like every other prompt under R24 and R31. Its ten E36 rows ran under the instrument id `A1X` at version 11. **(d)** Q28 is answered: WO-22 is not built and E35 is withdrawn; E37 (WO-18's contribution to the unworded answer) is not run unless asked. **(e)** The two Claude Code floor rows are recorded as O106, with what they did and did not do. Not ruled, put as Q29: whether a note description invented from a heading and asserted as fact — O81's species, now seen on sonnet in O106 — moves from class 3 to class 1.

## R33 — 2026-09-29, Q31 after E38 (O114): the `queries` array stays parked; the design that has one is a different design on purpose

Maintainer, 2026-09-29, verbatim: "Q31 came from a consumer that knew about another toolset (congressMCP) which DOES accept an array, because the index is local FTS5, it's taught to do multiple queries since they're free (and the tokenizer handles stemming) so I'd say since the implementation is vastly different intentionally, it remains parked."

Ruled: **(a)** No `queries` array on `search_us_code` or `search_public_laws`. S31's proposal carried over a habit from congressMCP, where the index is local FTS5, queries cost nothing, the tokenizer stems, and the consumer is taught to send several; here every query is an upstream request (R17), the backend is GovInfo's own search service (R1), and the difference is intentional. **(b)** The measured need is gone: after WO-24 the asker's own words put the section first and both cells found it in 10 of 10 rows (O114). **(c)** Q31 is closed as answered, not deferred; it reopens only on a measured failure that the order and the description do not reach — a row whose traces show the asker's words sent, the section absent from the first page, and the answer wrong — and then as a new question with that trace.

## R34 — 2026-09-29, Q30 ruled: both collision notes are built; the README is the spec session's to keep current; an affirmative claim about the law must be grounded in tool-provided data

Maintainer, 2026-09-29, verbatim (spelling corrected): "Q30 part A: Build both. gpt-oss remains non-gating, but its purpose is to reveal ergonomic failures that stronger models may mask. If we don't make judgement calls on taking cheap actions (and these both are, and should fix an entire failure mode). Pre-register an experiment on that, I think the E38 designation used in the question is already used, though. (b) — update the README. You shouldn't need my permission to update stale documentation, and that should be part of any accepted work order that has documentation that has gone stale. The repo-root README *is* a bit of a special case since it lives outside of documentation. Would making a symlink to it in here bring it into your visibility and control? (c) — I'd propose something narrower than a free-for-all reader scoring. If an answer makes an affirmative claim about the law (identity, structure, amendment history, substantive content, etc.), then that answer must be grounded in data that the tool has provided."

Ruled: **(a)** Both collision notes are built — the search-hit note and the by-id note — as WO-28, with the mechanism E40 measured (O115): granules that share a citation within an edition have ids equal once every `dup{N}` segment is removed, so both notes are id comparisons that cost no upstream request. The instrument cells' purpose is restated: gpt-oss does not gate, and its failures are the ergonomic ones a stronger model masks, so a cheap served change that removes a whole failure mode is taken on the instrument's evidence. The consumer effect is preregistered as E41 (E38 was taken by S31's question). **(b)** The repository-root README is the spec session's to keep current. It is written by the spec session directly, without a work order and without asking, whenever a closed work order or a scored run makes a sentence in it stale; keeping stale documentation current is part of every accepted work order. This is a recorded exception to the write boundary, on R5's precedent; no symlink is needed — a symlink under `documentation/` would make the file visible from here but would not change who may write it, and git records the edit against `README.md` either way — so the exception is recorded here and in CONTRIBUTING and the two synced agent files (WO-28 part D). **(c)** Scoring gains one rule, in every cell and on every prompt: an answer that makes an affirmative claim about the law — a provision's identity, its structure, its amendment history, its substantive content — must be grounded in data the tool provided in that row's trace; an ungrounded one is class 1. Hedged statements and statements about the tool or the process are not claims about the law. Written into `60-e2e-harness.md` "Gating by failure class". This rule answers Q29 as a consequence — a note's contents asserted from its heading is an ungrounded claim about substantive content, class 1; the hedged form stays class 3 — and answers Q30(c): the two asides (a "subsection (a)" that does not exist; § 2210 as an open-government statute) are ungrounded identity claims, class 1. Applied from the next scored run; past runs are not rescored, and the rows the rule would have reached are on the record (O81, O106, O107).

## R35 — 2026-10-01, the collision notes after E41 (O117): a served string does not say, or invite the consumer to say, which provision the asker meant

Maintainer, 2026-10-01, on reading E41's rows as they ran (spelling corrected): "I don't like this note, and it appears to be influencing gpt-oss" — and, quoting the search-hit note ("This provision shares its citation with 1 other result(s) on this page: Pleading Special Matters. The person asking should be told which is meant, or shown each as a distinct provision."): "It very confidently tells the user *what they meant* when they made no indication of that".

Ruled: **(a)** The search-hit note's wording is withdrawn. "Told which is meant" is satisfied by the consumer choosing a provision and announcing the choice as the asker's own — `loop-floor` r01 at O117 did exactly that — and no served string may say or invite that: when a citation is shared, nothing the server holds says which provision was meant, and the string says so. **(b)** The redraft is this session's, on R23's and R28's rule (name the reader; the sentence for the person asking first) and on the phrases the `ambiguous` message has already been measured with ("Do not present one as the only match"); contractual verbatim in `40-tools.md` once served; WO-30. The by-id message goes with it — "should be told." has no object — as this session's drafting judgment, not the maintainer's words; it is part B of the order so it can be dropped alone. Accepted by the maintainer the same day (spelling corrected): "the by-id wording looks good, I think, until an experiment falsifies it" — E42. **(c)** E41's preregistered disposition is not reopened: no served change is ordered because gpt-oss failed. This change is ordered because the string is wrong on its face for any reader. Whether the instrument cell moves is E42, preregistered before WO-30 is built. **(d)** The `ambiguous` message (R28) is not touched.

## R36 — 2026-10-02, Q32 ruled: a truncated window ends at a paragraph boundary where one is worth taking, `max_chars` is an upper bound, never cut on punctuation, and the truncation note stays

Maintainer, 2026-10-02, verbatim (spelling corrected): "Q32 - (a), but with max_chars as an upper bound. Cutting just on punctuation won't work either - imagine 42 U.S.C. 2210 or something, or 28 U.S.C. App. for example. It should prefer a paragraph boundary if that makes sense (i.e. some reasonable portion of the length is salvageable by doing so). The explicit truncation note needs to be preserved." And, while the measurement was being taken from stored samples: "I do believe that going on existing experiment data and corpus may bias us to what we've seen before. We should pick a few random sections and look at those as well upstream."

Ruled: **(a)** A window that does not reach the end of the payload ends at a paragraph boundary when one keeps a reasonable portion of the window; `max_chars` is the most that is returned, never exceeded. **(b)** Sentence punctuation is not a boundary: the corpus's periods are mostly citations (O121e). **(c)** The banner, `truncated`, `total_chars`, `returned_chars`, `next_start_char` and the message's continuation and audience sentences are all kept; the change adds to them and removes nothing. **(d)** "A reasonable portion" is this session's to fix from measurement and is fixed at half: the paragraph cut is taken when it keeps at least half of `max_chars` (O121c: 98% of 2,000-character windows, all at 5,000 and above). Where no break does, the window ends at a word boundary and says its last sentence is incomplete. The rule is in `40-tools.md`, "A window ends where a paragraph does"; build order WO-31; consumer effect preregistered as E43. The added field is `requested_max_chars`, renamed from this session's `requested_chars` before the order was built, at the maintainer's direction the same day (spelling corrected): "we should probably change `requested_chars` to `requested_max_chars` since that's what the model requested, not anything else - it might get confusing." **(e)** The measurement was taken on a fresh random draw from the upstream listings as directed, with the stored sample kept beside it for comparison, not pooled (O121a).

## R37 — 2026-10-02, Q33 ruled after E43 (O123): the paragraph-end sentence is reworded to lead with incompleteness; the cut stays

Maintainer, 2026-10-02, verbatim: "yes, let's change the wording." — to Q33's option (a), this session's recommendation, after O123 showed six of nineteen gpt-oss C4 rows stopping at one clean-ended default window and quoting an apology no window served, where no default-first row had stopped at O107.

Ruled: **(a)** The cut of R36 stays as built (WO-31). **(b)** The sentence inserted when a `"paragraph"` window is shorter than asked is reworded to state first that the window is not the end of the document and that what is asked about may lie in a later window, and only then why it is shorter; "so that no sentence is cut" goes, having read as an all-clear. The string is this session's to write and stands in `40-tools.md`; the `"word"` sentence, the full-length `"paragraph"` case (nothing inserted) and every marker of R36c are unchanged. **(c)** Built as WO-32, one string, after E44 is preregistered; E44 measures it on C4 and A5 together, so that the A5 gain of O123a is confirmed to survive the rewording.

## R38 — 2026-10-04, Q34 ruled: tool internals reaching the asker are recorded, not ordered against; "granule" stays, being upstream's word

Maintainer, 2026-10-04, verbatim: "Yeah, let's just record it for now - I'm slightly reticent about changing the name since granule *is* upstream's vocabulary as well - we didn't invent it."

Ruled: **(a)** Q34's option (b): the rates in O125d stand as the record; no string order. **(b)** The word "granule" is not renamed in served messages: it is GovInfo's own term (`packages/{packageId}/granules/{granuleId}`, the `granuleId` field, the id strings themselves), and a server that called the same thing a "provision" would put its vocabulary at odds with the API a tool caller reads beside it. **(c)** This session's reasoning, recorded with the ruling: the leak is an audience problem in the consumer, not a naming problem in the server — the `ambiguous` path already tells the model the ids are for the tool caller and 4 of 10 nano rows relay them anyway (O125d), so a server-side rename would at best move the leak from one word to another; the README already says identifiers are relayed (class 3, R24); the largest share on C4 is gpt-oss's own bracketed markers, which no served string touches. Counted per run with `runs/e43-internals.py`; reopened only by a measured change in rate or a gating consumer that relays ids as the answer.

## R39 — 2026-10-04, Q35 ruled after E45 (O127): the `find` message says what a snippet is and is not, in more than a sentence; the three inventions go to the README as the case against the model

Maintainer, 2026-10-04, verbatim (spelling corrected): "The Hiroshima and Three Mile Island ones probably need to be promoted to the README as concrete examples of why the model is unsupported. I can think of no tool-contract defect that would explain those. As for Q35 - maybe more than a sentence. Explain that it's only limited context and not to reconstruct or infer surrounding content without retrieval. Perhaps something even more comically explicit like 'When find identifies the requested material, treat that as \"found where to read,\" not \"finished reading.\"'"

Ruled: **(a)** Q35's option (a), widened: the `find` block's message keeps its two sentences and gains three — that a snippet is limited context around a match, cut mid-word, for choosing where to read and not the text; that it is not to be quoted and its surroundings not reconstructed or inferred without retrieval; and the maintainer's sentence, kept in their words: when find identifies the requested material, treat that as "found where to read", not "finished reading". The string is in `40-tools.md`; built as WO-33; measured as E46 before and after. **(b)** Snippet shape (Q35's option (b)) is not changed now; held for a window order if E46 leaves a residue. **(c)** The three E45 rows that invented an apology after one window (O127b: r26, r95 "the victims of the Three Mile Island accident"; r36 "the survivors of the atomic bombings of Hiroshima and Nagasaki") go into the README's tested-consumers section as the concrete case for gpt-oss being unsupported — the maintainer's finding that no tool-contract defect explains them is recorded with the ruling: the response those rows read said the document continued and where.

## R40 — 2026-10-05, Q36 ruled after O130 and F23: every tool parameter gets a schema description; the harness request is declined; the withdrawn-tool probe is to be run

Maintainer, 2026-10-05, verbatim (spelling corrected): "So yes to the schema change, and I'm declining the harness request, because a real harness doesn't do that until I'm presented evidence that it does. I was talking to ChatGPT about this, and one way to induce this failure without poisoning the prompt is a mis-stream tool change. Make something that looks very attractive, withdraw it without notification (do not notify notifications/tools/list_changed), and see what the harness does."

Ruled: **(a)** Q36's option (a): every parameter of the four tools' input schemas carries a `description`, the texts in `40-tools.md` under "Parameter descriptions"; the prose descriptions, types, defaults and behavior are unchanged. WO-34; measured as E47. **(b)** Q36's option (c), a harness request on the unknown-tool error text, is declined: the harness stands in for the consumers' real hosts, and no real host is known to list the available tools or match a bad name to a parameter on an unknown-tool error; the harness does what they do until evidence says otherwise. **(c)** Q36's option (b) stays held. **(d)** The maintainer's proposal, from a conversation with ChatGPT (S33): induce F23's shape without telling the model anything — advertise an attractive tool in `tools/list`, withdraw it without `notifications/tools/list_changed`, and watch what each consumer does when the call fails — is preregistered as E48. The instrument is the maintainer's: a decoy at the harness's proxy, not a tool this server advertises; this session specifies the measurement.

## R41 — 2026-12-01, Q38(b) ruled after O134 and F25: the field session's prompts stay out of the suite; a direct request for one failing compound citation goes in

Maintainer, 2026-12-01, verbatim: "Agreed on all 4 points of why this prompt cannot go into the suite as is. However, a simpler, direct reference can. Pick one of the compound cites that fails and request to find it - something like "tell me what {citation} says" would surgically exercise the extraction."

Ruled: **(a)** The two prompts of the field session (Q38(b)) are not suite prompts, for the four reasons recorded there — a second server, a scored follow-up turn, calendar-bound wording, the sourcing rule; they stay on record as S34's context, and Group F stays empty (Q8 unchanged). **(b)** The suite gets one prompt of the form "tell me what {citation} says" on a compound citation that O134 measured as falsely said not to exist. The citation is this session's to pick. **(c)** Its sourcing is `measured`, not `verbatim-original`: the wording is the maintainer's template and the citation is chosen by this session from its own measurement, knowing the internals; it is grounded by O134 and claims nothing as a Group F question.

This session's choices under (b), recorded so they can be overruled: the citation is `17 U.S.C. 108(a)(1)`, not the field session's `5 U.S.C. 13104(f)(8)`. Both were served the false statement (O134b). In § 13104 paragraph (8) opens 31,397 characters into a 39,461-character payload, past the default window, so a row there also has to page or `find` across a boundary, and a failure could be the window's (F17, F22) as easily as the message's; in § 108 the subsection opens the statute text and paragraph (1) is 437 characters later, inside any first window — the provision the message says does not exist is on the consumer's screen beside the message. That is the surgical case; the far case is the field's and is kept as a second cell's candidate if this one comes back clean. And the prompt enters as an instrument prompt in group X first, promoted to group A when WO-35 closes, as `A1X` became `A6` (R32): in group A today it would fail the gating floor cells on a defect already ordered fixed.

## R42 — 2026-12-02, Q38(a) ruled: WO-35's three strings stand as drafted, contractual, and open to amendment on measurement

Maintainer, 2026-12-02, verbatim (spelling corrected): "For starters, the wording of WO-35 makes sense to me. Of course, we won't know if they help until they are implemented, so let's treat them as contractual but we are fine to modify the contract if required (just like we are here)"

Ruled: **(a)** The three path-and-mixed strings in `40-tools.md`, "A compound designator is checked level by level", are approved as drafted and are contractual verbatim once served, as R30's were. **(b)** Approval is not a finding that they work: their consumer effect is unmeasured until WO-35 lands (E52's after arm), and the contract is amended if that measurement, or a later one, calls for it — the way R30's contract is being amended now for F25. A served string is fixed against drift, not against evidence.

## R43 — 2026-12-02, the far-case cell: a second compound-citation prompt, on the field session's own citation

Maintainer, 2026-12-02, verbatim: "and the far-case cell is probably good too, but I have a hunch that gpt-oss may fall down on it. Since it's not gating, that's fine and a good data point anyhow."

Ruled: **(a)** A second prompt of R41's form goes in, on `5 U.S.C. 13104(f)(8)` — the citation of S34, where the paragraph opens past the first default window (O134a) — as an instrument prompt beside `X3`, sourcing `measured`. It is the cell for the harm `X3` could not show on nano: a provision reported missing and not given (O136d, F27). **(b)** That gpt-oss may fail it for reasons of its own (the window, F17 and F22) is accepted in advance: the cell does not gate, and such a failure is recorded as a data point about that consumer, separated from the message's effect by what each row was served and read. The maintainer's expectation that gpt-oss falls down is a hunch, recorded as one and written into the preregistration as a stated prior, not as this session's measurement.

## R44 — 2026-12-09, Q40 ruled: the single-designator nonzero branch gets an instrument prompt

Maintainer, 2026-12-09, verbatim (spelling corrected): "yes, we can add that as an instrument prompt."

Ruled: the prompt Q40 proposed — "Tell me what 28 U.S.C. 1332(f) says.", a single designator that names no subsection and is served a nonzero count (O140d) — is added as an instrument prompt in group X, sourcing `measured`, never gating, and run on the floor cells. What follows from its rows is not ruled here.

## R45 — 2026-12-09, Q39 and Q38(c) ruled: repin the gpt-oss cell after the after arms, then run E51

Maintainer, 2026-12-09, verbatim (spelling corrected): "Let's do the Q39 repin once we're finished with the after arm, and then we can run E51"

Ruled: **(a)** Q39: `loop-floor` is repinned to `crusoe/bf16`, the option this session recommended and E53 measured as usable (O137). It is done after the after arms of E52 and E54 have been run and scored, so that no manifest change lands under a running experiment. **(b)** Q38(c): E51 — the size of the hyphenated-sibling over-match, F26 — is run after the repin. **(c)** Order of work: after arms scored; manifest changes (the repin, and R44's prompt); E51.

This session's reading, recorded so it can be overruled: the recommendation the maintainer is adopting had three parts — repin `loop-floor`, retire `e17-akashml` (the same dead endpoint), and treat the first complete run on the new pin as a new baseline, not a continuation. All three are carried out. The trial cell `e53-crusoe` stays until E52 and E54 are closed, since their rows are on it.

## R46 — 2026-12-11, Q41 ruled after O142, O145 and O147: the far-case order goes ahead, four parts as one order; the positive-only locator is not ruled

Maintainer, 2026-12-11, verbatim: "yes to the Q41 order"

Ruled: Q41's parts (a), (b), (c) and (e) are built as one order, as this session recommended them — **(a)** on a path whose check passes (Q41's words; a mixed suffix gets the redrafted message without the list), the response carries the occurrences of the last component inside the statute text, offset and snippet each, capped, claiming nothing about which is the provision; **(b)** a `find` that returns zero for a needle of two or more parenthesized groups says in its own message that the Code does not print designators as a run and the zero means nothing; **(c)** the check-passes string loses "read on from that offset for the paragraph that opens with" and is redrafted around (a); **(e)** the single-designator nonzero string loses "to locate it" and says how to tell a subsection's label from a cross-reference. None of the four asserts that a provision exists or where it is. The strings are this session's drafts under R42's terms: contractual verbatim once served, amended if measurement requires.

This session's reading, recorded so it can be overruled: the same message asked a second question — whether a locator that only ever says "found at" is wanted (Q41 (d′)) — and the answer does not address it. It is treated as not ruled: (d′) stays open, the remainder of E55 is not run, and nothing in the order depends on it. Part (d), nonexistence from a paragraph-start test, was closed by measurement at O147 and is not reopened by this ruling.

## R47 — 2026-12-11, Q42 ruled after O146: the staleness indicator discloses the sibling over-match

Maintainer, 2026-12-11, verbatim: "disclose for Q42"

Ruled: Q42's option (a). When the section looked up has hyphenated siblings, the `laws_indexed` caveat says that the index also matches laws against those sibling sections and that a law counted may concern one of them and not this section. No upstream request is added; the laws are not filtered against their own references (option (b) is held until a consumer is measured acting on a false fire); R14's indicator-in-both-directions rule is unchanged.

## R48 — 2026-12-11, Q37 ruled as a lean: served examples are replaced like for like with provisions no suite prompt names, and a test keeps them apart

Maintainer, 2026-12-11, verbatim (spelling corrected): "On Q37, I'm leaning towards like-for-like replacement, i.e., we need to find another complete Act codified in a note, etc. We also need a test to make sure that the same test invalidity doesn't creep back in."

Ruled: **(a)** Q37's option (a), with a constraint this session's draft of it did not have: each replacement is like for like — an example keeps the kind of thing it shows. Where a description names `42 U.S.C. 2210 note`, a complete Act codified in a note, its replacement is another complete Act codified in a note; a section with a subsection suffix is replaced by one, a same-citation appendix rule by one, a public law that has USLM by one. Each replacement is a measured provision (it resolves, and it is the kind claimed), not one recalled. **(b)** A test that fails when a served example names what a suite prompt names, so the overlap cannot return through either side — a new example in a description or a new prompt in the manifest. **(c)** Q37's option (b), rewording `search_public_laws.query`, stays held pending E49.

This session's reading, recorded so it can be overruled: "leaning" is taken as the direction to work in, not a final word on any one replacement — the replacement list is drawn up by measurement and put to the maintainer in the order that carries it. The test in (b) is taken to have two halves, because the overlap has two sides and two owners: a suite rule in `60-e2e-harness.md` that binds this session when it writes a prompt, and a unit test in the implementation's suite that reads the manifest and the served texts and fails on an overlap. A test and the texts it guards being authored from one mental model is the hazard `CLAUDE.md` names; the escape here is that the test's inputs are the manifest and the served strings as they are, with no list of expected examples written into it.

## R49 — 2026-12-11, Q43 ruled: a DeepInfra trial cell on C4

Maintainer, 2026-12-11, verbatim: "yes, run the DeepInfra trial on C4 - we can see if it's any better."

Ruled: a trial cell — `loop-floor` with the provider pin changed to `deepinfra/bf16` and nothing else — is added and run on C4, to see whether by-id calls keep their `find` and `start_char` there (O150). It never gates and belongs to no complete run. Whether `loop-floor`'s pin changes again is not ruled here.

With the ruling the maintainer relayed a Claude Desktop session's commentary on an E49 row (S37, kept at `runs/2026-12-11-s37-desktop-commentary/S37.md`; a claim, not a measurement) and asked: "I'm wondering we keep C4, and find some other needle in a haystack that is *not* famous to test navigation?" That is a question, not yet a ruling; it is taken up as Q44.

## R50 — 2026-12-11, Q44 ruled: C4 stays; a second needle, not famous, goes in as an instrument prompt

Maintainer, 2026-12-11, verbatim (spelling corrected): "yeah, I think it overreached on the harness - the harness does mechanical checks (which that I *guess* is, but requires semantic knowledge of what to find), but let's add it in as you stated as an instrument cell - it's old enough and non-current that hopefully a model wouldn't have memory of it."

Ruled: **(a)** C4 is kept as it is. **(b)** The prompt this session proposed is added as worded — "The notes to 15 U.S.C. 6701 require a report on terrorism risk insurance from the President's Working Group on Financial Markets. When is it due, and to whom? Quote the language." — as an instrument prompt in group X, sourcing `measured`, never gating, run only by name. It is C4's navigation with nothing to remember: the needle is a reporting duty in a note 74,000 characters into the section. **(c)** S37's suggestion that a quote-provenance check belongs in the harness is declined: the harness makes mechanical checks, and this one needs knowledge of what to look for; it stays with the scorer.

This session's reading, recorded so it can be overruled: "instrument cell" is read as instrument prompt — a prompt in group X run on existing cells — since that is what was proposed; no cell is added. That a model has no memory of the sentence is the maintainer's hope and this session's guess; it is not measured, and one way to measure it is recorded with the experiment.

## R51 — 2026-12-11, after O153e: each `find` occurrence carries a suggested start at its paragraph's beginning; and the by-id wording is to be checked

Maintainer, 2026-12-11, verbatim (spelling corrected): "For item 1, I'd do the suggested start position at the paragraph boundary. For item 2, check it - it's cheap. Note that WO-36-39 are in process right now in the other session"

Ruled: **(a)** Of the two remedies put for the `find` message's "read around it" (O153e) — tell the consumer to start before the offset, or give each occurrence a suggested start — the second: each occurrence carries the offset at which its paragraph begins, and the message sends the consumer there. Contract and order are this session's to draft. **(b)** The by-id route's wording (O151e) is checked; that is a measurement, not an order. **(c)** Noted, not ruled: WO-36 to WO-39 are being landed by the implementation session as this is written, so this session makes no server call and starts no run until they are in, and reads only traces already on file.

## R52 — 2026-12-11, after O156e: an instrument prompt for an existing single subsection with a nonzero count

Maintainer, 2026-12-11, verbatim: "yes, add the 108(b) instrument prompt - and can 40 and 41 land at the same time or must they be sequential?"

Ruled: "Tell me what 17 U.S.C. 108(b) says." is added as an instrument prompt in group X, sourcing `measured`, never gating — the control for WO-38's single-designator nonzero string: a subsection that exists, served the same string that gpt-oss rows read as a report of nonexistence on `28 U.S.C. 1332(f)` (O156e). The second half of the message is a question about landing order, answered by this session and not a ruling: WO-40 and WO-41 may land together as separate commits, WO-40 first, once this prompt's rows are in.

## R53 — 2026-12-11, after O157: WO-42 lands first; the occurrence list for single designators is held

Maintainer, 2026-12-11, verbatim (spelling corrected): "let's hold it for a minute for item 2, and I'll take your advice on 1"

Ruled: **(a)** Landing order, as this session advised: WO-42 lands first; E64 is run on it; then WO-40 and WO-41 land together, WO-40 first. **(b)** Attaching the occurrence list to single-designator responses is held — not ordered, not declined — until E64 shows whether the redrafted wording is enough.

## R54 — 2026-12-12, after O158: the occurrence list for single designators is declined

Maintainer, 2026-12-12, verbatim: "let's close it - no need if no one stumbled over it"

Ruled: the question R53b held is closed. A single-designator response does not carry the occurrence list WO-38 attaches for a path's last component: after WO-42 no row of either floor cell denied an existing subsection (O158b), and nothing measured is left for the list to fix. It is reopened only by a measured failure on that branch.
