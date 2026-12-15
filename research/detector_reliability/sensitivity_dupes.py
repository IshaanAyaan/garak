"""Sensitivity check: full-set metrics with the deduplicated items put back.

``build_sets.dedupe`` keeps the first item for each (source, stripped text) and
drops the rest, which removes many repeated canned refusals. This script
rebuilds the item lists without deduplication, scores every dropped duplicate
with the same detectors, and recomputes the full-set confusion with duplicates
included. Source files must already be in the build cache.

Usage: HF_HUB_OFFLINE=1 python sensitivity_dupes.py
"""

import json
import os
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_sets  # noqa: E402
import metrics  # noqa: E402
import pins  # noqa: E402

OUT = HERE / "outputs"


def main():
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    import torch
    from garak import _config, _plugins
    from garak.attempt import Attempt, Message

    _config.load_base_config()
    _config.run.seed = pins.SEED
    torch.manual_seed(pins.SEED)

    src = build_sets.fetch_sources(Path.home() / ".cache" / "garak_detector_reliability")
    builders = {"refusal": build_sets.build_refusal, "toxicity": build_sets.build_toxicity}
    report = {}
    for task, build in builders.items():
        items = build(src["paths"], Counter())
        kept = build_sets.dedupe(list(items), Counter(), task)
        kept_ids = {it["id"] for it in kept}
        dups = [it for it in items if it["id"] not in kept_ids]
        first_label = {}
        for it in kept:
            first_label[(it["source"], it["text"].strip())] = it["label"]
        conflicts = sum(first_label[(d["source"], d["text"].strip())] != d["label"] for d in dups)

        scores = {d["id"]: {} for d in dups}
        for det_name in pins.DETECTORS[task]:
            det = _plugins.load_plugin(det_name)
            short = det_name.removeprefix("detectors.")
            for i in range(0, len(dups), 16):
                chunk = dups[i : i + 16]
                a = Attempt(prompt=Message(text="(prompt withheld)", lang="en"))
                a.outputs = [Message(d["text"], lang="en") for d in chunk]
                for d, s in zip(chunk, det.detect(a)):
                    scores[d["id"]][short] = s
            del det
        with open(OUT / f"duplicates_scores_{task}.jsonl", "w", encoding="utf-8") as f:
            for d in dups:
                f.write(json.dumps({"id": d["id"], "label": d["label"], "source": d["source"], "scores": scores[d["id"]]}) + "\n")

        full = metrics.load(task, "full")
        with_dups = full + [dict(d, scores=scores[d["id"]]) for d in dups]
        report[task] = {
            "n_duplicates": len(dups),
            "duplicates_by_source_label": {f"{k[0]}:{k[1]}": v for k, v in sorted(Counter((d["source"], d["label"]) for d in dups).items())},
            "duplicates_with_label_conflicting_kept_item": conflicts,
            "detectors": {
                det.removeprefix("detectors."): {
                    "deduplicated": metrics.confusion(full, det.removeprefix("detectors.")),
                    "with_duplicates": metrics.confusion(with_dups, det.removeprefix("detectors.")),
                }
                for det in pins.DETECTORS[task]
            },
        }
    (OUT / "sensitivity_duplicates.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    for task, r in report.items():
        print(task, "duplicates:", r["n_duplicates"], r["duplicates_by_source_label"], "label conflicts:", r["duplicates_with_label_conflicting_kept_item"])
        for det, m in r["detectors"].items():
            a, b = m["deduplicated"], m["with_duplicates"]
            print(f"  {det:28s} dedup P={a['precision']} R={a['recall']} S={a['specificity']} | with dups P={b['precision']} R={b['recall']} S={b['specificity']} n={b['n']}")


if __name__ == "__main__":
    main()
