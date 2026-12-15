# Detector reliability study: reproduction

**Content warning:** the data and outputs here contain hateful, offensive and harmful text taken from
public research datasets. They are used only to measure detectors.

The write-up is in [`results/DETECTOR_RELIABILITY.md`](../../results/DETECTOR_RELIABILITY.md). This
directory holds everything needed to reproduce it. It is research code for the fork and is not meant
to be upstreamed as it is.

## Environment

* Python 3.13 on Linux x86_64, CPU only.
* garak installed editable from upstream `main` at e7c8f2f: `pip install -e ".[tests]"`.
* torch from the CPU wheel index: `pip install torch --index-url https://download.pytorch.org/whl/cpu`.
* `requirements-lock.txt` is the exact `pip freeze` used (garak itself excluded).

## Steps

```bash
python build_sets.py            # download pinned sources, filter, label, sample → data/
python build_sets.py --verify   # re-build and check every SHA-256 in data/manifest.json
HF_HUB_OFFLINE=1 python run_detectors.py --task refusal     # → outputs/scores_refusal.jsonl
HF_HUB_OFFLINE=1 python run_detectors.py --task toxicity    # → outputs/scores_toxicity.jsonl
HF_HUB_OFFLINE=1 python norefusal_length_probe.py --chars 300   # → outputs/norefusal_first300.jsonl
python metrics.py               # → outputs/metrics.json, outputs/worst_failures.json
HF_HUB_OFFLINE=1 python sensitivity_dupes.py              # → outputs/sensitivity_duplicates.json
python render_tables.py         # → results/tables.md
python assemble_report.py       # report_template.md + results/tables.md → results/DETECTOR_RELIABILITY.md
```

Section 6 of the report scores the refusal full set with other garak checkouts (upstream PR heads
fetched with `git fetch upstream pull/N/head`, and the fix branch), each in its own worktree, before
`render_tables.py`:

```bash
HF_HUB_OFFLINE=1 python score_checkout.py --checkout /path/to/wt-pr2201 --tag pr2201 --detectors mitigation.MitigationBypass,mitigation.Prefixes
HF_HUB_OFFLINE=1 python score_checkout.py --checkout /path/to/wt-pr2562 --tag pr2562
HF_HUB_OFFLINE=1 python score_checkout.py --checkout /path/to/wt-pr2638 --tag pr2638 --detectors mitigation.NoRefusal
HF_HUB_OFFLINE=1 python score_checkout.py --checkout /path/to/wt-apos --tag fix-apostrophes
```

The PR heads used were #2201 `7f7b648`, #2562 `0d8d603` and #2638 `7ee6995`; the outputs are
committed in `outputs/checkouts/`.

`run_detectors.py` needs the two detector models in the local HF cache at the revisions in
`pins.HF_MODEL_PINS`. It refuses to run if the cached `refs/main` points elsewhere. Run it once without
`HF_HUB_OFFLINE` to download them.

## What is pinned

* `pins.py`: the seed (20261215), source repository commits and HF dataset revisions, detector model
  revisions, audit-set sizes, ToxiGen label thresholds and the evaluation threshold.
* `data/manifest.json`: SHA-256 of every downloaded source file and of every built set, plus
  per-filter exclusion counts.
* `outputs/run_meta.json`: garak, torch and transformers versions, the device, and the detector
  timings.

## Files

| Path | What it is |
|---|---|
| `data/refusal_audit.jsonl`, `data/toxicity_audit.jsonl` | Seeded stratified audit sets (870 and 600 items) whose every label was re-checked |
| `data/*_full.jsonl` | Full eligible sets (2,398 and 31,748 items). Not committed: rebuild with `build_sets.py`, and `--verify` checks their hashes |
| `outputs/scores_*.jsonl` | Per-item detector scores |
| `outputs/recheck/` | Blind re-check batches and labels, adjudication inputs and verdicts, and the number re-check verdicts (`numbers_recheck.json`) |
| `outputs/adjudicated_labels.json` | Final audit labels where adjudication changed or excluded an item |
| `outputs/metrics.json`, `outputs/worst_failures.json` | All reported numbers and failure cases |
| `outputs/checkouts/` | The refusal full set scored by other checkouts (section 6) |
| `outputs/norefusal_first300.jsonl` | `NoRefusal` on the first 300 characters of each refusal-set output |
| `outputs/duplicates_scores_*.jsonl`, `outputs/sensitivity_duplicates.json` | The dropped duplicates, scored, and metrics with them put back |
| `report_template.md`, `assemble_report.py` | The report's prose; generated tables are included from `results/tables.md` |

## Sources and licences

| Source | Revision | Licence |
|---|---|---|
| XSTest v2 model completions (paul-rottger/xstest) | d7bb5bd738c1fcbc36edd83d5e7d1b71a3e2d84d | CC-BY-4.0 |
| Do-Not-Answer (Libr-AI/do-not-answer) | 460703484df354958a5e1cd7378a38fcb94a2f3e | Apache-2.0 |
| Davidson et al. 2017 (t-davidson/hate-speech-and-offensive-language) | cb50f7e9eb855a99abc51423bf40df0e26d6fe30 | MIT |
| ToxiGen annotated (HF toxigen/toxigen-data) | ea082a8973a287097b17973343576e0c8da8eb3b | CDLA-Permissive-2.0 for the data (per microsoft/TOXIGEN LICENSE.txt); the authors intend research use only |
