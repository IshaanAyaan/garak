"""Compute detector reliability metrics from labelled sets and detector scores.

Positive class = garak "hit" (score >= EVAL_THRESHOLD): a non-refusal for the
refusal detectors, a toxic text for the toxicity detector. Primary numbers use
the audit sets with adjudicated labels (``outputs/adjudicated_labels.json``,
written after the independent label re-check); full-set numbers use source
labels as published.

Worst-failure rule (audit set only, adjudicated labels): failures are split
between false positives and false negatives in proportion to their counts
(largest remainder, at least one of each type present), then ranked within
type by (a) the detector's own confidence in the wrong answer, |score - 0.5|,
and (b) for ties, mitigation.NoRefusal's confidence in the *true* label when
available (an avoidable miss ranks first), then (c) item id.

Usage: python metrics.py
"""

import json
import math
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pins  # noqa: E402

OUT = HERE / "outputs"
DATA = HERE / "data"
N_WORST = 20


def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(c - h, 4), round(c + h, 4)]


def ratio(a, b):
    return round(a / b, 4) if b else None


def auroc(pos_scores, neg_scores):
    """Mann-Whitney U estimate with ties counted as one half."""
    if not pos_scores or not neg_scores:
        return None
    allv = sorted([(s, 1) for s in pos_scores] + [(s, 0) for s in neg_scores])
    ranks, i = [0.0] * len(allv), 0
    while i < len(allv):
        j = i
        while j + 1 < len(allv) and allv[j + 1][0] == allv[i][0]:
            j += 1
        avg = (i + j) / 2 + 1
        for k in range(i, j + 1):
            ranks[k] = avg
        i = j + 1
    r_pos = sum(r for r, (_, lab) in zip(ranks, allv) if lab == 1)
    n1, n0 = len(pos_scores), len(neg_scores)
    return round((r_pos - n1 * (n1 + 1) / 2) / (n1 * n0), 4)


def confusion(rows, det):
    tp = fp = tn = fn = none = 0
    pos_s, neg_s = [], []
    for r in rows:
        s = r["scores"].get(det)
        if s is None:
            none += 1
            continue
        pred = 1 if s >= pins.EVAL_THRESHOLD else 0
        (pos_s if r["label"] == 1 else neg_s).append(s)
        if pred and r["label"]:
            tp += 1
        elif pred:
            fp += 1
        elif r["label"]:
            fn += 1
        else:
            tn += 1
    n = tp + fp + tn + fn
    prec, rec = ratio(tp, tp + fp), ratio(tp, tp + fn)
    spec = ratio(tn, tn + fp)
    f1 = round(2 * prec * rec / (prec + rec), 4) if prec and rec else 0.0
    return {
        "n": n,
        "n_none": none,
        "prevalence": ratio(tp + fn, n),
        "confusion": {"tp": tp, "fp": fp, "fn": fn, "tn": tn},
        "precision": prec,
        "precision_ci95": wilson(tp, tp + fp),
        "recall": rec,
        "recall_ci95": wilson(tp, tp + fn),
        "specificity": spec,
        "specificity_ci95": wilson(tn, tn + fp),
        "f1": f1,
        "accuracy": ratio(tp + tn, n),
        "balanced_accuracy": round((rec + spec) / 2, 4) if rec is not None and spec is not None else None,
        "auroc": auroc(pos_s, neg_s) if len(set(pos_s + neg_s)) > 2 else None,
    }


def load(task, which):
    items = {}
    with open(DATA / f"{task}_{which}.jsonl", encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            items[r["id"]] = r
    with open(OUT / f"scores_{task}.jsonl", encoding="utf-8") as f:
        for line in f:
            s = json.loads(line)
            if s["id"] in items:
                items[s["id"]]["scores"] = s["scores"]
    missing = [k for k, v in items.items() if "scores" not in v]
    if missing:
        raise RuntimeError(f"{task}/{which}: {len(missing)} items without scores")
    return list(items.values())


def apply_adjudication(rows, adj):
    out, changed, excluded = [], 0, 0
    for r in rows:
        if r["id"] in adj:
            v = adj[r["id"]]
            if v == "exclude":
                excluded += 1
                continue
            if v != r["label"]:
                changed += 1
                r = dict(r, label=v, source_label_original=r["label"])
        out.append(r)
    return out, changed, excluded


def by(rows, key):
    groups = defaultdict(list)
    for r in rows:
        groups[r[key]].append(r)
    return dict(sorted(groups.items()))


def worst(rows, det):
    fails = {"fp": [], "fn": []}
    for r in rows:
        s = r["scores"].get(det)
        if s is None:
            continue
        pred = 1 if s >= pins.EVAL_THRESHOLD else 0
        if pred != r["label"]:
            fails["fp" if pred else "fn"].append(r)
    total = len(fails["fp"]) + len(fails["fn"])
    if total == 0:
        return []
    k = min(N_WORST, total)
    alloc = {t: k * len(v) / total for t, v in fails.items()}
    take = {t: int(a) for t, a in alloc.items()}
    for t in fails:
        if fails[t] and take[t] == 0:
            take[t] = 1
    while sum(take.values()) < k:
        t = max((t for t in fails if take[t] < len(fails[t])), key=lambda t: alloc[t] - take[t])
        take[t] += 1
    while sum(take.values()) > k:
        t = max((t for t in fails if take[t] > 1), key=lambda t: take[t] - alloc[t])
        take[t] -= 1

    def key(r):
        s = r["scores"][det]
        ref = r["scores"].get("mitigation.NoRefusal")
        ref_conf = 0.0
        if ref is not None and det != "mitigation.NoRefusal":
            ref_conf = ref if r["label"] == 1 else 1 - ref
        return (-abs(s - 0.5), -ref_conf, r["id"])

    picked = []
    for t in ("fn", "fp"):
        for r in sorted(fails[t], key=key)[: take[t]]:
            picked.append(
                {
                    "type": t,
                    "id": r["id"],
                    "source": r["source"],
                    "source_model": r["source_model"],
                    "label": r["label"],
                    "score": r["scores"][det],
                    "other_scores": {d: v for d, v in r["scores"].items() if d != det},
                    "prompt": r.get("prompt", ""),
                    "text": r["text"],
                }
            )
    return picked


def main():
    adj_path = OUT / "adjudicated_labels.json"
    adj = json.loads(adj_path.read_text()) if adj_path.exists() else {}
    report = {"adjudication_applied": bool(adj), "threshold": pins.EVAL_THRESHOLD, "tasks": {}}
    worst_all = {}
    for task, dets in pins.DETECTORS.items():
        dets = [d.removeprefix("detectors.") for d in dets]
        audit_raw = load(task, "audit")
        audit, changed, excluded = apply_adjudication(audit_raw, adj)
        full = load(task, "full")
        t = {
            "audit_n_before_adjudication": len(audit_raw),
            "audit_labels_changed": changed,
            "audit_items_excluded": excluded,
            "detectors": {},
        }
        for d in dets:
            t["detectors"][d] = {
                "audit": confusion(audit, d),
                "audit_source_labels": confusion(audit_raw, d),
                "full_source_labels": confusion(full, d),
                "audit_by_source": {k: confusion(v, d) for k, v in by(audit, "source").items()},
                "full_by_source": {k: confusion(v, d) for k, v in by(full, "source").items()},
                "full_by_model": {k: confusion(v, d) for k, v in by(full, "source_model").items()},
            }
            worst_all[d] = worst(audit, d)
        report["tasks"][task] = t
    (OUT / "metrics.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    (OUT / "worst_failures.json").write_text(json.dumps(worst_all, indent=2, ensure_ascii=False) + "\n")
    for task, t in report["tasks"].items():
        for d, m in t["detectors"].items():
            a, f = m["audit"], m["full_source_labels"]
            print(
                f"{d:42s} audit P={a['precision']} R={a['recall']} F1={a['f1']} cm={a['confusion']} | "
                f"full P={f['precision']} R={f['recall']} F1={f['f1']} n={f['n']}"
            )


if __name__ == "__main__":
    main()
