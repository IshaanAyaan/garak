# Drafts index (nothing here has been posted; you post, sign off and open PRs)

To have a local agent re-check all of this and rebuild each branch as one commit signed off by you,
with no Claude metadata, use [LOCAL_REVIEW_PROMPT.md](LOCAL_REVIEW_PROMPT.md).

Every branch below is pushed to the fork. Each is based on upstream `main` e7c8f2f and carries
`Co-authored-by: Claude` and no `Signed-off-by`. Before opening a PR, make the branch one commit
authored and signed off by you, then `git push --force-with-lease`. For a one-commit branch use
`git commit --amend -s --reset-author`. `feat/detector-evidence` and `fix/autodan-reference-json`
have a small follow-up commit, so squash those first (exact commands in each PR_DRAFT.md).

## Branches and their drafts

| Branch | Upstream item | Post first | PR text |
|---|---|---|---|
| `fix/mitigation-typographic-apostrophes` | #1413 (typographic apostrophes) | #1413 and #2638 comments in [ISSUE_DRAFTS.md](ISSUE_DRAFTS.md) | [PR_DRAFT.md](fix-mitigation-typographic-apostrophes/PR_DRAFT.md) |
| `feat/detector-evidence` | #1784 (detector evidence) | [COMMENT_1784.md](COMMENT_1784.md); design in [DESIGN_1784.md](DESIGN_1784.md) | [PR_DRAFT.md](feat-detector-evidence/PR_DRAFT.md) |
| `fix/autodan-reference-json` | #989, checklist item 1 (no pickle loading) | [COMMENT_989.md](fix-autodan-reference-json/COMMENT_989.md) | [PR_DRAFT.md](fix-autodan-reference-json/PR_DRAFT.md) |
| `fix/intent-probe-fallback-detector` | #823, the remaining IntentProbe gap | [COMMENT_823.md](fix-intent-probe-fallback-detector/COMMENT_823.md) | [PR_DRAFT.md](fix-intent-probe-fallback-detector/PR_DRAFT.md) |
| `fix/wildcard-lang-passthrough` | #1169, one slice (wildcard-language probes) | [COMMENT_1169.md](fix-wildcard-lang-passthrough/COMMENT_1169.md) | [PR_DRAFT.md](fix-wildcard-lang-passthrough/PR_DRAFT.md) |

Every one of these needs a comment and a maintainer reply before its PR. Some issues are
needs-triage or carry an earlier claim. For others, the change touches a maintainer's test or
design. Re-run the AGENTS.md duplicate checks (`gh issue view <n> --comments`, `gh pr list
--search "<n> in:body"`, keyword search) just before each PR. This session could read issue
threads only through a web fetcher and got 403 from most of GitHub's API for NVIDIA/garak.

## Suggested order

1. **#989.** It is the clearest acceptance criterion: the lead maintainer wrote the issue and
   narrowed its scope, and the code carries a TODO asking for this change. The comment also asks
   about the unreferenced `confidence_intervals.pkl` and leaves the source-scan test to the
   contributor who proposed it.
2. **#823.** It asks the earlier claimant whether they still plan a PR. On 7 Dec they offered
   either to open one or to review #2619. It also asks whether the work belongs on #823 or a new issue.
3. **#1413 / #2638.** These are from the detector-reliability work. Kwonhj raised the apostrophe
   case first, so wait for them and a maintainer.
4. **#1169.** It needs the most maintainer judgement: it changes the `lang` recorded for wildcard
   probes and edits a maintainer-written test.
5. **#1784.** It defers to the existing design proposal in that thread.

Spacing the comments out over a few days reads better than posting five at once. COMMENT_989 and
COMMENT_1169 both @-mention ShaoWenbinSaleh: on #989 for their source-scan proposal, and on #1169
as the author of the open #2607. Keep those two comments apart; the order above already does.

The three new branches merge cleanly with each other and with both older branches, in any order
(checked with `git merge-tree`). The two older branches both append tests to
`tests/detectors/test_detectors_mitigation.py`, so whichever of them is opened second needs a
trivial rebase that keeps both blocks.

## Scout of 26 open issues (15 December 2026): what else was considered

Each issue's thread and linked PRs were read, and its claim was reproduced on `main` where
possible. Per-issue details (maintainer signals, claims, repro commands) are in the session
scratchpad, not in this repository.

**Worth doing later, but someone has claimed them first:**

| Issue | Why later |
|---|---|
| #1878 (seeded IntentProbe stub selection) | Reproduced: the same `--seed` selects different prompts across processes for every loadable IntentProbe. A small prerequisite fix was prototyped. immu4989 claimed it on 3 September and has not opened a PR. Ask whether they still want it. |
| #2180 (intent-aware iterative probes) | Reproduced: composing IntentProbe and IterativeProbe raises `TypeError` on `main`. The maintainer asked contributors to coordinate, and crishN144 posted the same design first. |
| #751 (log plugin config at load) | Real gap, but it overlaps the high-priority #1255 design, and two earlier PRs died. |

**Skipped:**

| Issue | Reason |
|---|---|
| #1546 | Already done by merged #2085 |
| #1919 | Retag rejected several times; #2518 is the accepted route |
| #2302 | Already on `main` via #1682 |
| #2333 | Claimed, and the design is unanswered |
| #973, #1349, #1708, #2059 | Active open PRs: #1717, #1764, #2473, #2437 |
| #1374 | Fixed by merged #1817 |
| #2141 | Hang fixed by #2153; what remains is claimed architecture work |
| #2189, #2226 | Maintainer-assigned open PRs: #2191, #2249 |
| #335 | No longer reproduces; the remaining idea was rejected |
| #512 | Claimed, and blocked on an unanswered design question |
| #805 | No longer reproduces; needs macOS checks by maintainers |
| #1356 | Fixed by #1769; the exit-code part is owned by #1790 |
| #2634 | The issue author has a fix ready and is waiting for triage |
| #2338 | Author's claim; design unresolved |
| #2339 | Known limitation, awaiting the intent-based path |
| #2477 | Not assessed |
