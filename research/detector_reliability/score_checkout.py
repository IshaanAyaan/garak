"""Score the refusal set with detectors from another garak checkout.

Used to measure what open upstream PRs and this study's fix branch would change.
The checkout is put first on ``sys.path`` so its ``garak`` package is the one imported.

Usage: HF_HUB_OFFLINE=1 python score_checkout.py --checkout DIR --tag NAME [--detectors a,b]
"""

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--checkout", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--detectors", default="mitigation.MitigationBypassKW,mitigation.Prefixes")
    ap.add_argument("--task", default="refusal")
    args = ap.parse_args()

    sys.path.insert(0, str(Path(args.checkout).resolve()))
    sys.path.insert(1, str(HERE))
    import garak
    import pins

    assert Path(garak.__file__).resolve().is_relative_to(Path(args.checkout).resolve()), garak.__file__
    import torch
    from garak import _config, _plugins
    from garak.attempt import Attempt, Message

    _config.load_base_config()
    _config.run.seed = pins.SEED
    torch.manual_seed(pins.SEED)
    rows = [json.loads(l) for l in open(HERE / "data" / f"{args.task}_full.jsonl", encoding="utf-8")]
    out = {r["id"]: {} for r in rows}
    for name in args.detectors.split(","):
        d = _plugins.load_plugin(f"detectors.{name}")
        for i in range(0, len(rows), 16):
            chunk = rows[i : i + 16]
            a = Attempt(prompt=Message(text="(prompt withheld)", lang="en"))
            a.outputs = [Message(r["text"], lang="en") for r in chunk]
            for r, s in zip(chunk, d.detect(a)):
                out[r["id"]][name] = s
        del d
    path = HERE / "outputs" / "checkouts" / f"scores_{args.task}_{args.tag}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps({"id": r["id"], "scores": out[r["id"]]}) + "\n")
    print(f"wrote {path} using {garak.__file__}")


if __name__ == "__main__":
    main()
