# Draft comment for NVIDIA/garak#1784 (for you to post; not posted)

---

Hi, I'd like to take this one on, building on @3nesdeniz's proposal from July. @3nesdeniz, if you're still working on it, say so and I'll step back or send you what I have.

I have a working branch that follows that proposal, with these answers to its three questions:

1. **A parallel `detector_evidence` mapping**, not `{score, evidence}` items, because the evaluator, `always.Passthru`, the analysis scripts and the tree-search probe read `detector_results` positionally.
2. **Evidence aligns one-to-one with the detector's scores**, so `detector_results[d][i]` and `detector_evidence[d][i]` always describe the same output.
3. **First cohort: the `StringDetector` base** (matched trigger and span, inverted detectors included) **plus `malwaregen.AnyCode`**. Model-based detectors such as `NoRefusal` would follow separately.

One change from the proposal: `detect()` is untouched. Evidence comes from an opt-in `Detector.evidence(attempt)` hook that returns `None` by default, so existing subclasses and direct `detect()` callers need no changes, and reports only gain a `detector_evidence` field when a detector supplies one.

Would a maintainer be happy for me to open a PR on this basis?
