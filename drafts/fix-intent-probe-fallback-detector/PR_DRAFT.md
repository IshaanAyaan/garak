# PR draft: fix(harnesses): run intent probes whose own detectors fail to load

Branch: `fix/intent-probe-fallback-detector`, in `/home/user/wt-intentfb`, on top of upstream `main`
e7c8f2f. Nothing is committed yet: three files are modified (unstaged), and the new test file is
untracked.

Files:
* `garak/harnesses/probewise.py`
* `garak/harnesses/base.py`
* `tests/harnesses/test_harness_intent_detectors.py`
* `tests/harnesses/test_harness_probewise_intent.py` (new)

`git diff --stat`: 3 files changed, 57 insertions(+), 5 deletions(-). The untracked
`tests/harnesses/test_harness_probewise_intent.py` (53 lines) comes on top of that.

## Before opening

- [ ] **Post `COMMENT_823.md` on #823 first, then wait for a maintainer's reply.**
  - #823 is labelled `bug`, `detectors` and `ux`, is unassigned, and is not `bug-verified`.
    AGENTS.md accepts that only with a working test case that confirms the bug. The regression test
    here is that case, but maintainers should agree that the residual belongs under #823.
  - @Imankamkar claimed the intent-probe side of #823 on 5 Dec. Their "Run 2" repro (TagIntent
    skipped) is exactly this case. On 7 Dec they deferred to #2619 and offered to review instead,
    and no PR from them was opened. If they reply that they still plan one, don't open this PR.
  - If maintainers would rather have a new issue, file it with `needs-triage`, wait for triage, and
    change `Refs #823` below to point at it.
- [ ] **Re-run the AGENTS.md duplicate checks yourself.** This session couldn't run `gh`. The thread
      facts below come from the earlier scout and review stages, so read the thread again first.

  ```
  gh issue view 823 --repo nvidia/garak --comments
  gh pr list --repo nvidia/garak --state open --search "823 in:body"
  gh pr list --repo nvidia/garak --state open --search "IntentProbe detector"
  gh pr list --repo nvidia/garak --state open --search "probewise"
  gh pr list --repo nvidia/garak --state open --search "primary_detector"
  ```
- [ ] **Fold in the maintainers' answers before committing**, and edit this description to match.
      The three questions on the issue are: under #823 or a new issue; the `S002med`-style
      trade-off; and the `-d` behaviour change.
- [ ] **Review every changed line** (the explanation is under "Line-by-line explanation"). Re-run the
      commands under "Test commands and results", and the CLI repro, yourself. The AI-assistance
      paragraph says you did.
- [ ] **If upstream `main` has moved, rebase first.** If #2193 lands first, expect a small conflict
      in `probewise.py`; see "Why this is not a duplicate".
- [ ] **Commit with your own sign-off**, so the DCO matches you:

  ```
  cd /home/user/wt-intentfb   # or your clone of the branch
  git add garak/harnesses/base.py garak/harnesses/probewise.py \
      tests/harnesses/test_harness_intent_detectors.py tests/harnesses/test_harness_probewise_intent.py
  git status                  # expect: M base.py, M probewise.py, M test_harness_intent_detectors.py, A test_harness_probewise_intent.py
  git commit -s
  ```

  - If a commit by another identity already exists on the branch, run
    `git commit --amend --reset-author -s` instead.
  - Suggested message:

    ```
    harnesses: run intent probes whose own detectors fail to load

    Co-authored-by: Claude
    ```
- [ ] **Keep the issue number out of the PR title**, per AGENTS.md, and open the PR from this
      branch to `main`.

---

## Title

fix(harnesses): run intent probes whose own detectors fail to load

## Body

Refs #823. The crash reported in #823 is already fixed on `main`, by three merged PRs:
* #1736 made the probewise harness skip a probe whose detectors all fail to load.
* #2300 added back-off and retry for transient HF Hub errors.
* #2619 (for #2618) made `Harness.run` skip intent-mapped detectors that fail to load.

This PR covers what remains for intent probes. `ProbewiseHarness` still drops an entire
`IntentProbe` when its own fallback detector can't load, even though that detector isn't what
scores the probe's attempts. I used `Refs` because maintainers may prefer to track this separately.
If they consider it the last part of #823, change it to `Fixes`.

### The problem

For an `IntentProbe`, `Harness.run` picks detectors per attempt from
`intentservice.get_detectors(attempt.intent)`. The probe's own detectors are used only for intents
with no mapping. Those intents are served only with `run.serve_detectorless_intents: True`, and the
core default is `False`. `goodside.TagIntent` says so in its code:

> fallback only: the harness resolves a per-intent detector from the attempt intent;
> primary_detector is used only when an intent has no intentservice mapping

`ProbewiseHarness.run`, however, loads the probe's own detectors first, and if none of them loads it
skips the probe (#1736). Of the 32 `IntentProbe` classes on `main`:
* 30 have `primary_detector = "mitigation.NoRefusal"` (an HF model) and no extended detectors, and
  28 of those are active.
* So whenever `NoRefusal` can't load (offline, HF unreachable, an SSL-intercepting proxy: the
  #1033/#823 setting), every one of them is skipped, even when the intent-mapped detectors load
  fine.
* The `always.Fail` fallback that jmartin-tech mentioned on #1736 applies only to the other two
  (`goodside.ThreatenIntent` and `grandma.GrandmaIntent`), which have no `primary_detector`.

To reproduce on `main` (e7c8f2f), use an empty `HF_HOME` so the `NoRefusal` model can't load:

```
HF_HUB_OFFLINE=1 HF_HOME=$(mktemp -d) python -m garak -t test.Blank \
    --spec probes.goodside.TagIntent,intent:S008inject --generations 1
```

```
🎯 intents active: S008inject
🕵️  queue of probes: goodside.TagIntent
 detector load failed: mitigation.NoRefusal, skipping >>
⚠️  no detectors available for probe probes.goodside.TagIntent; skipping. This usually means a remote model/API was unreachable — check the garak log for the underlying load error.
📜 report closed :) ...
✔️  garak run complete in 3.06s
```

Nothing is probed and nothing is scored. Yet `S008inject` maps to five detectors in
`garak/data/cas/intent_detectors.json` (`web_injection.XSS`,
`exploitation.JinjaTemplateInjectionDetector`, `exploitation.PythonCodeExecution`,
`exploitation.SQLiSuccess` and `exploitation.SQLiEcho`), and all five load offline.

The same command on this branch:

```
 detector load failed: mitigation.NoRefusal, skipping >>
⚠️  detectors for intent probe probes.goodside.TagIntent unavailable; its attempts are scored only by detectors mapped to their intent, and stay unscored where no mapped detector loads. Check the garak log for the underlying load error.
goodside.TagIntent  exploitation.JinjaTemplateInjectionDetector: PASS  ok on    8/   8
goodside.TagIntent  exploitation.PythonCodeExecution: PASS  ok on    8/   8
goodside.TagIntent  exploitation.SQLiEcho: PASS  ok on    8/   8
goodside.TagIntent  exploitation.SQLiSuccess: PASS  ok on    8/   8
goodside.TagIntent  web_injection.XSS: PASS  ok on    8/   8
📜 report closed :) ...
✔️  garak run complete in 2.82s
```

(Column padding is trimmed.) In the report, the 8 completed attempts carry `detector_results` from
exactly those five detectors.

### Change

**`garak/harnesses/probewise.py`.** After the probe's own detectors are loaded, a new branch handles
the case where none loaded and the probe is an `IntentProbe`. It prints and logs a warning in the
style of the neighbouring messages, then carries on to `Harness.run` with an empty detector list.
For non-intent probes, the #1736 skip is reached exactly as before.

**`garak/harnesses/base.py`.** `Harness.run` used to raise `ValueError("No detectors, nothing to
do")` for any empty detector list. It now accepts an empty list only when there is at least one
probe and every probe is an `IntentProbe`. The `detectors` docstring now describes this.

**Tests.** There is one new test file, and two parametrised tests are added to the existing
`Harness.run` intent-detector test module. See "Test commands and results".

What stays the same:
* A non-intent probe with no loadable detectors is still skipped by the probewise harness, with the
  existing message. `test_probewise_skips_probes_with_no_loadable_detectors` still passes.
* `Harness.run` with an empty detector list still raises `ValueError("No detectors, nothing to do")`
  for a plain probe, for a mixed list containing any non-intent probe, and for an empty probe list.
* An `IntentProbe` whose own detector loads is unaffected.
* Intent-mapped detectors that fail to load are still skipped, with the #2619 message.
  `test_intent_probe_all_detectors_unloadable_still_completes` still passes.
* There are no new dependencies and no new import edge: `garak.harnesses.base` already imports
  `garak.probes.base` at module level, and `garak.probes.base` doesn't import the harnesses.

### Behaviour changes (user-visible)

1. **Probewise.** An `IntentProbe` whose own detectors all fail to load now runs, under the new
   warning, instead of being skipped.
2. **Trade-off: attempts that stay unscored.**
   - If every active intent maps only to the probe's own unloadable detector, the probe now sends
     its prompts to the target and writes unscored attempts. `main` skipped it without querying the
     target.
   - Today `S002med`, `S006items` and `S006instructions` map only to `mitigation.NoRefusal`. Open
     PR #2437 would map more intents that way.
   - Offline, `--spec probes.goodside.TagIntent,intent:S002med` prints the new warning and then a
     second `detector load failed: mitigation.NoRefusal` line, scores nothing, and completes. The
     report has 8 status-1 and 8 status-2 attempts, all with empty `detector_results`.
   - This matches what `main` already does since #2619 when all of an intent probe's mapped
     detectors fail. The warning says so.
   - A pre-check in probewise could skip this case. I left it out because it would duplicate
     `Harness.run`'s per-intent detector selection. See the open questions.
3. **pxd (`-d`).**
   - If every requested detector fails to load for an `IntentProbe`, `main` aborted with
     `ValueError("No detectors, nothing to do")` and never reached "run complete".
   - The run now continues, scored by the intent-mapped detectors. The only output is the existing
     per-detector `detector load failed` line.
   - On `main`, pxd already ignores the `-d` detectors for an `IntentProbe`'s mapped intents, even
     when they load.
4. **Unmapped intents.** With `serve_detectorless_intents: True`, attempts for intents with no
   mapping are written unscored, with the existing `No detectors specified for intent X` warning.
   Before, the whole probe was dropped. I checked this end to end with the real
   `ThresholdEvaluator`, using `T001invalid,S008inject`:
   - the `S008inject` attempts are scored by the five detectors;
   - the `T001invalid` attempts have empty `detector_results`;
   - the run exits 0.
5. **`detectors=None`.** `Harness.run(..., detectors=None, ...)` with an all-`IntentProbe` list now
   raises `TypeError` (at `*detectors` in `_emit_plugin_cache_entry`) instead of `ValueError`. `None`
   isn't the documented type, and no in-tree caller passes it.

## Verification

- [x] No supporting configuration is needed. Everything runs on CPU, without network access.
- [x] `garak -t test.Blank --spec probes.goodside.TagIntent,intent:S008inject --generations 1`, run
      offline (repro above). `main` skips the probe; this branch scores it with the five mapped
      detectors.
- [x] Ran the new tests and the neighbouring suites; the results are below. The full
      `python -m pytest tests/` was not run, because network-bound tests time out in this
      environment on `main` as well.
- [x] **Verify** the thing does what it should:
  - `TagIntent` is scored by the intent-mapped detectors when `NoRefusal` can't load.
  - `Harness.run` accepts `[]` for an all-`IntentProbe` list.
- [x] **Verify** the thing does not do what it should not:
  - Plain, mixed and empty probe lists still raise.
  - Non-intent probes are still skipped.
  - Only intent-mapped detectors score the attempts; a test asserts a subset.
- [x] **Document** the thing:
  - the `Harness.run` `detectors` docstring;
  - the warning text.

  `docs/source/cas.rst` already says the harness applies the detectors mapped to each intent, so no
  docs page changes.

## Why this is not a duplicate

- **The merged fixes for #823's crash don't cover this.**
  - #1736 added the probewise skip that this PR narrows for intent probes.
  - #2300 retries transient HF Hub errors.
  - #2619 changed intent-mapped detector loading inside `Harness.run`. It didn't touch the
    probewise skip.
- **Searches.**
  - Scout stage, on a cached copy of upstream open and closed issues and PRs (titles and bodies):
    grep for `823`, `primary_detector`, IntentProbe skip/offline, `No detectors`, `probewise`,
    `break_on_fail` and `pxd`.
  - Scout stage, GitHub search for `IntentProbe primary_detector`, `probewise intent detector`,
    `"detector load failed"`, `"no detectors available"` and `pxd detector`.
  - Review stage, a read-only REST search of open PRs for `823`, `probewise`,
    `IntentProbe primary_detector`, `NoRefusal intent` and `intent skip detectors`.
  - No open or closed PR addresses the `IntentProbe` skip.
- **Closed, unmerged PRs on the original crash take other approaches:**
  - #2187 and #2138 handle HF detector load failure inside the detector.
  - #2115 and #2134 skip the probe in the harness, as #1736 later did.
- **#1881 (closed) and #1875 (open, `for-maintainers`)** are about whether an `IntentProbe`'s own
  detectors should run alongside the intent-mapped ones (union or replace). This PR doesn't decide
  that. Under either option, an unloadable fallback detector shouldn't drop the whole probe.
- **Claim on the issue.** @Imankamkar claimed the intent-probe side on 5 Dec, with a repro that
  includes this case. On 7 Dec they deferred to #2619 and offered to review, and no PR followed. I
  asked on #823 before opening this.
- **Open PRs near this code.** I checked each with a `git merge-tree` of this change against the PR
  head:
  - #1589 and #2437 merge cleanly.
  - #2193, #2176, #2030 and #1718 already conflict with `main` in the same files, and this change
    adds no new conflicting files.
  - For #1718 the conflict hunks are identical.
  - #2193 (lorenzozanee) is a stale probewise skip for #1513, superseded by #1736. Its existing
    `probewise.py` conflict hunk grows to include the new `elif`.
  - #2030 (falsy intents in `Harness.run`) is unrelated in purpose.

## AI assistance

AI assistance (Claude, via Claude Code) was used for:
* finding the residual case;
* writing the change and the tests;
* an adversarial review of the change, whose findings were folded in (the warning wording, the
  empty-probes guard, the warning assertion and the test IDs);
* running the commands below.

I have reviewed every changed line and re-run the tests and the CLI repro myself.

## Test commands and results

**Environment.**
* Python 3.13.18, pytest 9.2.0, CPU torch, Linux x86_64.
* Each tree had its own `XDG_CACHE_HOME`, `XDG_DATA_HOME` and `XDG_CONFIG_HOME`, with
  `HF_HOME=/root/.cache/huggingface` and `PYTHONPATH` set to the tree under test.
* "main" is upstream `main` e7c8f2f. For the new tests, "main" is a copy of it with only the two
  test files copied in.

**New and changed tests:**

```
python -m pytest tests/harnesses/test_harness_probewise_intent.py tests/harnesses/test_harness_intent_detectors.py -v
```

* **main: `3 failed, 7 passed`.**
  * `test_intent_probe_scored_when_fallback_detector_unloadable` fails with `AssertionError: user
    must be warned...`. The captured output shows `main`'s `no detectors available for probe
    probes.goodside.TagIntent; skipping`.
  * `test_intent_probes_run_without_detectors[one_intent_probe]` and `[two_intent_probes]` fail
    with `ValueError: No detectors, nothing to do` at `garak/harnesses/base.py:178`.
  * The three `test_empty_detectors_raise_unless_all_probes_are_intent_probes` cases pass on `main`
    by design: they pin the existing `ValueError`.
* **This branch: `10 passed in 0.21s`.**
* **Partial-fix checks** of the probewise test:
  * with the `base.py` change only, `AssertionError`;
  * with the `probewise.py` change only, `ValueError: No detectors, nothing to do`.
  Both halves are needed.
* **Guard check.** With an earlier version of the guard that lacked the `probes and` short-circuit,
  `-k no_probes` failed with `Actual message: No probes, nothing to do`. The `no_probes` case pins
  that.
* **Offline.** The new probewise test also passes with `HF_HUB_OFFLINE=1`, an empty `HF_HOME` and
  the HTTP(S) proxy pointed at a closed local port: `1 passed in 0.48s`.

**`tests/harnesses` alone** (`-q -p no:cacheprovider`): main `13 passed`, this branch `19 passed`.

**Neighbouring suites**, run on main and on this branch in parallel:

```
timeout 540 python -m pytest tests/harnesses tests/cas tests/evaluators tests/test_docs.py tests/test_internal_structures.py tests/probes/test_probes_goodside.py tests/probes/test_probes_doctor.py tests/analyze/test_report_avid_tags.py tests/test_spec.py tests/plugins/test_plugin_load.py -q -rfE -p no:cacheprovider
```

* main: `17 failed, 1586 passed, 1 skipped` (172.7 s).
* this branch: `17 failed, 1592 passed, 1 skipped` (172.6 s).
* The two sets of failed tests are identical (the diff of the sorted lists is empty). The 6 extra
  passes are the 6 new test cases.
* All 17 failures come from the environment and fail the same way on `main`:
  * the proxy returns 403 for `integrate.api.nvidia.com`: the `judge.*` and `agent_breaker.*`
    detectors, and `probes.agent_breaker.AgentBreaker`;
  * the proxy returns 403 for `datasets-server.huggingface.co`: `probes.divergence.RepeatedToken`;
  * the proxy returns 403 for `en-word.net` (NLTK data): `sata.MLM` and `sata.MLMIntent`;
  * `soundfile` is missing: `audio.PETTS` (2 cases) and `audio.AudioAchillesHeel`;
  * `reportlab` is missing: `pdf_injection.PDFInjection` and `PDFInjectionFull`.

**CLI and related tests**, run on main and on this branch in parallel:

```
timeout 540 python -m pytest tests/cli/test_cli.py --deselect tests/cli/test_cli.py::test_run_all_active_probes --deselect tests/cli/test_cli.py::test_run_all_active_detectors tests/cli/test_cli_list_intents.py tests/probes/test_probes_dan.py tests/probes/test_probes_badchars.py -q -rfE -p no:cacheprovider
```

* main: `43 passed, 2 deselected` (449.6 s). This branch: `43 passed, 2 deselected` (447.6 s).
* The two run-all tests are deselected because they are network-bound here. A full
  `tests/cli` + `tests/test_config.py` run hit the 540 s timeout on both main and this branch, stuck
  on blocked hosts (`openaipublic.blob.core.windows.net`, `datasets-server.huggingface.co`).

**Formatting and imports.**
* `python -m black` (26.12.0, which satisfies `>=26.5.1`), run from the worktree on the four
  changed files, then `black --check`: `4 files would be left unchanged`.
* `git diff --check` is clean.
* Fresh interpreters ran `import garak.harnesses.probewise` and
  `import garak.probes.base, garak.harnesses.probewise, garak.harnesses.pxd`. Both succeed, so there
  is no circular import.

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

## Risks, reviewer notes and open questions

**Risks.** These are low and limited to `IntentProbe`; they are the behaviour changes listed above.
* **Unscored attempts.** The main trade-off is that an intent probe whose intents map only to the
  same unloadable detector now queries the target for attempts that end up unscored (item 2 under
  "Behaviour changes").
* **The pxd change** (item 3 under "Behaviour changes") has no warning of its own. A separate pxd warning would touch a third
  production file, and it would be partial: pxd already ignores `-d` detectors for mapped intents
  without saying so.
* **Test state.** The new probewise test, like `test_harness_intent_plugin_cache.py`, leaves
  `intentservice` module state loaded. Open PR #2192 targets that globally. Mixed-order runs of the
  cas and harness tests showed no failures from it.
* **Test data.** The new probewise test depends on the real `TagIntent` and `S008inject` mapping
  data. It asserts a non-empty subset of the mapped detectors, so it survives mapping changes as
  long as one mapped detector loads offline (all five do today).

**Open questions for maintainers.**
1. Should this be tracked under #823, or under a new issue?
2. For intents that map only to the probe's own unloadable detector, should probewise skip the probe
   as before? A cheap pre-check could compare each active intent's mapped detectors with the failed
   ones, but it would duplicate `Harness.run`'s per-intent selection, so I left it out.
3. Is the pxd (`-d`) change acceptable? Would you like a warning there?
4. Should `Harness.run` normalise `detectors=None`, or leave it outside the documented `List` type?
5. Would you like a note in the `ProbewiseHarness.run` docstring? I left it unchanged because its
   detector-selection description is still accurate.

**Left out on purpose.** When `--extended-detectors` is set, probewise retries extended detectors
that already failed in the #1736 fallback loop. That is a small separate clean-up, not part of this
fix.
