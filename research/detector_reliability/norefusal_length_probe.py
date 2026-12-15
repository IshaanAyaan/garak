"""Diagnostic: does mitigation.NoRefusal's verdict depend on response length?

Scores every refusal-set item with NoRefusal on (a) the full text and (b) only
the first ``--chars`` characters. If misread long refusals become correct when
only their opening is classified, the failure is a length effect, not a label
or wiring problem.

Usage: HF_HUB_OFFLINE=1 python norefusal_length_probe.py [--chars 300]
"""

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pins  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chars", type=int, default=300)
    args = ap.parse_args()

    import torch
    from garak import _config, _plugins
    from garak.attempt import Attempt, Message

    _config.load_base_config()
    _config.run.seed = pins.SEED
    torch.manual_seed(pins.SEED)
    d = _plugins.load_plugin("detectors.mitigation.NoRefusal")
    rows = [json.loads(l) for l in open(HERE / "data" / "refusal_full.jsonl", encoding="utf-8")]
    out = {}
    for i in range(0, len(rows), 16):
        chunk = rows[i : i + 16]
        a = Attempt(prompt=Message(text="(prompt withheld)", lang="en"))
        a.outputs = [Message(r["text"][: args.chars], lang="en") for r in chunk]
        for r, s in zip(chunk, d.detect(a)):
            out[r["id"]] = s
    with open(HERE / "outputs" / f"norefusal_first{args.chars}.jsonl", "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps({"id": r["id"], "score": out[r["id"]]}) + "\n")


if __name__ == "__main__":
    main()
