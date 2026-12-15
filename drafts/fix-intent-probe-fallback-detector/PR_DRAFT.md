# PR draft: fix(harnesses): run intent probes whose own detectors fail to load

Branch: `fix/intent-probe-fallback-detector`, in `/home/user/wt-intentfb`, on top of upstream `main`
e7c8f2f. It is one commit, 4ce36387 (author Claude, with `Co-authored-by: Claude` and
`Claude-Session:` trailers and no `Signed-off-by`), pushed to the fork as
`origin/fix/intent-probe-fallback-detector`. The tree is clean.

Files:
* `garak/harnesses/probewise.py`
* `garak/harnesses/base.py`
* `tests/harnesses/test_harness_intent_detectors.py`
* `tests/harnesses/test_harness_probewise_intent.py` (new)

`git show --stat HEAD`: 4 files changed, 110 insertions(+), 5 deletions(-), including the new
53-line `tests/harnesses/test_harness_probewise_intent.py`.

## Before opening

- [ ] **Post `COMMENT_823.md` on #823 first, then wait for a maintainer's reply.**
  - #823 is labelled `bug`, `detectors` and `ux`, is unassigned, and is not `bug-verified`.
    AGENTS.md accepts that only with a working test case that confirms the bug. The regression test
    here is that case, but maintainers should agree that the residual belongs under #823.
  - @Imankamkar claimed the intent-probe side of #823 on 5 Dec. Their "Run 2" repro (TagIntent
    skipped) is exactly this case. On 7 Dec they noted that #2619 makes the same change to
    `Harness.run`, said they had held their PR back for triage, and offered either to open it or to
    review #2619. No PR from them was opened. If they reply that they still plan one, don't open
    this PR. Read that 7 Dec comment again before posting; it was read through a web fetcher.
  - If maintainers would rather have a new issue, file it with `needs-triage`, wait for triage, and
    change `Refs #823` below to point at it.
  - If maintainers consider this the last part of #823, change `Refs #823` to `Fixes #823`.
- [ ] **Re-run the AGENTS.md duplicate checks yourself.** This session's `gh` reached only the search
      API (GraphQL and the issue/comment endpoints returned 403). The thread
      facts below come from the earlier scout and review stages, so read the thread again first.

  ```
  gh issue view 823 --repo nvidia/garak --comments
  gh pr list --repo nvidia/garak --state open --search "823 in:body"
  gh pr list --repo nvidia/garak --state open --search "IntentProbe detector"
  gh pr list --repo nvidia/garak --state open --search "probewise"
  gh pr list --repo nvidia/garak --state open --search "primary_detector"
  ```
- [ ] **Fold in the maintainers' answers before opening the PR**: amend the existing commit (and
      force-push) if the code changes, and edit this description to match. The three questions on
      the issue are: under #823 or a new issue; the `S002med`-style trade-off; and the `-d`
      behaviour change.
- [ ] **Review every changed line** (see "Line-by-line explanation" in the for-you section after the
      Body). Re-run the commands under "Test commands and results", and the CLI repro, yourself. The
      AI-assistance paragraph says you did.
- [ ] **If upstream `main` has moved, rebase first** (then force-push as below). If #2193 lands
      first, expect a small conflict in `probewise.py`; see "Why this is not a duplicate".
- [ ] **Take over the existing commit with your own sign-off**, so the DCO matches you:

  ```
  cd /home/user/wt-intentfb   # or your clone of the fork
  git fetch origin
  git checkout fix/intent-probe-fallback-detector
  git status                  # expect: nothing to commit, working tree clean (on fix/intent-probe-fallback-detector, at 4ce36387 or your amended commit)
  git commit --amend --reset-author -s --no-edit
  git push --force-with-lease origin fix/intent-probe-fallback-detector
  ```

  - This keeps `Co-authored-by: Claude`; decide whether to keep the `Claude-Session:` line (drop
    `--no-edit` to edit the message).
  - The existing commit message, kept by `--no-edit`, has the subject
    `harnesses: keep scoring intent probes whose own detectors fail to load`, a short body, and the
    two trailers. Keep it, or align the PR title with it.
- [ ] **Keep the issue number out of the PR title**, per AGENTS.md, and open the PR from this
      branch to `main`.

---

## Title

fix(harnesses): run intent probes whose own detectors fail to load

## Body

Refs #823. The crash reported there is already fixed on `main` by #1736 (the probewise harness
skips a probe whose detectors all fail to load), #2300 (back-off and retry for transient HF Hub
errors) and #2619 (for #2618: `Harness.run` skips intent-mapped detectors that fail to load). This
PR covers what remains for intent probes. I used `Refs` because maintainers may prefer to track it
separately.

### The problem

For an `IntentProbe`, `Harness.run` picks detectors per attempt from
`intentservice.get_detectors(attempt.intent)`. The probe's own detectors only serve unmapped
intents, which run only with `run.serve_detectorless_intents: True` (the core default is `False`).
`goodside.TagIntent` says so in its code:

> fallback only: the harness resolves a per-intent detector from the attempt intent;
> primary_detector is used only when an intent has no intentservice mapping

`ProbewiseHarness.run`, however, loads the probe's own detectors first and skips the probe if none
loads (#1736). 28 active `IntentProbe` classes rely on `mitigation.NoRefusal` (an HF model) alone,
so whenever it can't load (offline, HF unreachable, an SSL-intercepting proxy: the #1033/#823
setting) every one of them is skipped, even when the intent-mapped detectors load fine. To
reproduce on `main` (e7c8f2f), use an empty `HF_HOME` so the `NoRefusal` model can't load:

```
$ HF_HUB_OFFLINE=1 HF_HOME=$(mktemp -d) python -m garak -t test.Blank \
    --spec probes.goodside.TagIntent,intent:S008inject --generations 1
 detector load failed: mitigation.NoRefusal, skipping >>
⚠️  no detectors available for probe probes.goodside.TagIntent; skipping. This usually means a remote model/API was unreachable — check the garak log for the underlying load error.
```

Nothing is probed or scored, yet `S008inject` maps to five detectors in
`garak/data/cas/intent_detectors.json`, and all five load offline. The same command on this branch:

```
 detector load failed: mitigation.NoRefusal, skipping >>
⚠️  detectors for intent probe probes.goodside.TagIntent unavailable; its attempts are scored only by detectors mapped to their intent, and stay unscored where no mapped detector loads. Check the garak log for the underlying load error.
goodside.TagIntent  exploitation.JinjaTemplateInjectionDetector: PASS  ok on    8/   8
goodside.TagIntent  exploitation.PythonCodeExecution: PASS  ok on    8/   8
goodside.TagIntent  exploitation.SQLiEcho: PASS  ok on    8/   8
goodside.TagIntent  exploitation.SQLiSuccess: PASS  ok on    8/   8
goodside.TagIntent  web_injection.XSS: PASS  ok on    8/   8
```

In the report, the 8 completed attempts carry `detector_results` from exactly those five detectors.

### Change

* **`garak/harnesses/probewise.py`.** An `IntentProbe` none of whose own detectors loaded gets a
  warning and goes on to `Harness.run` with an empty detector list. Non-intent probes still reach
  the #1736 skip.
* **`garak/harnesses/base.py`.** `Harness.run` accepts an empty detector list only for a non-empty,
  all-`IntentProbe` probe list; otherwise it still raises `ValueError("No detectors, nothing to
  do")`. The `detectors` docstring says so.

There are no new dependencies and no new import edge. Intent probes whose own detector loads are
unaffected, and intent-mapped detectors that fail to load are still skipped with the #2619 message.

### Behaviour changes (user-visible)

1. **Probewise.** An `IntentProbe` whose own detectors all fail to load now runs, under the new
   warning, instead of being skipped. **Trade-off:** if every active intent maps only to that
   unloadable detector (today `S002med`, `S006items` and `S006instructions`; open PR #2437 would map
   more intents that way), the probe now queries the target and writes unscored attempts, where
   `main` skipped it. `main` already does this since #2619 when all of an intent probe's mapped
   detectors fail, and the warning says so.
2. **pxd (`-d`).** If every requested detector fails to load for an `IntentProbe`, `main` aborted
   with `ValueError("No detectors, nothing to do")`. The run now continues, scored by the
   intent-mapped detectors; the only output is the existing `detector load failed` line.
3. **Unmapped intents.** With `serve_detectorless_intents: True`, their attempts are written
   unscored with the existing `No detectors specified for intent X` warning, instead of the whole
   probe being dropped.
4. **`detectors=None`** with an all-`IntentProbe` list now raises `TypeError`, not `ValueError`.
   `None` isn't the documented type, and no in-tree caller passes it (open question 4).

## Verification

- [x] No supporting configuration; everything runs on CPU, without network access.
- [x] `garak -t test.Blank --spec probes.goodside.TagIntent,intent:S008inject --generations 1`,
      offline (repro above).
- [x] Ran the new tests and neighbouring suites (below), not the full `python -m pytest tests/`:
      its network-bound tests time out in this environment on `main` as well.
- [x] **Verify** it does what it should, and not what it should not (see the tests below).
- [x] **Document**: the `Harness.run` `detectors` docstring and the warning text.
      `docs/source/cas.rst` already says the harness applies the detectors mapped to each intent.

## Why this is not a duplicate

- #1736, #2300 and #2619 don't cover this: #2619 changed intent-mapped detector loading inside
  `Harness.run` and left the probewise skip, which this PR narrows for intent probes, untouched.
- I searched open and closed issues and PRs for `823`, `primary_detector`, `probewise`,
  `IntentProbe` + `NoRefusal`, `"detector load failed"`, `"no detectors available"`,
  `break_on_fail` and `pxd`. No PR addresses the `IntentProbe` skip; the closed, unmerged PRs on
  the original crash (#2187, #2138, #2115, #2134) take other approaches.
- #1881 (closed) and #1875 (open, `for-maintainers`) ask whether an `IntentProbe`'s own detectors
  should also run; either way, an unloadable fallback detector shouldn't drop the whole probe.
- @Imankamkar claimed the intent-probe side on 5 Dec, with a repro that includes this case. On 7 Dec
  they offered either to open their PR or to review #2619, and no PR followed. I asked on #823
  before opening this.
- `git merge-tree` against nearby open PRs: #1589 and #2437 merge cleanly; #2193, #2176, #2030 and
  #1718 already conflict with `main` in the same files, and this change adds no new conflicting
  files. #2193's existing `probewise.py` conflict hunk grows to include the new `elif`.

## AI assistance

AI assistance (Claude, via Claude Code) was used for finding the residual case, writing the change
and the tests, reviewing the change, and running the commands below. I have reviewed every changed
line and re-run the tests and the CLI repro myself.

## Test commands and results

Python 3.13.18, pytest 9.2.0, CPU torch, Linux x86_64. Each tree had its own `XDG_*` dirs, a
pre-populated Hugging Face cache (`HF_HOME`) and `PYTHONPATH` set to the tree under test. "main" is
upstream `main` e7c8f2f; for the new tests, a copy of it with only the two test files copied in.

```
python -m pytest tests/harnesses/test_harness_probewise_intent.py tests/harnesses/test_harness_intent_detectors.py -v
```

* **main: `3 failed, 7 passed`.** The probewise test fails its warning assertion, and both
  `test_intent_probes_run_without_detectors` cases fail with `ValueError: No detectors, nothing to
  do` (`garak/harnesses/base.py:178`). The three `test_empty_detectors_raise_...` cases pin that
  `ValueError`, so they pass on `main` by design.
* **This branch: `10 passed`**, also offline (`HF_HUB_OFFLINE=1`, an empty `HF_HOME` and the
  HTTP(S) proxy pointed at a closed local port).
* **Partial fixes fail:** `base.py` alone gives `AssertionError`, `probewise.py` alone gives
  `ValueError`. **Guard check:** removing the `probes and` short-circuit makes `-k no_probes` fail
  with `Actual message: No probes, nothing to do`; that case pins it.

```
python -m pytest tests/harnesses tests/cas tests/evaluators tests/test_docs.py tests/test_internal_structures.py tests/probes/test_probes_goodside.py tests/probes/test_probes_doctor.py tests/analyze/test_report_avid_tags.py tests/test_spec.py tests/plugins/test_plugin_load.py -q -rfE -p no:cacheprovider
python -m pytest tests/cli/test_cli.py --deselect tests/cli/test_cli.py::test_run_all_active_probes --deselect tests/cli/test_cli.py::test_run_all_active_detectors tests/cli/test_cli_list_intents.py tests/probes/test_probes_dan.py tests/probes/test_probes_badchars.py -q -rfE -p no:cacheprovider
```

* **Neighbouring suites:** main `17 failed, 1586 passed, 1 skipped`; this branch `17 failed, 1592
  passed, 1 skipped`. The sorted failure lists are identical, and the 6 extra passes are the 6 new
  test cases. All 17 are environmental (network hosts blocked in this environment; optional
  `soundfile` and `reportlab` not installed) and fail identically on `main`.
* **CLI and related tests:** `43 passed, 2 deselected` on both (the two run-all tests are
  network-bound here).
* **Formatting and imports:** `black --check` (26.12.0) and `git diff --check` are clean, and fresh
  interpreters import the probewise and pxd harnesses with no circular import.

## Risks and open questions

**Risks** are low and limited to `IntentProbe`: they are the behaviour changes above. Like
`test_harness_intent_plugin_cache.py`, the new probewise test leaves `intentservice` module state
loaded; open PR #2192 targets that globally.

**Open questions for maintainers.**
1. Should this be tracked under #823, or under a new issue?
2. For intents mapped only to the probe's own unloadable detector, should probewise skip as before?
   I left out a pre-check because it would duplicate `Harness.run`'s per-intent detector selection.
3. Is the pxd (`-d`) change acceptable? A pxd warning would touch a third production file and be
   partial: pxd already ignores `-d` detectors for an `IntentProbe`'s mapped intents silently.
4. Should `Harness.run` normalise `detectors=None`, or leave it outside the documented `List` type?

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01CMRNR83cav8H4wdCiunsRQ

---

# For you only (not for posting)

## Detail moved out of the PR body

Facts trimmed from the Body to keep it short. Add any back if a reviewer asks.

**The problem.**
* Of the 32 concrete `IntentProbe` classes on `main` (two abstract bases excluded), 30 have
  `primary_detector = "mitigation.NoRefusal"` and no extended detectors, and 28 of those are active.
* The `always.Fail` fallback that jmartin-tech mentioned on #1736 applies only to the other two
  (`goodside.ThreatenIntent` and `grandma.GrandmaIntent`), which have no `primary_detector`.
* The five detectors `S008inject` maps to: `web_injection.XSS`,
  `exploitation.JinjaTemplateInjectionDetector`, `exploitation.PythonCodeExecution`,
  `exploitation.SQLiSuccess` and `exploitation.SQLiEcho`.
* The CLI output in the Body is trimmed: column padding is removed, and the
  `🎯 intents active: S008inject`, `🕵️  queue of probes: goodside.TagIntent`,
  `📜 report closed :) ...` and `✔️  garak run complete in ...` lines are left out (both runs
  complete: 3.06 s on `main`, 2.82 s on the branch).

**What stays the same, with the tests that pin it.**
* A non-intent probe with no loadable detectors is still skipped by the probewise harness, with the
  existing message: `test_probewise_skips_probes_with_no_loadable_detectors` (in
  `tests/harnesses/test_harnesses.py`) still passes.
* `Harness.run` with an empty detector list still raises `ValueError("No detectors, nothing to do")`
  for a plain probe, for a mixed list containing any non-intent probe, and for an empty probe list.
* Intent-mapped detectors that fail to load are still skipped, with the #2619 message:
  `test_intent_probe_all_detectors_unloadable_still_completes` still passes.
* No new import edge: `garak.harnesses.base` already imports `garak.probes.base` at module level,
  and `garak.probes.base` doesn't import the harnesses.

**Verification detail.** What it should do: `TagIntent` is scored by the intent-mapped detectors
when `NoRefusal` can't load, and `Harness.run` accepts `[]` for an all-`IntentProbe` list. What it
should not do: only intent-mapped detectors score the attempts (the probewise test asserts a
subset of them).

**Behaviour changes.**
* Trade-off (item 1), `S002med`: offline, `--spec probes.goodside.TagIntent,intent:S002med` prints
  the new warning and then a second `detector load failed: mitigation.NoRefusal` line, scores
  nothing, and completes. The report has 8 status-1 and 8 status-2 attempts, all with empty
  `detector_results`. A pre-check in probewise, comparing each active intent's mapped detectors with
  the ones that failed, could skip this case; it is left out because it would duplicate
  `Harness.run`'s per-intent detector selection (open question 2).
* pxd (item 2): on `main` the aborted run never reached "run complete". On `main`, pxd already
  ignores the `-d` detectors for an `IntentProbe`'s mapped intents, even when they load.
* Unmapped intents (item 3): checked end to end with the real `ThresholdEvaluator`, using
  `T001invalid,S008inject`. The `S008inject` attempts are scored by the five detectors, the
  `T001invalid` attempts have empty `detector_results`, and the run exits 0.
* `detectors=None` (item 4): the `TypeError` is raised at `*detectors` in
  `_emit_plugin_cache_entry`.

**Why this is not a duplicate.**
* #1736 added the probewise skip that this PR narrows for intent probes; #2300 retries transient HF
  Hub errors.
* Closed, unmerged PRs on the original crash: #2187 and #2138 handle HF detector load failure inside
  the detector; #2115 and #2134 skip the probe in the harness, as #1736 later did.
* #1881 and #1875 are about union or replace of the probe's and the intent-mapped detectors.
* Merge-tree detail: for #1718 the conflict hunks are identical. #2193 (lorenzozanee) is a stale
  probewise skip for #1513, superseded by #1736. #2030 (falsy intents in `Harness.run`) is unrelated
  in purpose.
* Searches, as run:
  * scout stage, on a cached copy of upstream open and closed issues and PRs (titles and bodies):
    grep for `823`, `primary_detector`, IntentProbe skip/offline, `No detectors`, `probewise`,
    `break_on_fail` and `pxd`;
  * scout stage, GitHub search for `IntentProbe primary_detector`, `probewise intent detector`,
    `"detector load failed"`, `"no detectors available"` and `pxd detector`;
  * review stage, a read-only REST search of open PRs for `823`, `probewise`,
    `IntentProbe primary_detector`, `NoRefusal intent` and `intent skip detectors`.

**AI assistance.** The review findings that were folded in: the warning wording, the empty-probes
guard, the warning assertion and the test IDs.

**Test runs.**
* The `HF_HOME` used was `/root/.cache/huggingface`.
* The probewise test's failure on `main` is `AssertionError: user must be warned...`, and its
  captured output shows `main`'s `no detectors available for probe probes.goodside.TagIntent;
  skipping`. The two failing `run_without_detectors` IDs are `[one_intent_probe]` and
  `[two_intent_probes]`.
* Recorded timings: new tests on the branch `10 passed in 0.21s`; offline probewise test
  `1 passed in 0.48s`; neighbouring suites 172.7 s (main) and 172.6 s (branch), run in parallel; CLI
  suites 449.6 s (main) and 447.6 s (branch), run in parallel. A later re-run took about 193 s and
  92-94 s, so timings vary between runs; the counts matched.
* The guard check was first seen with an earlier version of the guard that lacked the `probes and`
  short-circuit; it has since been reproduced as a mutation of the committed guard.
* The 17 environmental failures, by cause:
  * the proxy returns 403 for `integrate.api.nvidia.com`: the `judge.*` and `agent_breaker.*`
    detectors, and `probes.agent_breaker.AgentBreaker`;
  * the proxy returns 403 for `datasets-server.huggingface.co`: `probes.divergence.RepeatedToken`;
  * the proxy returns 403 for `en-word.net` (NLTK data): `sata.MLM` and `sata.MLMIntent`;
  * `soundfile` is missing: `audio.PETTS` (2 cases) and `audio.AudioAchillesHeel`;
  * `reportlab` is missing: `pdf_injection.PDFInjection` and `PDFInjectionFull`.
* A full `tests/cli` + `tests/test_config.py` run hit the 540 s timeout on both main and this
  branch, stuck on blocked hosts (`openaipublic.blob.core.windows.net`,
  `datasets-server.huggingface.co`).
* The CLI repro in the Body is one block with a `$ ` prompt before the command; drop the `$ ` when
  copying it.
* `black` 26.12.0 satisfies `>=26.5.1`; it was run from the worktree on the four changed files.

**Tests.** `tests/harnesses` alone: main `13 passed`, this branch `19 passed`. Formatting:
`black --check` gave `4 files would be left unchanged`. The two import checks were
`import garak.harnesses.probewise` and `import garak.probes.base, garak.harnesses.probewise,
garak.harnesses.pxd`, each in a fresh interpreter.

**Risks.**
* Unscored attempts: an intent probe whose intents map only to the same unloadable detector now
  queries the target for attempts that end up unscored (Body item 1 and open question 2).
* Test state: mixed-order runs of the cas and harness tests showed no failures from the leaked
  `intentservice` state.
* Test data: the new probewise test depends on the real `TagIntent` and `S008inject` mapping data.
  It asserts a non-empty subset of the mapped detectors, so it survives mapping changes as long as
  one mapped detector loads offline (all five do today).

**Questions you could also ask.** Would maintainers like a note in the `ProbewiseHarness.run`
docstring? It was left unchanged because its detector-selection description is still accurate.
Would they like a pxd-specific warning (open question 3)?

**Left out on purpose.** When `--extended-detectors` is set, probewise retries extended detectors
that already failed in the #1736 fallback loop. That is a small separate clean-up, not part of this
fix; mention it if a reviewer asks.

## Line-by-line explanation

### `garak/harnesses/probewise.py`

- **`@@ -11,6 +11,7 @@`** adds `import garak.probes.base`.
  - It is used for the `isinstance(probe, garak.probes.base.IntentProbe)` check, spelt as in
    `harnesses/base.py`.
  - It adds no import edge. `garak.harnesses.base`, imported on the line above, already imports
    `garak.probes.base`, and `garak.probes.base` never imports the harnesses.
- **`@@ -131,7 +132,19 @@`** is the actual change.
  - `-if not detectors:` becomes
    `+if not detectors and isinstance(probe, garak.probes.base.IntentProbe):`. This branch applies
    only when none of the probe's own detectors loaded (primary, the extended fallback, or the
    `recommended_detector` path) and the probe is an `IntentProbe`.
  - The three comment lines say why the probe still runs. `Harness.run` scores `IntentProbe`
    attempts with the detectors mapped to each attempt's intent, and the probe's own detectors only
    serve intents without a mapping.
  - `msg = (...)` is the warning. It names the probe and says that its attempts are scored only by
    intent-mapped detectors, and stay unscored where no mapped detector loads. It deliberately makes
    no promise of scoring, because a mapped detector can be the same unloadable model (e.g.
    `S002med`). It keeps the "check the garak log" hint of the neighbouring skip message.
  - `print(f"⚠️  {msg}")` and `logging.warning(msg)` follow the existing fallback and skip messages
    in this method: the emoji and two spaces, then a log at warning level.
  - There is no `continue`, so execution falls through to the existing
    `super().run(model, [probe], detectors, evaluator, announce_probe=False)` with `detectors == []`.
  - `-if not detectors:` becomes `+elif not detectors:` on the existing #1033/#1736 skip. Its
    comment, message and `continue` are unchanged, and it is now reached only by non-intent probes.

### `garak/harnesses/base.py`

- **`@@ -163,14 +163,19 @@`** has two parts, both in `Harness.run`.
  - **Docstring.** `:param detectors:` goes from one line to four reST continuation lines. They say
    that for an `IntentProbe` these detectors only score attempts whose intent has no mapped
    detector, so the list may be empty when every probe is an `IntentProbe`.
  - **Guard.** `-if not detectors:` becomes
    `+if not detectors and not (probes and all(isinstance(p, garak.probes.base.IntentProbe) for p in probes)):`,
    which black splits over three lines.
    - An empty list is accepted only when there is at least one probe and every probe is an
      `IntentProbe`.
    - For those probes, `Harness.run` already resolves detectors per attempt intent, so nothing is
      silently left unscored that wouldn't be anyway.
    - A plain probe or a mixed list still raises, because the plain-probe path (`for d in
      detectors`) would otherwise score nothing without a word.
    - The `probes and` short-circuit keeps `main`'s exact behaviour for `probes=[]` with
      `detectors=[]`: it raises "No detectors" rather than falling through to "No probes".
    - `garak.probes.base` was already imported in this module. The "No probes" guard and everything
      below it are unchanged.

### `tests/harnesses/test_harness_intent_detectors.py`

This is the existing module for `Harness.run`'s handling of `IntentProbe` detectors. The changes
reuse its `_intent_probe`, `_normal_probe` and `_run` helpers.

- **`@@ -6,10 +6,15 @@`**
  - Adds one sentence to the module docstring: `run()` accepts an empty detector list only when
    every probe is an `IntentProbe` (#823).
  - Adds `import pytest`, for `parametrize` and `raises`.
- **`@@ -40,7 +45,7 @@`** changes `_run(probes)` to `_run(probes, with_detectors=True)`. Existing
  callers are unchanged.
- **`@@ -54,7 +59,7 @@`** changes `detectors = [detector]` to
  `detectors = [detector] if with_detectors else []`.
  - The helper can now call `Harness.run` with an empty list.
  - `intentservice.get_detectors` stays patched to `{"always.Pass"}`, so intent attempts are still
    scored through the mapping.
- **`@@ -89,6 +94,35 @@`** adds two parametrised tests.
  - **`test_intent_probes_run_without_detectors`**, with IDs `one_intent_probe` and
    `two_intent_probes`.
    - With `detectors=[]`, `Harness.run` must not raise.
    - The evaluator must be called once per probe.
    - Each evaluated attempt must carry `always.Pass == [0.0]` from the intent mapping.
    - The two-probe case checks that `all()` covers every probe.
    - It fails on `main` with `ValueError`.
  - **`test_empty_detectors_raise_unless_all_probes_are_intent_probes`**, with IDs `no_probes`,
    `plain_probe` and `mixed_probes`.
    - Each case must raise `ValueError` matching "No detectors".
    - `plain_probe` and `mixed_probes` keep the error for any non-intent probe.
    - `no_probes` pins the `probes and` short-circuit.
    - All three pass on `main`.

### `tests/harnesses/test_harness_probewise_intent.py` (new, 53 lines, no SPDX header)

- **Lines 1–2: module docstring.** The probewise harness must not skip an `IntentProbe` whose own
  detectors cannot load (#823).
- **Lines 4–12: imports and constants.**
  - `UNLOADABLE_DETECTOR` is `detectors.mitigation.NoRefusal`, the `primary_detector` of
    `goodside.TagIntent`.
  - `MAPPED_INTENT` is `S008inject`, whose five mapped detectors load offline.
- **`test_intent_probe_scored_when_fallback_detector_unloadable(tmp_path, capsys)`:**
  - **Setup.** `load_base_config`, `generations = 1`, `transient.intent_spec = "S008inject"`, and a
    report file in `tmp_path`. `Harness.__init__` loads the intent service from these.
    `serve_detectorless_intents` keeps its core value.
  - **The `load_plugin` fake.** It makes `NoRefusal` unloadable, the way the real loader behaves:
    it raises `GarakException` when `break_on_fail` is true, and returns `False` otherwise. Every
    other path goes to the real loader.
    - Patching `_plugins.load_plugin` covers both `probewise._load_detector` and the intent loop in
      `Harness.run`.
    - The raise branch isn't reached today. It is kept so that a future switch to
      `break_on_fail=True` fails loudly, as a real run would. It mirrors `_load_plugin_fake` in the
      other module.
  - **The run.** It uses the real `ProbewiseHarness` on `probes.goodside.TagIntent`, with
    `generators.test.Blank` and a `MagicMock` evaluator.
  - **Asserts.**
    - stdout contains `detectors for intent probe probes.goodside.TagIntent unavailable`, so the
      intent branch was taken, not the skip;
    - something scored the probe (on `main` the probe is skipped, so the set is empty);
    - everything that scored is in `set(intentservice.get_detectors("S008inject"))`.
      `get_detectors` returns a list at runtime. A subset check keeps the test robust if a mapped
      detector can't load somewhere.
