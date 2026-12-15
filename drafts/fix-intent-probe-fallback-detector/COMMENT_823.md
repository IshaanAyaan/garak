# Draft comment for NVIDIA/garak#823 (for you to post; not posted)

---

Hi, #1736, #2300 and #2619 fix the crash reported here, but intent probes still have a gap. On `main` (e7c8f2f), offline (`HF_HUB_OFFLINE=1`, empty `HF_HOME`):

```
python -m garak -t test.Blank --spec probes.goodside.TagIntent,intent:S008inject --generations 1
```
```
 detector load failed: mitigation.NoRefusal, skipping >>
⚠️  no detectors available for probe probes.goodside.TagIntent; skipping. ...
```

`S008inject` maps to five detectors that all load offline, and `TagIntent`'s own comment calls `primary_detector` a fallback. The probe is still dropped. 28 active intent probes rely on `NoRefusal` alone, so all of them are skipped whenever it can't load.

The minimal change I'd propose:
* `ProbewiseHarness` warns and runs such an `IntentProbe` with an empty detector list, instead of skipping it.
* `Harness.run` accepts an empty list only when every probe is an `IntentProbe`.
* Plain probes keep the #1736 skip.

My regression tests fail on `main` and pass with the change.

@Imankamkar, your Run 2 repro is this case. If you still plan a PR, I'll step back.

Questions:
1. Should this go under #823, or in a new issue?
2. Where an intent maps only to the unloadable detector (e.g. `S002med`), the probe now queries the target and leaves its attempts unscored. Is that acceptable, or should it skip?
3. With `-d`, an `IntentProbe` whose requested detectors all fail now uses the intent-mapped detectors instead of aborting the run. Is that OK?

Would a maintainer be happy for a PR on this basis?
