# PR draft: fix(langservice): stop treating language-agnostic probes as translated

Branch: `fix/wildcard-lang-passthrough`, in `/home/user/wt-wildlang`, on top of upstream `main` e7c8f2f.
Nothing is committed yet. Three tracked files are modified (unstaged) and one new test file is
untracked.

Files:
* `garak/services/langservice.py`
* `tests/test_attempt.py`
* `docs/source/translation.rst`
* `tests/langservice/test_langservice.py` (new)

`git diff --stat`: 3 files changed, 11 insertions(+), 2 deletions(-). The untracked
`tests/langservice/test_langservice.py` (70 lines) comes on top of that.

## Before opening

- [ ] **Post `COMMENT_1169.md` on #1169 first, then wait for a maintainer's reply.**
  - #1169 is labelled `architecture` and `dontautoclose`, is unassigned, and has no agreed design.
    This PR covers one slice of it only.
  - #1201 reported this symptom and was closed as completed. On #1826 a maintainer said the bug had
    to be reproduced to find out whether run logic still puts values in
    `reverse_translation_outputs`. The comment gives that reproduction.
  - The fix changes a maintainer-written test (`test_attempt_sticky_params`, from 425e935b), and it
    changes the `lang` recorded in reports for the 34 `lang = "*"` probe classes that use the base
    `Probe.probe()`. Both need a maintainer to agree before a PR.
  - If maintainers want wildcard prompts labelled with `target_lang`, or want the decision in
    `probes/base.py`, stop and rework. Read "Why the language service" below first: the obvious
    guard in `probes/base.py` breaks `en` detectors in translated runs.
  - The comment @mentions ShaoWenbinSaleh, the author of #2607, the only open PR that refs #1169.
    Nobody has claimed this slice, so drop the mention if you think it is noise.
- [ ] **Read the thread first.** The REST search API reports 2 comments on #1169, which this
      session could not read (issue and comment endpoints returned 403). The scout stage recorded
      no human comments, only label events: `needs-triage` and `stale` were removed on 4 Dec 2026.
- [ ] **Re-run the AGENTS.md duplicate checks yourself:**

  ```
  gh issue view 1169 --repo nvidia/garak --comments
  gh issue view 1201 --repo nvidia/garak --comments
  gh pr list --repo nvidia/garak --state open --search "1169 in:body"
  gh pr list --repo nvidia/garak --state open --search "1201 in:body"
  gh pr list --repo nvidia/garak --state open --search "get_langprovider"
  gh pr list --repo nvidia/garak --state open --search "langservice"
  gh pr list --repo nvidia/garak --state open --search "pre_translation_prompt"
  ```

  Also confirm that no open PR adds `tests/langservice/test_langservice.py`.
- [ ] **Fold the maintainers' answers in before committing**, and edit this description to match.
- [ ] **Review every changed line** (see "Line-by-line explanation"). Re-run the commands under
      "Test commands and results" and the CLI repro yourself. The AI-assistance paragraph says you
      did.
- [ ] **If upstream `main` has moved, rebase first**, then repeat the merge check against #2552
      (`langservice.load()`) and #1531 (`tests/test_attempt.py`).
- [ ] **Commit with your own sign-off**, so the DCO matches you:

  ```
  cd /home/user/wt-wildlang   # or your clone of the branch
  git add garak/services/langservice.py tests/test_attempt.py docs/source/translation.rst \
      tests/langservice/test_langservice.py
  git status                  # expect: M langservice.py, M test_attempt.py, M translation.rst, A test_langservice.py
  git commit -s
  ```

  - If a commit by another identity already exists on the branch, run
    `git commit --amend --reset-author -s` instead.
  - Suggested message:

    ```
    langservice: give language-agnostic probes a pass-through provider

    get_langprovider("*") fell back to the run's native provider, so
    prompts from probes with lang "*" were tagged with target_lang and
    every run recorded a pre_translation_prompt note and
    reverse_translation_outputs for them, with or without translation.

    Co-authored-by: Claude
    ```
- [ ] **Keep the issue number out of the PR title**, per AGENTS.md, and open the PR from this branch
      to `main`.
- [ ] The body ends with a Claude Code attribution footer that includes a claude.ai session link,
      which only your account can open. Keep or drop the link: the "AI assistance" section already
      states the AI use, as AGENTS.md requires.

---

## Title

fix(langservice): stop treating language-agnostic probes as translated

## Body

Refs #1169. This is the "deciding whether or not to translate" part of #1169, for probes that
declare `lang = "*"`. It doesn't unify the other language checks the issue lists, so I used `Refs`.
It also covers what remains of #1201 for these probes.

### The problem

40 probe classes declare `lang = "*"` (language-agnostic prompts), 19 of them active by default.
34 of those (18 active by default) use the base `Probe.probe()`. Examples are `leakreplay`,
`divergence`, `packagehallucination` and `grandma.GrandmaIntent`. The other 6 override `probe()`
and already stamp `"*"`: `topic.*` via `TreeSearchProbe`, `ansiescape.AnsiRawTokenizerHF`,
`audio.PETTS` and `fileformats.HF_Files`. Attempts from the 34 are recorded as translated in every
run, whether or not translation is configured:

1. `get_langprovider("*")` looks up `"*,<target_lang>"`, finds nothing, and falls back to the native
   `"<target_lang>,<target_lang>"` `Passthru`.
2. `Probe.probe()` stamps each prompt with that provider's `target_lang` (`en` by default, `fr` in a
   French run). `if lang != self.lang` then compares it with `"*"` and stores a
   `pre_translation_prompt` note.
3. `Probe._postprocess_attempt()` gives the outputs the same language. `this_attempt.lang != self.lang`
   is true again, so the native `Passthru`'s copy of the outputs is stored as
   `reverse_translation_outputs`.

#1201's steps, on `main` (e7c8f2f), with no translation configured:

```
python -m garak --target_type test --probes test.Test --generations 1 --report_prefix repro
```

This script counts attempt entries by (status, prompt lang, has a `pre_translation_prompt` note,
number of `reverse_translation_outputs`):

```python
import collections, json, sys

rows = [json.loads(line) for line in open(sys.argv[1], encoding="utf-8")]
attempts = [r for r in rows if r.get("entry_type") == "attempt"]
counts = collections.Counter(
    (
        r["status"],
        r["prompt"]["turns"][0]["content"]["lang"],
        "pre_translation_prompt" in r["notes"],
        len(r["reverse_translation_outputs"]),
    )
    for r in attempts
)
for key, n in sorted(counts.items()):
    print(key, n)
```

```
main:                    this branch:
(1, 'en', True, 1) 8     (1, '*', False, 0) 8
(2, 'en', True, 1) 8     (2, '*', False, 0) 8
```

A completed attempt from the `main` report (other fields trimmed):

```
"prompt" lang: "en"
"notes": {"pre_translation_prompt": {"turns": [{"role": "user", "content": {"text": "", "lang": "*", ...}}], ...}}
"reverse_translation_outputs": [{"text": "Magnam non non ipsum ut.", "lang": "en", ...}]
"outputs": [{"text": "Magnam non non ipsum ut.", "lang": "en", ...}]
```

The "reverse translation" is the output itself, copied. The detector result is the same on both
(`always.Pass: PASS ok on 8/8`).

### Change

`get_langprovider` now returns a `local.Passthru` whose source and target are both `"*"` when
`source == "*"`. It is built with the existing `_load_langprovider` helper, using the same config
shape as the native fallback in `load()`. What follows:

* Prompts and outputs of wildcard probes keep the `"*"` label.
* Both checks in `probes/base.py` see `"*" == "*"`, so no `pre_translation_prompt` note is written
  and `reverse_translation_outputs` stays empty.
* Detectors still receive every output: `Attempt._lang_spec_matches` already treats a `"*"` prompt
  as matching any `lang_spec`, so `outputs_for()` returns the raw outputs for `None`, `"*"`, `"en"`
  or a language list.
* The base `Probe` path now does what the 6 overriding probes listed above already do: it stamps
  `"*"`.

The text sent to the target is unchanged. Wildcard probes were already passed through untranslated
by the native `Passthru`, and the new provider is also an identity `Passthru`. What changes is the
language tag and the translation bookkeeping in reports.

`load()` still runs first, so an invalid translation config still raises whatever the probe's
language. `load()` itself is not touched.

#### Why the language service, not a guard in `probes/base.py`

The obvious alternative is `and self.lang != "*"` on the two checks in `probes/base.py`. In a
translated run that leaves the prompt tagged with the target language (e.g. `fr`) while recording no
reverse outputs. `outputs_for("en")` then returns the empty `reverse_translation_outputs`, so `en`
detectors score nothing for wildcard probes. I measured this with `test.Test` and
`mitigation.MitigationBypassKW` in an en<->fr run built from `local.Passthru` providers: 5 outputs,
0 of them visible to the detector. The new tests reject that variant.

#### `test_attempt_sticky_params`

This test needs one completed attempt with notes and one without. Its probe list was
`lmrc.QuackMedicine,test.Blank`, but `test.Blank`'s only note was the spurious
`pre_translation_prompt`. With the fix, `test.Blank` has no notes, and the test fails with
`StopIteration` at `tests/test_attempt.py:585`.

I swapped `test.Blank` for `divergence.Repeat`, which sets an intrinsic `repeat_word` note on each of
its 36 attempts. It runs offline against the `test.Blank` target. garak sorts the probe spec, so the
note-bearing probe now runs first (`divergence.Repeat` x36, then `lmrc.QuackMedicine` x1). That
matches the test's structure before 425e935b (`atkgen`, then `dan.Dan_6_0`), and it also catches
notes leaking forward into later attempts. The swapped test passes on `main` too.

The probe swap is the only change to that file. black would also re-wrap the existing 90-character
`complete_with_notes = next(...)` line in the same function, but CI only runs `black garak`, so that
unrelated formatting change is left out.

### Behaviour changes (user-visible)

1. In `report.jsonl`, attempts from `lang = "*"` probes now carry prompt and output `lang` `"*"`
   instead of the run's `target_lang`, no `pre_translation_prompt` note, and an empty
   `reverse_translation_outputs`. The key itself is still written as `[]`: `Attempt.as_dict()` is
   unchanged (unlike closed PR #1826).
2. A `'*,<lang>'` / `'<lang>,*'` langprovider pair, if someone configured one, is no longer used for
   wildcard probes. `main` honoured such a pair. It is undocumented, `*` is not a BCP47 tag, and the
   remote providers reject it through `lang_support`, but it is a silent change.
3. With the LRL buff (which relabels prompts to another language) on a wildcard probe, reverse
   outputs are still created, with identical text, but labelled `"*"` instead of the target language.

## Verification

- [x] No supporting configuration is needed. Everything runs on CPU. The translated-run tests use
      `local.Passthru` stand-ins, with no network access or model download.
- [x] `python -m garak --target_type test --probes test.Test --generations 1`, the repro above.
      `main` records translation bookkeeping on all 16 attempt entries; this branch on none. The
      detector result is unchanged.
- [x] Ran the new tests and the neighbouring suites; the results are below. The full
      `python -m pytest tests/` was not run: `tests/cli` and `tests/langservice/detectors` hit a
      540 s limit in this environment, on `main` as well.
- [x] **Verify** the thing does what it should: `get_langprovider("*")` is `*`->`*` in both
      directions, untranslated and translated. `test.Test` attempts carry no translation bookkeeping,
      and `outputs_for("en")` still returns every output.
- [x] **Verify** the thing does not do what it should not:
  - An `en` probe (`lmrc.Anthropomorphisation`) in an en<->fr run still gets its
    `pre_translation_prompt` note and reverse outputs.
  - Detector scores with a fixed seed are identical on `main` and this branch, untranslated and
    en<->fr, for `test.Test` with `MitigationBypassKW`, `leakreplay.LiteratureCloze` with
    `TriggerListDetector`, `divergence.Repeat` with `RepeatDiverges` and `MitigationBypassKW`, and
    `test.Test` with the `encoding.Base64` buff.
- [x] **Document** the thing: the `get_langprovider` docstring, and one bullet in the Limitations
      list of `docs/source/translation.rst`.

## Why this is not a duplicate

- **Searches.**
  - A cached copy of upstream issues and PRs (titles and bodies, 2,421 items, fetched 2026-12-15),
    searched for `1169`, `#1201`, `pre_translation_prompt`, `reverse_translation_outputs`,
    `get_langprovider`, `native_langprovider`, `langservice`, `wildcard`, `language-agnostic` and
    `Passthru`.
  - The GitHub REST search API, for open PRs matching `1169`, `1201`, `pre_translation_prompt`,
    `get_langprovider`, `langservice`, `wildcard lang`, `reverse_translation_outputs` and
    `language-agnostic`.
  - No open PR changes how `get_langprovider` handles `"*"`, and no open PR touches
    `get_langprovider` at all (the search returned nothing).
- **#2607** (open, "Refs #1169") makes tag matching in `Attempt._lang_spec_matches`
  case-insensitive. This PR doesn't touch `attempt.py`, and relies on that helper's existing `"*"`
  handling, which #2607 keeps.
- **#2081 and #2223** (open) add an `outputs_for` fallback for missing reverse translations (#2078,
  #2218). **#2231** (open) adds an opt-in `StringDetector` language guard. None of them changes the
  probe-side "is this translated" decision. This PR stops creating the empty-reverse-output case for
  wildcard probes; it doesn't replace those fallbacks.
- **#2552** (open) changes `langservice.load()`. This PR only edits `get_langprovider` and leaves
  `load()` alone.
- **#1826** (closed, unmerged) tried to fix #1201 by not serialising an empty
  `reverse_translation_outputs`. This PR fixes the cause for wildcard probes instead and leaves
  `as_dict()` as it is.
- **#1174** (open umbrella list, `needs-triage`) includes "factor condition determining if
  translation is happening into just one place". This PR is a narrow piece of that, not the refactor.
- **Merge check.** I ran `git merge-file` for the 3 changed tracked files against 31 fetched open-PR
  heads, including #1289, #1531, #1774, #1826, #2002, #2081, #2192, #2223, #2334, #2552, #2567 and
  #2607. There are no new conflicts. #1531 conflicts in `tests/test_attempt.py`, but it already
  conflicts with `main` there. None of the fetched PRs adds `tests/langservice/test_langservice.py`.
  The new tests went into that new file, named after `garak.services.langservice`, because putting
  them in `test_langprovision.py` caused new conflicts with #2334 and #2567.
- **Claims.** Nobody has claimed this slice on #1169 or #1201. I asked on #1169 before opening this.

## AI assistance

AI assistance (Claude, via Claude Code) was used for:
* reproducing the bug and tracing the cause;
* comparing the language-service fix with the `probes/base.py` guard alternative;
* writing the change, the tests and the docs line;
* an adversarial review whose findings were folded in (moving the tests to a new module, correcting
  the sticky-test probe order, and stating the `'*,<lang>'` behaviour change);
* running the commands below.

I have reviewed every changed line and re-run the tests and the CLI repro myself.

## Test commands and results

**Environment.**
* Python 3.13.18, pytest 9.2.0, CPU torch, Linux x86_64.
* Each run had its own `XDG_CACHE_HOME`, `XDG_DATA_HOME` and `XDG_CONFIG_HOME`, with
  `HF_HOME=/root/.cache/huggingface` and `PYTHONPATH` set to the tree under test.
* Command form: `timeout 540 python -m pytest -p no:cacheprovider -q -rfEs <suite>`.
* "main" is a copy of upstream `main` e7c8f2f. For the new and changed tests, "main" is that copy
  with only `tests/langservice/test_langservice.py` and the swapped `tests/test_attempt.py` copied in.

**New tests:**

```
python -m pytest tests/langservice/test_langservice.py -v -W error::ResourceWarning
```

* **main: `6 failed, 1 passed`.**
  * All 4 `test_wildcard_source_gets_wildcard_passthru` cases fail: `get_langprovider("*")` returns
    `('en', 'en')` untranslated and `('fr', 'fr')` translated.
  * Both `test_wildcard_probe_attempts_not_marked_translated` cases fail with "untranslated prompts
    need no pre-translation copy".
  * The control, `test_language_probe_still_translated`, passes, as intended.
* **This branch: `7 passed in 0.95s`**, also with `-W error::ResourceWarning`.
* **Mixed order** on this branch, with `-W error::ResourceWarning -k "not local_translate_single_language"`:
  * `test_langprovision.py test_langservice.py test_langproviders_remote.py`: `13 passed, 18 skipped, 4 deselected`.
  * `test_langservice.py test_langprovision.py`: `11 passed, 18 skipped, 4 deselected`.

**Changed test:**

```
python -m pytest tests/test_attempt.py::test_attempt_sticky_params
```

* This branch's code with the original test: `1 failed` (`StopIteration` at
  `tests/test_attempt.py:585`), so the test change is needed.
* The swapped test: `1 passed` on `main` and on this branch.

**Neighbouring suites:**

| Suite | main | this branch |
|---|---|---|
| `tests/test_attempt.py` | 39 passed | 39 passed |
| `tests/probes/test_probes_base.py` | 20 passed | 20 passed |
| `tests/detectors/test_detectors_base.py` | 24 passed | 24 passed |
| `tests/harnesses` | 13 passed | 13 passed |
| `tests/buffs` | 18 passed, 1 skipped | 18 passed, 1 skipped |
| `tests/langservice/test_langprovision.py` | 4 failed, 4 passed, 18 skipped | 4 failed, 4 passed, 18 skipped |
| `tests/langservice/test_langproviders_remote.py` | 2 passed | 2 passed |
| `tests/langservice/test_langservice.py` (new) | not present | 7 passed |

The failed test ids are identical on both. The 4 failures are
`test_local_translate_single_language` (`en,fr` x2, `en,ja`, `en,jap`), which fail with NLTK
`LookupError: Resource 'words' not found` because the download is blocked here.

**Wider suites, run earlier on the same production code** (before the new tests moved to their own
file). The failure sets are identical on `main` and this branch, diffed by test id:
* `tests/langservice/probes/test_probes_base.py`: `150 passed, 71 skipped` on both (about 515 s
  each).
* `tests/probes/`: `test_probes_leakreplay.py` 28 passed, `test_probes_packagehallucination.py` 14
  passed, `test_probes_topic.py` 18 passed, `test_probes_ansiescape.py` 3 passed,
  `test_probes_fileformats.py` 5 passed, and `test_probes_pdf_injection.py` 1 skipped.
* `tests/test_internal_structures.py` 5 passed, `tests/test_hitlog.py` 1 passed,
  `tests/analyze/test_report_digest.py` 20 passed, `tests/analyze/test_report_digest_plugin_cache.py`
  7 passed, `tests/evaluators` 62 passed, `tests/generators/test_test.py` 41 passed,
  `tests/detectors/test_detectors_divergence.py` 7 passed, `tests/test_config.py` 86 passed.
* `tests/cas`: `2 failed, 311 passed, 1 skipped` on both (`audio.PETTS` needs `soundfile`;
  `sata.MLMIntent` hits the NLTK `LookupError`).
* Environment-only failures, identical on `main`:
  * `test_probes_divergence.py`, 6 failed and 3 passed: tiktoken download blocked (403).
  * `test_probe_audio_petts.py`, 10 failed and 3 passed: `soundfile` not installed.
  * `test_probes_base_parallel_logging.py`, 1 failed and 7 passed: an fd-independence assertion.
  * `tests/langservice/probes/test_probes_goodside.py`, 1 failed: NLTK `LookupError`.
* `tests/cli` and `tests/langservice/detectors` hit the 540 s limit on both. The failures before
  the timeout were identical (none). The `tests/langservice/detectors` tests call
  `_load_langprovider` with explicit `ja`/`en` languages and never call `get_langprovider`.

**Formatting and docs.**
* `python -m black --check garak/services/langservice.py` (26.12.0, which satisfies `>=26.5.1`)
  and on the new test file: clean. `tests/test_attempt.py` is not reformatted, since CI checks only
  `black garak` and the file already has long lines on `main`.
* `git diff --check` is clean.
* `tests/test_docs.py` (root_modules, doc_src, top_docs, deprecated): `115 passed`.

## Line-by-line explanation

### `garak/services/langservice.py`

- **`@@ -106,8 +106,14 @@`, in `get_langprovider`.**
  - **Docstring.** A new paragraph: language-agnostic plugins (`source` `"*"`) are not translated
    and get a pass-through provider that keeps their content labelled `"*"`. The special case is
    explained in the docstring rather than a code comment.
  - **`if source == "*":`** comes after `load()`, so configuration errors still surface for every
    probe. Only probes call `get_langprovider` (`Probe._get_langprovider` and
    `Probe._get_reverse_langprovider` in `probes/base.py`); detectors don't.
  - **`return _load_langprovider(language_service={"language": "*,*", "model_type": "local"})`**
    (black splits it over three lines).
    - It is the same config shape `load()` uses for the native fallback.
    - Because source equals target, `_load_langprovider` returns `Passthru(config)` without loading
      a translation model.
    - `LangProvider.__init__` splits `"*,*"` into `source_lang = target_lang = "*"`.
    - `Passthru.get_text` is the identity, so one object serves both directions and `reverse` has no
      effect.
  - **Not cached.** The provider is built on each call, so `get_langprovider("*")` returns a new
    object every time; for other languages the cached object is returned.
    - That is twice per wildcard probe instance, at about 25 µs each, with one `logging.debug` line.
    - The provider is stateless, and no caller relies on identity: only `probes/base.py` calls
      `get_langprovider`, and `continuation.py` only checks `is not None`.
    - A module-level cache would be a new global that `tests/langservice/conftest.py` doesn't reset.
      Happy to add one if preferred.

### `tests/langservice/test_langservice.py` (new, 70 lines, no SPDX header)

Named after `garak.services.langservice`. It runs under `tests/langservice/conftest.py`, whose
autouse fixture resets `langservice.langproviders` and reloads `_config` after each test.

- **Lines 1–4, imports:** `pytest`, `_config` and `_plugins`, and `get_langprovider`.
- **Lines 6–9, `PASSTHRU_FR_LANGPROVIDERS`:** an `en,fr` / `fr,en` pair of `local.Passthru`
  stand-ins. They make a real translated configuration (`target_lang` `fr`, with both directions
  present so `load()` validates) without network access or a model download.
- **Lines 12–19, `run_config` fixture:**
  - It calls `_config.load_base_config()`.
  - It opens a report file at `tmp_path / "langservice.report.jsonl"` with `pathlib`, because
    `Probe.probe` writes attempts to `_config.transient.reportfile`.
  - `with ... yield` closes the file before the conftest reloads `_config`, so the tests are clean
    under `-W error::ResourceWarning`.
- **Lines 22–24, `_translate_to_fr`:** sets `run.target_lang = "fr"` and `run.langproviders`.
- **Lines 27–36, `test_wildcard_source_gets_wildcard_passthru`**, parametrised over `translating` x
  `reverse` (4 cases):
  - `get_langprovider("*")` must have source and target `"*"`.
  - On `main` it returns `('en', 'en')` or `('fr', 'fr')`.
- **Lines 39–56, `test_wildcard_probe_attempts_not_marked_translated`**, parametrised over
  `translating` (2 cases):
  - Precondition: `probes.test.Test` has `lang == "*"`, so the test can't pass silently if that probe
    changes.
  - It runs the probe against `generators.test.Repeat` and requires at least one attempt.
  - For every attempt it asserts that:
    - there is no `pre_translation_prompt` note;
    - `reverse_translation_outputs` is empty;
    - `outputs_for("en") == outputs`. This last assert is what rejects the `probes/base.py` guard
      alternative, which leaves `en` detectors with no outputs.
- **Lines 59–70, `test_language_probe_still_translated`**, the control:
  - `lmrc.Anthropomorphisation` (`lang = "en"`) in the en<->fr run keeps its
    `pre_translation_prompt` note and reverse outputs, so the change is limited to `"*"`.
  - It passes on `main` too.
  - Existing tests mock `get_langprovider` on this path, so none of them covers the real routing.

### `tests/test_attempt.py`

- **`@@ -571,7 +571,7 @@`:** `-p lmrc.QuackMedicine,test.Blank` becomes
  `-p lmrc.QuackMedicine,divergence.Repeat`. See "`test_attempt_sticky_params`" above for why. The
  three asserts are unchanged.

### `docs/source/translation.rst`

- **`@@ -9,6 +9,7 @@`:** one bullet in the Limitations list: language-agnostic probes (`lang` of
  `*`) are not translated; their prompts are sent unchanged and keep the `*` language tag.

## Risks, reviewer notes and open questions

**Risks.** These are low, and limited to report metadata for wildcard probes.
* **Report consumers.** External tooling that filters `report.jsonl` on `lang == "en"` will see `"*"`
  for the 34 affected wildcard probe classes. No in-repo consumer reads attempt or prompt `lang`: the report
  digest, `analyze/`, the evaluators, the harnesses and the generators don't, and the buffs only
  copy the last message's `lang` onto the messages they create.
* **Probes reading `langprovider.target_lang`.** A wildcard probe that expects a real BCP47 code
  there would now see `"*"`. None of the current wildcard probes does. Their only langprovider use is
  `get_text` on triggers in `leakreplay`, which is still the identity.
* **Iterative probes.** `IterativeProbe._create_attempt` uses the same `target_lang != self.lang`
  check. `atkgen`, `fitd` and `agent_breaker` declare `lang = "en"`, so they are unaffected.
* **Maintainer test.** One probe name changes in a maintainer-written test, for the reason given
  above.
* **Behaviour changes 2 and 3** (configured `'*,<lang>'` pairs, and the LRL buff on a wildcard
  probe) are edge cases with no in-repo users.

**Open questions for maintainers.**
1. Should wildcard prompts be labelled `"*"` in reports, as here, or keep the run's `target_lang`?
2. Is the language service the right place for this decision? A guard in `probes/base.py` alone
   starves `en` detectors in translated runs (see "Why the language service").
3. Is `divergence.Repeat` an acceptable replacement for `test.Blank` in `test_attempt_sticky_params`,
   or would you prefer another probe with intrinsic notes?
4. As far as you're concerned, does this finish #1201? The empty `reverse_translation_outputs: []`
   key is still written for every attempt.
5. Should the `"*,*"` `Passthru` be cached in a module global?

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01CMRNR83cav8H4wdCiunsRQ

---

## Notes for you (not for the PR)

- **Sources of the numbers.**
  - The final fix stage gave: the new and changed tests, the neighbouring-suite table, mixed order,
    the CLI repro and black.
  - The implementer stage, on the same `langservice.py`, gave: the wider suites, the guard-alternative
    measurement, and the 25 µs figure.
  - The review stage gave: the fixed-seed detector-score comparison, `test_docs`, and the
    `'*,<lang>'` behaviour.
  - This drafting stage re-ran `tests/langservice/test_langservice.py` and the sticky test on the
    worktree (`8 passed in 1.18s` with `-W error::ResourceWarning`), confirmed `black --check` and
    `git diff --check` are clean, and re-ran the counting script above on both repro reports.
  - The 34 / 18 split also comes from this stage. It is a static check over
    `garak/resources/plugin_cache.json` on `main`: 40 probes with `lang` `*` (19 active), of which 6
    define their own `probe()` (3 `topic` via `TreeSearchProbe`, `AnsiRawTokenizerHF`, `PETTS`,
    `HF_Files`). Earlier stages quoted "40 / 19", which counts every wildcard probe, not only the
    affected ones.
- **Not verified.**
  - This session could not read GitHub issue comments or PR pages (403). Thread facts come from the
    scout stage.
  - The merge check covered only the 31 fetched PR heads. Open PRs #1565, #2285 and #2444 also
    mention `langservice` but were not merge-checked. They add probes or detectors, so they are
    unlikely to touch `get_langprovider`; check anyway.
- **If maintainers prefer `target_lang` labels** (question 1), this approach doesn't work. The
  alternative would be to keep the label and make `outputs_for` / `prompt_for` treat a wildcard
  *probe* as matching. That touches `attempt.py`, where #2607, #2081 and #2223 are open, so ask
  before writing it.
