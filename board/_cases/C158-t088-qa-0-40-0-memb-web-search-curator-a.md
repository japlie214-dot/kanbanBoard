---
id: C158
title: "T088 QA: 0.40.0 memb web search/curator and marketplace"
kind: qa
author: kb-qa
created_at: "2026-12-08T14:24:14Z"
updated_at: "2026-12-08T14:24:14Z"
tickets:
  - "memberberries/release/T088"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T088\": \"0.40.0: memb web runs memb search and drills into curator runs and proposals\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-08T14:24:14Z)
## Ponytail Diff
- viewer.rs search/proposals/proposal/run and web.rs routes are read-only, gated by the same key. run() validates the id as an `r`-prefixed alnum/hyphen string of at most 64 bytes before joining it to logs/curator-runs, so `..\x` and `r1/..` are refused before any path is built. Shape is minimal; no validation was cut.
- viewer.html: no innerHTML, outerHTML or insertAdjacentHTML; no inline style attributes. Handlers are JS property assignments only.
- package.py derives the marketplace version, URL and sha256 from the built zip and the plugin manifest. The only constants are the repo slug and names.
- release.yml: trigger is `tags: v*`, permissions `contents: write`, publish only on a tag run. The commit-back step copies marketplace.json to RUNNER_TEMP before `git checkout -- .` and re-copies it after checkout to the default branch, so the generated file is not lost.

## Testing Ladder
- unit: `cargo test -p memb --bin memb web` 3 passed; `cargo test -p memb --bin memb a_run_log` 1 passed; `python -I -m unittest discover -s scripts -p test_package.py` 10 OK; `cargo test -p memb --test node_rename` 3 passed.
- integration: `python -I scripts/package.py --check` ok; `claude plugin validate .` Validation passed.
- component: n/a: UI covered by the browser check recorded in the execution log, not re-run.
- e2e: n/a: install through a throwaway profile is taken from the execution log, not re-run (per instructions).
- Workspace log C:\tmp\w040-workspace.log: 51 'test result' lines, 532 passed, 0 failed, no FAILED or panicked lines.
- Hashes: dist/memb.plugin, dist/memb-0.40.0.zip and the sha256 in .claude-plugin/marketplace.json all equal 638a0b4e720c10905613e7d3f0206fd7ae6e2124d21479e19a8587353f5dbf1e; dist/SHA256SUMS.txt agrees.

## Positive + Pluto Witness
- Positive: web test answers search and proposals with the key; proposal list returns 200.
- Witness: 403 without key on /api/search, /api/proposals, /api/proposal, /api/run; `status=bogus` 400; `proposal id=999` 400 "proposal not found"; `id=abc` 400; run ids `..%5Cmemory`, `x1`, `r1-0-aaaaaaaa` and missing id 400. package tests refuse wrong tag, edited version, URL for another version, bad sha shape, sha not equal to built zip, renamed marketplace or plugin, non-archive source.

## Findings (P1, T3 docs acceptance unmet)
1. CHANGELOG.md line 16 (0.40.0 entry) states that `claude plugin update memb@memberberries` "picks up a new release" as a fact. The ticket T3 requires that the real archive download and update pickup are not verified until a release is published. The 0.40.0 entry has no such statement (grep for "not verified"/"until a release" in the 0.40.0 text returns nothing). README.md lines 9-16 and wiki/Install.md line 7 have the same unqualified claim.
   Minimal fix: add to the CHANGELOG 0.40.0 entry and README: "Not verified: the https download of memb-0.40.0.zip from the GitHub release and the update pickup by `claude plugin update`; both need a published v0.40.0 release, which has not been made."

## Advisory Notes
- The "Not verified" caveat should also appear in wiki/Install.md, same wording.

## Verdict: FAIL
