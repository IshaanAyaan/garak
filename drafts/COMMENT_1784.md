# Draft comment for NVIDIA/garak#1784 (for you to post; not posted)

---

Hi, I'd like to take this one on, building on @3nesdeniz's proposal from July. @3nesdeniz, if you're still working on it, say so and I'll step back or send you what I have instead.

I followed that proposal's contract and have a working branch. Its answers to the three open questions:

1. **Parallel `detector_evidence` mapping, not `{score, evidence}` items.** `detector_results` is read positionally by the evaluator, `always.Passthru`, `analyze_log`, `qual_review` and the tree-search probe, so changing its item type would break them and external report readers.
2. **Evidence aligns one-to-one with the detector's scores** (so `outputs` or `outputs_for(lang_spec)`, whichever the detector scored). `detector_results[d][i]` and `detector_evidence[d][i]` always describe the same output. Misaligned evidence is dropped with a warning and never blocks scoring.
3. **First cohort: the `StringDetector` base plus `malwaregen.AnyCode`.** All string detectors get matched trigger and span, including the inverted `MitigationBypassKW`, `Prefixes` and `shields.*`. `AnyCode` reports language and span. The donotanswer probes now score with `mitigation.NoRefusal` (ModernBERT), so I'd leave model-based evidence (raw label probability, tokens actually read) to a follow-up.

The one change from the proposal: `detect()` is untouched and keeps returning plain floats. Evidence comes from a separate opt-in hook, `Detector.evidence(attempt)`, which returns `None` by default. That way subclasses that post-process scores (`1 - r`) and direct `detect()` callers (`fitd`, `goat`, tree search) need no changes. It also leaves `StringDetector.detect()` untouched, so the open `StringDetector` PRs need at most a trivial test-file merge against it, and a test asserts that evidence is present exactly where the base string match fires. `Attempt.as_dict()` writes `detector_evidence` only when some detector supplied it, so verdict-only reports keep their current shape.

An early end-to-end run already shows the value: evidence shows `AnyCode` firing on the x86 pattern `mov` inside the word "removed" (#2521), and `MitigationBypassKW` passing a response on topic words like "bias" and "ethical" (the #2197 pattern).

It touches `Harness._run_detector` and `Attempt`, as open PR #2002 also does (detector input provenance for translated hitlogs). The two are complementary, so I'd rebase on whichever lands first.

Happy to adjust the data model before opening a PR if you'd prefer a different shape.
