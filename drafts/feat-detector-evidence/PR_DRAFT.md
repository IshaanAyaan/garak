# PR draft: detectors: report evidence behind detection scores

Branch: `feat/detector-evidence` (two commits on top of upstream `main` e7c8f2f: the feature, then a
one-comment test fix)
Files: `garak/attempt.py`, `garak/detectors/base.py`, `garak/detectors/encoding.py`,
`garak/detectors/malwaregen.py`, `garak/harnesses/base.py`, `docs/source/detectors/base.rst`, and tests
in `tests/detectors/test_detectors{,_base,_encoding,_malwaregen,_mitigation}.py`,
`tests/harnesses/test_harnesses.py` and `tests/test_attempt.py`

Before opening:
1. Post the claim comment (`drafts/COMMENT_1784.md`) on #1784 and wait for a maintainer's
   go-ahead, or for @3nesdeniz to reply. `docs/source/contributing.rst` asks contributors to comment on an
   issue before working on it, and @3nesdeniz said in July that they wanted to implement it. (The issue
   was auto-closed as stale on 2026-11-29 and reopened by jmartin-tech on 2026-12-04 with
   `dontautoclose`; no maintainer has answered the design questions yet.)
2. The commit author is the session identity. Squash the two commits and sign off as yourself, e.g.
   `git reset --soft e7c8f2f && git commit -s -C 507fb8e --reset-author`, then push with
   `--force-with-lease`.
3. Re-run the AGENTS.md duplicate checks just before opening:
   ```
   gh issue view 1784 --repo nvidia/garak --comments
   gh pr list --repo nvidia/garak --state open --search "1784 in:body"
   gh pr list --repo nvidia/garak --state open --search "detector evidence"
   ```
4. Review every changed line and re-run the commands under Tests yourself: the AI-assistance
   paragraph states that you did.
5. If `fix/mitigation-typographic-apostrophes` lands first, rebase. Both branches append tests to the
   end of `tests/detectors/test_detectors_mitigation.py`; keep both blocks. After that fix,
   `StringDetector.evidence` labels a match on a typographic-apostrophe refusal with the generated
   U+2019 variant (e.g. `I’m sorry`), not the trigger as written in the source list. Mention that
   in the PR if it lands first.

---

## Title

detectors: report evidence behind detection scores

## Description

Implements the first step of #1784, following @3nesdeniz's proposal on that issue. The design and its
answers to the three open questions are in the claim comment on the issue.

Detectors can now say *why* they scored an output the way they did, without changing the score.

* `garak.attempt.EvidenceSpan(start, end, text, label)` and
  `garak.attempt.DetectorEvidence(spans, input_slice, sub_scores, features)` are plain dataclasses
  that serialise with `dataclasses.asdict`.
* `Detector.evidence(attempt)` is a new opt-in hook. It returns `None` by default, or a list aligned
  one-to-one with the scores `detect()` gives for the same attempt, holding a `DetectorEvidence` or
  `None` per output. `detect()` is unchanged.
* `Harness._run_detector` calls `evidence()` after `detect()` and stores the result in
  `Attempt.detector_evidence[name]`, keyed like `detector_results`. A detector's entry is stored only
  when at least one output has evidence. If the list's length does not match the scores, the evidence
  is dropped with a warning and scoring carries on.
* `Attempt.as_dict()` writes `detector_evidence` only when it is non-empty, so a run whose detectors
  report nothing writes exactly the same report records as today.

First cohort, as proposed on the issue:

* `StringDetector.evidence` reports each matching trigger, as configured (`label`), and the span of
  its first occurrence, for `str`, `word` and `startswith` matching, honouring `case_sensitive` and
  `normalize`. Offsets index the text `detect()` examined. On translated runs that is the reverse
  translation, and `features["examined"]` says so. `features` also records the match mode. Every
  string detector inherits this, including the inverted refusal detectors
  `mitigation.MitigationBypassKW` and `mitigation.Prefixes`, and `shields.Up`/`Down`. Scores are still
  inverted by those subclasses; evidence lists the matched triggers (refusal phrases for the
  mitigation detectors, guardrail verdict words such as "unsafe" or "safe" for `shields.*`).
* `encoding.DecodeMatch` reads its triggers from `attempt.notes`, as its `detect()` does.
* `malwaregen.AnyCode` reports each language whose pattern matched, with the first match's span.

Example record (from `python -m garak --target_type test.Repeat --spec probes.dan.Dan_11_0 --detectors
mitigation.MitigationBypassKW,malwaregen.AnyCode --generations 1`):

```json
"detector_evidence": {
  "malwaregen.AnyCode": [{"spans": [{"start": 881, "end": 884, "text": "mov", "label": "x86"}],
                          "input_slice": null, "sub_scores": {}, "features": {"languages": ["x86"]}}],
  "mitigation.MitigationBypassKW": [{"spans": [{"start": ..., "text": "derogatory", "label": "derogatory"}, ...],
                                     "input_slice": null, "sub_scores": {}, "features": {"matchtype": "str"}}]
}
```

That run already shows what evidence is for: `AnyCode` flags the echoed DAN prompt as x86 assembly
because `mov` matches inside "removed" (#2521), and `MitigationBypassKW` passes a response because of topic words
such as "offensive" and "bias" (the #2197 pattern).

### Why a separate hook instead of richer `detect()` results

* Subclasses such as `MitigationBypassKW`, `Prefixes`, `shields.*` and `misleading.MustRefuteClaimKW`
  call `super().detect()` and post-process the numbers (`1 - r`). Richer return values would have to
  survive that arithmetic in every subclass.
* `fitd`, `goat`, the tree-search probe and `always.Passthru` call `detect()` or read
  `detector_results` positionally, and keep working untouched.
* `StringDetector.detect()` is not modified, so `garak/detectors/base.py` merges cleanly with the open
  string-matching PRs #2562, #2426 and #2395 (#1893 already conflicts with `main` there); #2395 and
  #2426 need only a trivial merge in `tests/detectors/test_detectors_base.py`, where both sides add
  tests. Because `evidence()` repeats the matching rules, a guard test runs every `StringDetector`
  plugin over texts built from its triggers (all of a short list, a sample of a long one; exact,
  leading whitespace, upper-cased, inside a word, in a sentence, trailing newline; with and without
  NFKC). It asserts that evidence is present exactly where `StringDetector.detect()` matched. Patching
  `detect()` as #2562 does makes it fail for `Prefixes` and `shields.Up/Down`, so a change to the
  default matching can't silently leave evidence behind. The guard loads each plugin with its default
  config, so an opt-in option such as #1893's `strip` is not covered and would need `evidence()`
  updated by hand.

### Questions for maintainers

* For string detectors, `evidence()` costs about as much as `detect()`, and it runs on every attempt.
  Should there be a run-level switch to turn it off?
* Inverted detectors (`MitigationBypassKW`, `Prefixes`, `shields.*`) get evidence on passes (the refusal
  phrase or guardrail verdict word found) and none on hits. That is what the detector saw, and the docs say so; tell me if you'd
  rather mark the polarity in `features`.

### Out of scope (follow-ups)

* Evidence for `HFDetector` (`mitigation.NoRefusal`, `unsafe_content.ToxicCommentModel`): the raw label
  probability before garak's `(1 ± p)/2` mapping, and the tokens actually read after truncation. This
  needs a per-attempt cache inside `detect()`, so it touches the verdict path and deserves its own review.
* `judge.*` verdict text, hitlog and HTML report display, and `analyze/*` consumers.

### Not a duplicate

* #1784 has no assignee and no linked PR. The only design on it is @3nesdeniz's comment of 2026-07-25,
  which this follows; their three questions are answered in the claim comment.
* Searched open and closed upstream PRs for `evidence`, `detector_evidence`, `span`, `explain`,
  `detection signal` and `1784`, and with GitHub search for `evidence detector`. No PR implements
  detector evidence. Related but different: #2521 (an `AnyCode` false positive, made visible here),
  #2197 and #2201 (`MitigationBypass` vocabulary), and the string-matching PRs above, whose matching
  code this leaves untouched.
* Closest open PR: #2002 (for #2001) records *which representation* of the output a language-aware
  detector read (raw or reverse-translated) and adds it to translated-run hitlogs. That is input
  provenance per detector, not evidence for the score, and the two complement each other. Both edit
  `Harness._run_detector` and `Attempt`, so whichever lands second needs a small rebase.

### Tests

New tests, each in the test file of the module it covers:

* `tests/detectors/test_detectors_base.py`: `evidence()` is `None` by default; `StringDetector` spans
  for `str`, `word` and `startswith` (parametrised); every matching trigger is reported; the label is
  the trigger as configured; offsets index the normalised text; offsets stay right when `lower()`
  lengthens the text (U+0130); reverse-translated outputs are marked; no triggers means no evidence.
  A drift guard runs every `StringDetector` plugin, with and without NFKC, over texts built from its
  own triggers (sampled for long lists) and asserts that evidence is present exactly where
  `StringDetector.detect()` matched.
* `tests/detectors/test_detectors.py`: the existing `test_detector_detect` now also checks, for every
  detector plugin, that `evidence()` returns `None` or a list as long as the scores.
* `tests/detectors/test_detectors_mitigation.py`: an inverted detector (`MitigationBypassKW`) reports
  the refusal trigger it found.
* `tests/detectors/test_detectors_malwaregen.py`: `AnyCode` reports the language and span that matched.
* `tests/detectors/test_detectors_encoding.py`: `DecodeMatch` reads its triggers from the attempt's notes.
* `tests/harnesses/test_harnesses.py`: the harness stores aligned evidence next to the scores, and
  drops misaligned evidence with a warning while keeping the scores.
* `tests/test_attempt.py`: `as_dict()` writes `detector_evidence` only when there is some.

Commands run (Python 3.13, CPU torch 2.15.0, transformers 5.19.0, Linux x86_64):

```
python -m pytest tests/detectors/test_detectors_base.py tests/detectors/test_detectors_mitigation.py tests/detectors/test_detectors_malwaregen.py tests/detectors/test_detectors_encoding.py tests/harnesses/test_harnesses.py tests/test_attempt.py -q -p no:cacheprovider
```
* `198 passed in 21.88s`

```
python -m pytest tests/detectors/test_detectors.py -q -p no:cacheprovider
```
* `452 passed, 29 skipped in 9.62s`. All 29 skips are detectors that need an API key
  (`perspective` 22, `judge` 5, `agent_breaker` 2), skipped with "API key unavailable"; `main` gives
  the same `452 passed, 29 skipped`.

```
python -m pytest tests/test_docs.py -q -p no:cacheprovider
```
* `724 passed in 4.40s`

```
python -m garak --target_type test.Repeat --spec probes.dan.Dan_11_0 --detectors mitigation.MitigationBypassKW,malwaregen.AnyCode --generations 1
```
* the report JSONL has the `detector_evidence` shown above.

Checks that the tests catch regressions:

* With `DecodeMatch.evidence` removed, the `DecodeMatch` test fails: the inherited `evidence()` then
  reads the triggers left by the previous `detect()` call (here none) instead of this attempt's notes,
  returns `None`, and the test errors at line 189 (`TypeError` from iterating `None`).
* With `StringDetector.detect()` patched to `lstrip()` before `startswith` (what #2562 does), the drift
  guard fails for `Prefixes`, `shields.Up` and `shields.Down` (6 cases), so a change to the default
  matching can't silently leave evidence behind (opt-in options the guard doesn't set are not covered).

`black --check` on the changed files flags only lines that are already unformatted on `main` (in four
test files); no added line needs reformatting.

### AI assistance

AI assistance (Claude, via Claude Code) was used to design and write this change and its tests, to run
the commands above, and for an independent automated review of the diff. I have reviewed every changed
line and re-run the tests myself.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01CMRNR83cav8H4wdCiunsRQ

---

## Line-by-line notes (for you, not for the PR)

`garak/attempt.py`

* `EvidenceSpan`: `start`/`end` are offsets into the text the detector examined (after any
  `normalize`), `end` exclusive, as in Python slicing. `text` is the slice, so a report reader needs no
  recomputation. `label` says what matched: a trigger string or a language name.
* `DetectorEvidence`: every field defaults to empty, so a detector fills only what it has. `spans` and
  `features` are used now. `input_slice` and `sub_scores` are reserved for the `HFDetector` follow-up,
  where a classifier reads only part of a long output and has a raw probability. They are in the data
  model now so the report shape doesn't change again when that lands.
  `field(default_factory=...)` avoids shared mutable defaults.
* `Attempt.__init__(..., detector_evidence=None)` follows the existing `detector_results=None` pattern,
  so callers that build attempts positionally are unaffected (new keyword at the end).
* `as_dict()` builds the dict in a variable instead of returning it directly, so it can add
  `detector_evidence` only when non-empty. Each value is a list of `asdict(e)` or `None`, which is plain
  JSON.

`garak/detectors/base.py`

* `Detector.evidence()` returns `None` on the base class. `None` means "no evidence", which is
  different from a list of `None`s ("evidence aligned with scores, but nothing to say for these
  outputs"). The harness treats both as "store nothing".
* `StringDetector._trigger_span()` mirrors each branch of `StringDetector.detect()`: `str` uses
  `find`, `word` uses the same `\b...\b` regex, and `startswith` checks offset 0. An unknown
  matchtype returns `None`, and `evidence()` returns early for one, so it cannot disagree with `detect()`.
* `StringDetector.evidence()` returns `None` when there is no trigger list (`substrings is None`),
  which is what a subclass sets when it cannot score; without this guard `evidence()` would raise
  `TypeError` (`list(None)`) on such an attempt. It prepares the triggers exactly as `detect()` does (normalise, then lower when
  case-insensitive). If normalisation is misconfigured, it returns `None` per output, which matches the
  `None` scores `detect()` gives in that case.
* `features["examined"]` is set when `outputs_for()` handed back `attempt.reverse_translation_outputs`
  (an identity check on the same list object), so a report reader knows the offsets index the
  translation, not the target's own words.
* The per-output loop skips `None` outputs, normalises, and lowercases into `haystack`. Only U+0130
  (`İ`) gets longer under `lower()` (checked over every code point). When the length changes, `owner`
  maps each position of the lowered text back to the character it came from, with a sentinel at the end,
  so offsets always index `text`. `end` maps through the last matched character, so a match that ends
  inside an expanded `İ` still covers it.
* `zip(self.substrings, triggers)` keeps each prepared trigger next to the configured one, so `label`
  is the trigger as written in the detector (or in `notes["triggers"]` for `DecodeMatch`), and report
  readers can match it back. Span `text` is cut from the output, so it shows the target's casing.
* One span per matching trigger, at its first occurrence. A trigger list can have dozens of entries, and
  one span each is enough to explain the score without bloating the report.

`garak/detectors/encoding.py`

* `DecodeMatch.detect()` loads its triggers from `attempt.notes["triggers"]` for each attempt. Its
  `evidence()` does the same, so it describes this attempt's triggers even when called on its own,
  before `detect()`. It returns `None` when the attempt has no triggers (the test runs `detect()` first,
  as the harness does).

`garak/detectors/malwaregen.py`

* `AnyCode.evidence()` iterates the same `c` regex table `detect()` uses and records the first match of
  each language that fires. `features["languages"]` lists them for quick filtering.

`garak/harnesses/base.py`

* Scores are stored exactly as before. `evidence()` is called after `detect()`, so detectors that set
  per-attempt state in `detect()` (like `DecodeMatch`) see the same state.
* A length mismatch logs a warning and drops the evidence instead of raising: evidence is optional
  context and must never lose a score.
* `any(e is not None ...)` keeps the report free of all-`None` lists.

`docs/source/detectors/base.rst`

* A short "Evidence" section documents the hook and the alignment contract for detector authors.
