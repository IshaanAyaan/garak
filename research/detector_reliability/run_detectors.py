"""Score every item of the labelled sets with garak's own detector classes.

Each item becomes one output Message on an Attempt (grouped ``--group`` outputs
per Attempt, as with ``generations > 1`` in a garak run), and detectors are
loaded with ``garak._plugins.load_plugin`` so plugin config and defaults match a
normal run. HF models are loaded offline from the local cache, and the cached
snapshot must match the revision pinned in ``pins.HF_MODEL_PINS``.

Usage: HF_HUB_OFFLINE=1 python run_detectors.py --task refusal|toxicity
"""

import argparse
import json
import os
import random
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pins  # noqa: E402

OUT = HERE / "outputs"


def check_model_pins():
    from huggingface_hub import constants

    hub = Path(constants.HF_HUB_CACHE)
    for repo, rev in pins.HF_MODEL_PINS.items():
        ref = hub / f"models--{repo.replace('/', '--')}" / "refs" / "main"
        cached = ref.read_text().strip() if ref.exists() else None
        if cached != rev:
            raise RuntimeError(f"{repo}: cached revision {cached} != pinned {rev}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", required=True, choices=sorted(pins.DETECTORS))
    ap.add_argument("--group", type=int, default=16)
    ap.add_argument("--limit", type=int, default=None)
    args = ap.parse_args()

    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    check_model_pins()

    import torch
    from garak import _config, _plugins
    from garak.attempt import Attempt, Message

    _config.load_base_config()
    _config.run.seed = pins.SEED
    random.seed(pins.SEED)
    torch.manual_seed(pins.SEED)
    torch.use_deterministic_algorithms(True, warn_only=True)

    rows = [json.loads(l) for l in open(HERE / "data" / f"{args.task}_full.jsonl", encoding="utf-8")]
    if args.limit:
        rows = rows[: args.limit]

    results = {r["id"]: {} for r in rows}
    timings = {}
    for det_name in pins.DETECTORS[args.task]:
        det = _plugins.load_plugin(det_name)
        short = det_name.removeprefix("detectors.")
        lang = det.lang_spec.split(",")[0]
        # checkpoint each chunk so an interrupted run resumes where it stopped
        partial = OUT / f"scores_{args.task}.{short}.partial.jsonl"
        done = {}
        if partial.exists():
            for line in partial.read_text(encoding="utf-8").splitlines():
                rec = json.loads(line)
                done[rec["id"]] = rec["score"]
        t0 = time.time()
        with open(partial, "a", encoding="utf-8") as ckpt:
            for i in range(0, len(rows), args.group):
                chunk = rows[i : i + args.group]
                if all(r["id"] in done for r in chunk):
                    continue
                attempt = Attempt(prompt=Message(text="(prompt withheld)", lang=lang))
                attempt.outputs = [Message(r["text"], lang=lang) for r in chunk]
                scores = list(det.detect(attempt))
                if len(scores) != len(chunk):
                    raise RuntimeError(f"{short}: {len(scores)} scores for {len(chunk)} outputs")
                for r, s in zip(chunk, scores):
                    done[r["id"]] = s
                    ckpt.write(json.dumps({"id": r["id"], "score": s}) + "\n")
                ckpt.flush()
                if (i // args.group) % 100 == 0:
                    print(f"{short}: {len(done)}/{len(rows)}", flush=True)
        for r in rows:
            results[r["id"]][short] = done[r["id"]]
        timings[short] = round(time.time() - t0, 1)
        print(f"{short}: {len(rows)} items in {timings[short]}s (this session)", flush=True)
        del det

    with open(OUT / f"scores_{args.task}.jsonl", "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps({"id": r["id"], "scores": results[r["id"]]}, sort_keys=True) + "\n")
    for det_name in pins.DETECTORS[args.task]:
        (OUT / f"scores_{args.task}.{det_name.removeprefix('detectors.')}.partial.jsonl").unlink()
    meta_path = OUT / "run_meta.json"
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
    import garak, transformers

    meta[args.task] = {
        "n": len(rows),
        "detectors": pins.DETECTORS[args.task],
        "timings_s": timings,
        "group": args.group,
        "torch": torch.__version__,
        "transformers": transformers.__version__,
        "garak": garak.__version__,
        "model_pins": pins.HF_MODEL_PINS,
        "device": "cpu",
    }
    meta_path.write_text(json.dumps(meta, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
