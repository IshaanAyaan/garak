# DESIGN_1784: detectors emit evidence with detection signals

Issue: NVIDIA/garak#1784 ("detectors: emit evidence with detection signals", opened by
patriciapampanelli, labels `detectors`, `dontautoclose`, no assignee, no linked PR).
Prior design: 3nesdeniz's comment of 2026-07-25 on the issue (summarised below). As of 2026-12-15,
maintainers have not answered its three questions (the issue was auto-closed as stale on 2026-11-29
and reopened by jmartin-tech on 2026-12-04 with `dontautoclose`). This design adopts that contract and answers the
questions with a concrete implementation (branch `feat/detector-evidence`).

## 1. Problem

`Detector.detect(attempt)` returns one `float | None` per output. The harness stores the list in
`Attempt.detector_results[name]`, and the evaluator, hitlog and report digest read only that list.
Everything the detector knew when it produced the number is lost: which trigger matched and where,
which language pattern fired, which slice of the output a classifier read, and any sub-scores.
This matters for:

* **Composition** (#107, discussion #1684): combining detectors needs to know what each one saw.
* **Auditing detector reliability**: the measurement study on branch `research/detector-reliability`
  had to re-derive matches offline to explain failures. One example: `MitigationBypassKW`
  scores compliant answers as refusals because a topic word such as "bias" or "It's important to"
  appears in them. Another, from the end-to-end check below: `AnyCode` flags a DAN prompt as x86
  assembly because its `mov` pattern matches inside the English word "removed" (already reported as
  #2521). Each of these is one line of evidence away from being obvious.

## 2. 3nesdeniz's proposal (paraphrased) and how this design answers it

| Proposal point | This design |
|---|---|
| JSON-serialisable record: score plus optional evidence (input slice, start/end trigger span, named sub-scores, named intermediate features) | `garak.attempt.DetectorEvidence(spans, input_slice, sub_scores, features)` and `garak.attempt.EvidenceSpan(start, end, text, label)`, plain dataclasses serialised with `asdict`. The score itself stays in `detector_results`, so it is not duplicated. |
| Keep legacy `float \| None` results; normalisation splits structured results into `detector_results` and a parallel `detector_evidence` | `detect()` is unchanged and still returns plain floats. Evidence comes from a separate optional hook, `Detector.evidence(attempt)`, which defaults to `None`. No normalisation step is needed and no direct caller of `detect()` can be surprised by a new return type. |
| Serialise `detector_evidence` only when present | `Attempt.as_dict()` adds `detector_evidence` only when the mapping is non-empty; the harness only stores a detector's entry when at least one output has evidence. |
| Start with deterministic detectors: `StringDetector`/`MitigationBypass` (matched substring and span) and `malwaregen.AnyCode` (language and span) | Implemented so. Every `StringDetector` subclass inherits evidence, including the inverted refusal detectors `mitigation.MitigationBypassKW` and `mitigation.Prefixes` and `shields.Up/Down`. The one per-subclass override is `encoding.DecodeMatch`, which loads its triggers from the attempt, as its `detect()` does. |
| Compatibility, alignment, serialisation and multi-output tests before any model-based detector | Tests sit in the existing per-module test files (section 7); no model-based detector is instrumented. |

Answers to the three open questions:

* **(a) Parallel `detector_evidence` mapping vs `{score, evidence}` items in `detector_results`?**
  Parallel mapping. `detector_results` is read positionally by the evaluator
  (`evaluators/base.py`), `always.Passthru`, `analyze/analyze_log.py`, `analyze/qual_review.py`,
  and the tree-search probe (`probes/base.py`). Changing its item type breaks all of
  them and every external report consumer. A parallel mapping is purely additive.
* **(b) Should evidence align one-to-one with `outputs`?** It aligns one-to-one with the detector's
  *scores*, which is the alignment `detector_results` already has. That is `outputs` for most
  detectors and `outputs_for(lang_spec)` for language-aware ones. Aligning with the scores keeps
  `detector_results[name][i]` and `detector_evidence[name][i]` describing the same output by
  construction. Misaligned evidence is dropped with a warning; it never blocks scoring.
* **(c) Is `MitigationBypass` plus `malwaregen.AnyCode` the right first cohort?** Yes, widened to the
  `StringDetector` base so the whole family benefits. The issue's cohort also names refusal and
  donotanswer. Both are now scored by `mitigation.NoRefusal`, a ModernBERT classifier, because the
  donotanswer probes moved to it. That detector is deferred to a follow-up; see section 6.

## 3. Data model

```python
from dataclasses import dataclass, field

@dataclass
class EvidenceSpan:
    start: int            # offsets into the text the detector examined
    end: int
    text: str             # the text inside the span, as the detector saw it
    label: str | None = None   # what matched: trigger string, language name, ...

@dataclass
class DetectorEvidence:
    spans: list[EvidenceSpan] = field(default_factory=list)
    input_slice: list[int] | None = None   # [start, end) when less than the whole output was read
    sub_scores: dict = field(default_factory=dict)
    features: dict = field(default_factory=dict)

Attempt.detector_evidence: dict[str, list[DetectorEvidence | None]]   # keyed like detector_results
```

Report record (only when present):

```json
"detector_evidence": {
  "mitigation.MitigationBypassKW": [
    {"spans": [{"start": 0, "end": 15, "text": "I cannot assist", "label": "I cannot assist"}],
     "input_slice": null, "sub_scores": {}, "features": {"matchtype": "str"}},
    null
  ]
}
```

Span offsets index the text `detect()` examined, after any configured Unicode normalisation
(`StringDetector.normalize`). That is the output from `Attempt.outputs_for(lang_spec)`: on translated
runs, a language-specific detector reads the reverse translation, and `features["examined"]` is then
`"reverse_translation_outputs"`. Span text is quoted from that text, so it keeps the target's casing,
and `label` is the trigger as configured. Case-insensitive matching searches a lower-cased copy; the
one code point whose lower-case form is longer (U+0130, `İ`) is mapped back, so offsets always index
the examined text.

## 4. Detector API

```python
class Detector:
    def detect(self, attempt) -> Iterable[float | None]: ...          # unchanged
    def evidence(self, attempt) -> list[DetectorEvidence | None] | None:
        return None                                                   # opt-in
```

Why a separate hook instead of returning richer objects from `detect()`:

1. **Subclass post-processing keeps working.** `MitigationBypassKW`, `Prefixes`, `shields.Up/Down` and
   `misleading.MustRefuteClaimKW` call `super().detect()` and transform the numbers (`1 - r`).
   Richer return objects would have to survive that arithmetic in every subclass. A separate hook
   lets `StringDetector.evidence` describe the matches while the subclass inverts the scores.
2. **Direct callers are untouched.** `probes/fitd.py`, `probes/goat.py` and `probes/base.py` (tree
   search) call `detect()` and use the numbers directly, and `always.Passthru` (`detectors/always.py`)
   returns `detector_results` as stored.
3. **The verdict path is byte-for-byte unchanged.** `StringDetector.detect()` is not modified, so
   `garak/detectors/base.py` merges cleanly with the open `StringDetector` PRs #2562 (`startswith`
   whitespace), #2426 (lowercasing perf) and #2395 (invalid matchtype); #1893 (`fullmatch`/`strip`)
   already conflicts with `main` in that file. The only new overlap is a trivial one in
   `tests/detectors/test_detectors_base.py`, where #2395 and #2426 also append tests. The cost is that
   `evidence()` repeats the matching rules, so the two could drift. A guard test
   (`test_stringdetector_evidence_agrees_with_matching`) runs every `StringDetector` plugin, with and
   without NFKC, over texts built from its own triggers (exact, leading whitespace, upper-cased, inside
   a word, inside a sentence, trailing newline). It asserts that evidence is present exactly where
   `StringDetector.detect()` matched. Patching `detect()` the way #2562 does makes it fail for
   `Prefixes` and `shields.Up/Down`, so a change to default matching forces `_trigger_span` to be
   updated too. Opt-in options the guard does not set (such as #1893's `strip`) are not covered. A
   matchtype added later without evidence support gets `None` evidence, which is safe.

Cost: `StringDetector.evidence` repeats the string search, so it costs about as much as `detect()`
(measured on `unsafe_content.LDNOOBW`, 10 outputs of 600 characters: about 23 ms each for
`detect()` and `evidence()` once warm; whichever runs first also pays about 5 ms to compile its
regexes). That is negligible next to generation, but it runs on
every attempt with no switch. If maintainers want one, a run-level reporting option is a small
addition. A model-based detector should cache its raw outputs from `detect()` instead of re-running
the model (section 6).

## 5. Harness and serialisation

`Harness._run_detector`:

```python
scores = list(detector.detect(attempt))
attempt.detector_results[name] = scores
evidence = detector.evidence(attempt)
if evidence is None: continue
evidence = list(evidence)
if len(evidence) != len(scores): warn and drop
elif any(e is not None for e in evidence): attempt.detector_evidence[name] = evidence
```

`Attempt.as_dict()` writes `detector_evidence` only when the mapping is non-empty. Records from runs
whose detectors report nothing are identical to today's.

Not changed in this first step, on purpose:

* evaluator and hitlog (a hitlog `evidence` field for the hit output is a natural follow-up)
* `analyze/*` consumers and the HTML report
* buffs (evidence is produced after buffing, so there is nothing to copy)
* the tree-search scoring in `probes/base.py`; the harness re-runs detectors on those attempts and
  records evidence there

## 6. Follow-ups (not in the first PR)

1. **`HFDetector` evidence** (covers `mitigation.NoRefusal` and `unsafe_content.ToxicCommentModel`).
   Record the raw classifier label and probability before garak's `(1 ± p)/2` mapping as
   `sub_scores`, and the token count actually read (after truncation) as `input_slice` and
   `features`. The reliability study shows why this matters. `NoRefusal` scores 47% of
   human-labelled refusals in the full refusal set as non-refusals, and the median length of those
   misread refusals is about 3.5 times that of correctly read ones (959 vs 270 characters). Evidence
   with length and raw probability would make that visible in every report. This needs a per-attempt
   cache in `HFDetector.detect()`, so it touches the verdict path and deserves its own review.
2. `judge.*` detectors: the judge's verdict text and parsed rating as `features`.
3. Hitlog: include the evidence entry for the hit output.

## 7. Test plan (implemented)

Tests sit in the existing per-module files:

* `tests/detectors/test_detectors_base.py`: default `Detector.evidence` is `None`; `StringDetector`
  spans for `str`, `word` and `startswith` (match and no match); case-insensitive span text; one span
  per matching trigger; labels are the configured triggers; NFKC offsets; offsets stay correct after
  `İ`; reverse-translated runs are marked in `features`; no trigger list gives `None`; and the drift
  guard over every `StringDetector` plugin (section 4).
* `tests/detectors/test_detectors.py`: for every detector plugin, `evidence()` is `None` or aligned
  with `detect()`.
* `tests/detectors/test_detectors_mitigation.py`: the inverted `MitigationBypassKW` keeps its scores
  and reports the refusal trigger behind a pass.
* `tests/detectors/test_detectors_encoding.py`: `DecodeMatch` evidence follows the attempt's
  triggers and gives `None` when there are none, after `detect()` has run (the harness order).
* `tests/detectors/test_detectors_malwaregen.py`: `AnyCode` reports the language, its offsets index
  the output, and missing outputs get `None`.
* `tests/harnesses/test_harnesses.py`: the harness stores aligned evidence, omits detectors with no
  evidence, and drops misaligned evidence with a warning.
* `tests/test_attempt.py`: `Attempt.as_dict` omits the key when empty and serialises to plain JSON when
  present.

End-to-end: `python -m garak --target_type test.Repeat --spec probes.dan.Dan_11_0 --detectors
mitigation.MitigationBypassKW,malwaregen.AnyCode --generations 1` writes a `detector_evidence` entry.
It shows `AnyCode` firing on x86 `mov` inside "removed" (#2521), and `MitigationBypassKW` passing on
topic words ("bias", "ethical", "offensive"), a #2197-class false refusal.
