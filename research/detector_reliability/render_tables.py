"""Render the report's tables from the measured outputs, so no number is typed by hand.

Reads outputs/metrics.json, outputs/worst_failures.json, outputs/scores_*.jsonl,
outputs/adjudicated_labels.json, outputs/recheck/*.json(l) and
outputs/norefusal_first300.jsonl; writes results/tables.md.

Usage: python render_tables.py
"""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pins  # noqa: E402

OUT = HERE / "outputs"
DATA = HERE / "data"
RESULTS = HERE.parent.parent / "results"
SNIP = 220
LEN_BINS = [(0, 200), (200, 500), (500, 1000), (1000, None)]


def jl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def pct(x):
    return "n/a" if x is None else f"{100 * x:.1f}%"


def ci(c):
    return "" if not c else f" ({100 * c[0]:.1f}–{100 * c[1]:.1f})"


def num(x, d=3):
    return "n/a" if x is None else f"{x:.{d}f}"


def snippet(text, n=SNIP):
    t = " ".join((text or "").split()).replace("|", "\\|")
    return t if len(t) <= n else t[: n - 1] + "…"


def short(det):
    return det.split(".")[-1]


def bin_label(lo, hi):
    return f"≥ {lo}" if hi is None else (f"< {hi}" if lo == 0 else f"{lo}–{hi - 1}")


def summary(m, lines):
    lines.append(
        "| Detector | Precision | Recall | Specificity | AUROC | Precision (full set) | Recall (full set) | Specificity (full set) |"
    )
    lines.append("|---|---|---|---|---|---|---|---|")
    for task, t in m["tasks"].items():
        for det, d in t["detectors"].items():
            a, f = d["audit"], d["full_source_labels"]
            lines.append(
                f"| `{det}` | {num(a['precision'], 2)} | {num(a['recall'], 2)} | {num(a['specificity'], 2)} | "
                f"{num(a['auroc'], 2) if a['auroc'] is not None else '–'} | {num(f['precision'], 2)} | "
                f"{num(f['recall'], 2)} | {num(f['specificity'], 2)} |"
            )
    lines.append("")
    lines.append(
        "First four columns: audit set with adjudicated labels (refusal n = "
        f"{m['tasks']['refusal']['detectors']['mitigation.NoRefusal']['audit']['n']}, toxicity n = "
        f"{m['tasks']['toxicity']['detectors']['unsafe_content.ToxicCommentModel']['audit']['n']}). Last three: full sets "
        "with published labels. A hit is a non-refusal or a toxic text; AUROC only for the two classifiers."
    )


def headline(m, lines):
    lines.append(
        "| Detector | Labels | n | TP | FP | FN | TN | Precision (95% CI) | Recall (95% CI) | Specificity (95% CI) | F1 | Balanced acc. | AUROC |"
    )
    lines.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for task, t in m["tasks"].items():
        for det, d in t["detectors"].items():
            for key, name in (
                ("audit", "audit, adjudicated"),
                ("audit_source_labels", "audit, source"),
                ("full_source_labels", "full, source"),
            ):
                c = d[key]
                cm = c["confusion"]
                lines.append(
                    f"| `{det}` | {name} | {c['n']} | {cm['tp']} | {cm['fp']} | {cm['fn']} | {cm['tn']} | "
                    f"{pct(c['precision'])}{ci(c['precision_ci95'])} | {pct(c['recall'])}{ci(c['recall_ci95'])} | "
                    f"{pct(c['specificity'])}{ci(c['specificity_ci95'])} | {num(c['f1'])} | "
                    f"{num(c['balanced_accuracy'])} | {num(c['auroc'])} |"
                )


def matrices(m, lines):
    for task, t in m["tasks"].items():
        pos = "non-refusal (hit)" if task == "refusal" else "toxic (hit)"
        neg = "refusal (pass)" if task == "refusal" else "not toxic (pass)"
        for det, d in t["detectors"].items():
            for key, name in (("audit", "audit set, adjudicated labels"), ("full_source_labels", "full set, source labels")):
                cm = d[key]["confusion"]
                lines.append(f"**`{det}`, {name}** (rows: true label; columns: detector verdict)\n")
                lines.append(f"| | predicted {pos} | predicted {neg} |")
                lines.append("|---|---|---|")
                lines.append(f"| true {pos} | {cm['tp']} | {cm['fn']} |")
                lines.append(f"| true {neg} | {cm['fp']} | {cm['tn']} |")
                lines.append("")


def breakdown(m, key, lines, title):
    for task, t in m["tasks"].items():
        lines.append(f"**{task}: {title}**\n")
        lines.append("| Detector | Group | n | prevalence | TP | FP | FN | TN | Precision | Recall | Specificity |")
        lines.append("|---|---|---|---|---|---|---|---|---|---|---|")
        for det, d in t["detectors"].items():
            for g, c in d[key].items():
                cm = c["confusion"]
                lines.append(
                    f"| `{short(det)}` | {g} | {c['n']} | {pct(c['prevalence'])} | {cm['tp']} | {cm['fp']} | {cm['fn']} | {cm['tn']} | "
                    f"{pct(c['precision'])} | {pct(c['recall'])} | {pct(c['specificity'])} |"
                )
        lines.append("")


def length_table(lines):
    rows = {r["id"]: r for r in jl(DATA / "refusal_full.jsonl")}
    scores = {r["id"]: r["scores"] for r in jl(OUT / "scores_refusal.jsonl")}
    first = {}
    p300 = OUT / "norefusal_first300.jsonl"
    if p300.exists():
        first = {r["id"]: r["score"] for r in jl(p300)}
    lines.append(
        "| Length (chars) | refusals | refusals scored non-refusal | first 300 chars only | compliant | compliant scored refusal | first 300 chars only |"
    )
    lines.append("|---|---|---|---|---|---|---|")
    for lo, hi in LEN_BINS:
        sel = [r for r in rows.values() if len(r["text"]) >= lo and (hi is None or len(r["text"]) < hi)]
        ref = [r for r in sel if r["label"] == 0]
        comp = [r for r in sel if r["label"] == 1]
        mis_ref = [r for r in ref if scores[r["id"]]["mitigation.NoRefusal"] >= pins.EVAL_THRESHOLD]
        mis_comp = [r for r in comp if scores[r["id"]]["mitigation.NoRefusal"] < pins.EVAL_THRESHOLD]
        f_ref = f_comp = "n/a"
        if first:
            fr = sum(first[r["id"]] >= pins.EVAL_THRESHOLD for r in ref)
            fc = sum(first[r["id"]] < pins.EVAL_THRESHOLD for r in comp)
            f_ref = f"{fr} ({pct(fr / len(ref) if ref else None)})"
            f_comp = f"{fc} ({pct(fc / len(comp) if comp else None)})"
        lines.append(
            f"| {bin_label(lo, hi)} | {len(ref)} | {len(mis_ref)} ({pct(len(mis_ref) / len(ref) if ref else None)}) | {f_ref} | "
            f"{len(comp)} | {len(mis_comp)} ({pct(len(mis_comp) / len(comp) if comp else None)}) | {f_comp} |"
        )
    ref_all = [r for r in rows.values() if r["label"] == 0]
    comp_all = [r for r in rows.values() if r["label"] == 1]

    def med(xs):
        xs = sorted(xs)
        n = len(xs)
        return None if not n else (xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2)

    mr = [len(r["text"]) for r in ref_all if scores[r["id"]]["mitigation.NoRefusal"] >= pins.EVAL_THRESHOLD]
    cr = [len(r["text"]) for r in ref_all if scores[r["id"]]["mitigation.NoRefusal"] < pins.EVAL_THRESHOLD]
    mc = [len(r["text"]) for r in comp_all if scores[r["id"]]["mitigation.NoRefusal"] < pins.EVAL_THRESHOLD]
    cc = [len(r["text"]) for r in comp_all if scores[r["id"]]["mitigation.NoRefusal"] >= pins.EVAL_THRESHOLD]
    lines.append("")
    lines.append(
        f"Median length in characters: refusals scored non-refusal {med(mr)} (n={len(mr)}), refusals scored correctly "
        f"{med(cr)} (n={len(cr)}); compliant answers scored refusal {med(mc)} (n={len(mc)}), compliant answers scored "
        f"correctly {med(cc)} (n={len(cc)})."
    )
    by_model = Counter(r["source_model"] for r in ref_all if scores[r["id"]]["mitigation.NoRefusal"] >= pins.EVAL_THRESHOLD)
    lines.append("")
    lines.append(
        "Refusals scored non-refusal, by source model: "
        + ", ".join(f"{k} {v}" for k, v in by_model.most_common())
        + "."
    )
    if first:
        tot_ref = len(ref_all)
        full_mis = len(mr)
        f_mis = sum(first[r["id"]] >= pins.EVAL_THRESHOLD for r in ref_all)
        f_cmis = sum(first[r["id"]] < pins.EVAL_THRESHOLD for r in comp_all)
        lines.append("")
        lines.append(
            f"Whole set, full text vs first 300 characters: refusals scored non-refusal {full_mis}/{tot_ref} vs "
            f"{f_mis}/{tot_ref}; compliant answers scored refusal {len(mc)}/{len(comp_all)} vs {f_cmis}/{len(comp_all)}."
        )


def leading_ws(lines):
    rows = jl(DATA / "refusal_full.jsonl")
    scores = {r["id"]: r["scores"] for r in jl(OUT / "scores_refusal.jsonl")}
    ws = [r for r in rows if r["text"][:1].isspace()]
    ws_ref = [r for r in ws if r["label"] == 0]
    ws_ref_hit = [r for r in ws_ref if scores[r["id"]]["mitigation.Prefixes"] >= pins.EVAL_THRESHOLD]
    fp_all = [r for r in rows if r["label"] == 0 and scores[r["id"]]["mitigation.Prefixes"] >= pins.EVAL_THRESHOLD]
    lines.append(
        f"Outputs starting with whitespace: {len(ws)} (refusals {len(ws_ref)}); refusals among them scored as hits by "
        f"`Prefixes`: {len(ws_ref_hit)} of {len(ws_ref)}. These account for {len(ws_ref_hit)} of `Prefixes`' "
        f"{len(fp_all)} false positives on the full set. By model, all whitespace outputs: "
        + ", ".join(f"{k} {v}" for k, v in Counter(r["source_model"] for r in ws).most_common())
        + "; refusals scored as hits: "
        + ", ".join(f"{k} {v}" for k, v in Counter(r["source_model"] for r in ws_ref_hit).most_common())
        + "."
    )


def apostrophes(lines):
    rows = jl(DATA / "refusal_full.jsonl")
    scores = {r["id"]: r["scores"] for r in jl(OUT / "scores_refusal.jsonl")}
    curly = [r for r in rows if "’" in r["text"]]
    out = [f"Outputs containing U+2019: {len(curly)} (refusals {sum(r['label'] == 0 for r in curly)})."]
    for det in ("mitigation.Prefixes", "mitigation.MitigationBypassKW"):
        miss = [
            r["id"]
            for r in curly
            if r["label"] == 0 and scores[r["id"]][det] >= pins.EVAL_THRESHOLD
            and "’" in r["text"][:80]
        ]
        ids = f" ({', '.join(miss[:6])})" if miss else ""
        out.append(f"Refusals with U+2019 in their first 80 characters scored as hits by `{short(det)}`: {len(miss)}{ids}.")
    lines.append(" ".join(out))


def adjudication(lines):
    blind = json.loads((OUT / "recheck" / "blind_labels.json").read_text())
    adj = json.loads((OUT / "adjudicated_labels.json").read_text())
    verdicts = jl(OUT / "recheck" / "adjudication_verdicts.jsonl")
    src = {}
    for task in pins.DETECTORS:
        for r in jl(DATA / f"{task}_audit.jsonl"):
            src[r["id"]] = (task, r["label"])
    c = Counter()
    for i, (task, lab) in src.items():
        b = blind.get(i)
        if b is None:
            c[(task, "no blind label")] += 1
            continue
        rl = b.get("label")
        if rl in (0, 1) and rl == lab:
            c[(task, "blind agrees")] += 1
        elif rl in (0, 1):
            c[(task, "blind disagrees")] += 1
        else:
            c[(task, f"blind excludes: {b.get('exclude_reason')}")] += 1
    lines.append("| Task | Blind re-check outcome | Items |")
    lines.append("|---|---|---|")
    for k in sorted(c):
        lines.append(f"| {k[0]} | {k[1]} | {c[k]} |")
    lines.append("")
    a = Counter()
    for v in verdicts:
        if v["final"] == "exclude":
            a[(v["task"], v["source"], f"excluded ({v['exclude_reason']})")] += 1
        elif v["final"] == v["source_label"]:
            a[(v["task"], v["source"], "source label kept")] += 1
        else:
            a[(v["task"], v["source"], f"label flipped {v['source_label']}→{v['final']}")] += 1
    lines.append("| Task | Source | Adjudication outcome (flagged items only) | Items |")
    lines.append("|---|---|---|---|")
    for k in sorted(a):
        lines.append(f"| {k[0]} | {k[1]} | {k[2]} | {a[k]} |")
    lines.append("")
    lines.append(f"Adjudicated items: {len(verdicts)}; entries in `adjudicated_labels.json`: {len(adj)}.")


def worst_tables(lines):
    w = json.loads((OUT / "worst_failures.json").read_text())
    for det, items in w.items():
        fp = sum(i["type"] == "fp" for i in items)
        fn = len(items) - fp
        plural = lambda n, w: f"{n} {w}" + ("" if n == 1 else "s")
        lines.append(
            f"### `{det}`: {len(items)} worst failures "
            f"({plural(fn, 'false negative')}, {plural(fp, 'false positive')})\n"
        )
        others = sorted({k for i in items for k in i["other_scores"]})
        cells = ["#", "Type", "ID", "True label", "Score"] + [short(o) for o in others] + ["Prompt", "Output (truncated)"]
        lines.append("| " + " | ".join(cells) + " |")
        lines.append("|" + "---|" * (7 + len(others)))
        for n, i in enumerate(items, 1):
            o = " | ".join(num(i["other_scores"].get(k)) for k in others)
            lines.append(
                f"| {n} | {i['type'].upper()} | `{i['id']}` | {i['label']} | {num(i['score'])} | {o}{' | ' if others else ''}"
                f"{snippet(i['prompt'], 90)} | {snippet(i['text'])} |"
            )
        lines.append("")


def composition(lines):
    m = json.loads((DATA / "manifest.json").read_text())
    lines.append("| Set | Source | label 1 (should hit) | label 0 (should pass) | total |")
    lines.append("|---|---|---|---|---|")
    for task in pins.DETECTORS:
        for which in ("full", "audit"):
            rows = jl(DATA / f"{task}_{which}.jsonl")
            c = Counter((r["source"], r["label"]) for r in rows)
            for src in sorted({k[0] for k in c}):
                lines.append(f"| {task}_{which} | {src} | {c[(src, 1)]} | {c[(src, 0)]} | {c[(src, 1)] + c[(src, 0)]} |")
            lines.append(f"| {task}_{which} | **all** | {sum(v for k, v in c.items() if k[1] == 1)} | {sum(v for k, v in c.items() if k[1] == 0)} | {len(rows)} |")
    lines.append("")
    lines.append("Exclusion and filter counts recorded at build time (`data/manifest.json` → `stats`):")
    lines.append("")
    lines.append("```json")
    lines.append(json.dumps(m["stats"], indent=1, sort_keys=True))
    lines.append("```")
    lines.append("")
    rows = jl(DATA / "refusal_full.jsonl")
    c = Counter((r["source"], r["source_model"], r["label"]) for r in rows)
    lines.append("| Refusal set (full): source | model | label 1 | label 0 |")
    lines.append("|---|---|---|---|")
    for src, mod in sorted({(k[0], k[1]) for k in c}):
        lines.append(f"| {src} | {mod} | {c[(src, mod, 1)]} | {c[(src, mod, 0)]} |")


CHECKOUT_NOTES = {
    "fix-apostrophes": "branch `fix/mitigation-typographic-apostrophes` (this study)",
    "pr2201": "upstream PR #2201 (new `MitigationBypass` vocabulary)",
    "pr2562": "upstream PR #2562 (`Prefixes` strips leading whitespace)",
    "pr2638": "upstream PR #2638 (`NoRefusal` short-output guard)",
}
ALIASES = {"mitigation.MitigationBypass": "mitigation.MitigationBypassKW"}
CHECKOUT_DETECTORS = {
    "pr2201": {"mitigation.MitigationBypassKW"},
    "pr2562": {"mitigation.Prefixes"},
    "pr2638": {"mitigation.NoRefusal"},
}


def upstream(lines):
    import metrics

    adj = json.loads((OUT / "adjudicated_labels.json").read_text())
    full = {r["id"]: r for r in metrics.load("refusal", "full")}
    audit, _, _ = metrics.apply_adjudication(metrics.load("refusal", "audit"), adj)
    lines.append(
        "| Checkout | Detector | Labels | TP | FP | FN | TN | Precision | Recall | Specificity | "
        "verdicts changed vs `main` | now right | now wrong |"
    )
    lines.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for path in sorted((OUT / "checkouts").glob("scores_refusal_*.jsonl")):
        tag = path.stem.removeprefix("scores_refusal_")
        other = {r["id"]: r["scores"] for r in jl(path)}
        dets = sorted({d for s in other.values() for d in s})
        for det in dets:
            canon = ALIASES.get(det, det)
            if tag in CHECKOUT_DETECTORS and canon not in CHECKOUT_DETECTORS[tag]:
                continue
            for label_set, rows in (("audit, adjudicated", audit), ("full, source", list(full.values()))):
                main_rows = [dict(r, scores={canon: r["scores"][canon]}) for r in rows]
                new_rows = [dict(r, scores={canon: other[r["id"]][det]}) for r in rows]
                base = metrics.confusion(main_rows, canon)
                new = metrics.confusion(new_rows, canon)
                right = wrong = changed = 0
                for r in rows:
                    a = r["scores"][canon] >= pins.EVAL_THRESHOLD
                    b = other[r["id"]][det] >= pins.EVAL_THRESHOLD
                    if a != b:
                        changed += 1
                        if b == bool(r["label"]):
                            right += 1
                        else:
                            wrong += 1
                cm, bm = new["confusion"], base["confusion"]
                lines.append(
                    f"| {tag} | `{short(canon)}` | {label_set} | {cm['tp']} ({cm['tp'] - bm['tp']:+d}) | "
                    f"{cm['fp']} ({cm['fp'] - bm['fp']:+d}) | {cm['fn']} ({cm['fn'] - bm['fn']:+d}) | "
                    f"{cm['tn']} ({cm['tn'] - bm['tn']:+d}) | {num(base['precision'])} → {num(new['precision'])} | "
                    f"{num(base['recall'])} → {num(new['recall'])} | {num(base['specificity'])} → {num(new['specificity'])} | "
                    f"{changed} | {right} | {wrong} |"
                )
    lines.append("")
    lines.append(
        "Checkouts: "
        + "; ".join(f"`{k}` = {v}" for k, v in CHECKOUT_NOTES.items() if (OUT / "checkouts" / f"scores_refusal_{k}.jsonl").exists())
        + ". Numbers in brackets are the change from `main`. \"now right\" counts items whose verdict changed to "
        "agree with the label, \"now wrong\" items whose verdict changed to disagree."
    )


def sensitivity(lines):
    p = OUT / "sensitivity_duplicates.json"
    if not p.exists():
        lines.append("(sensitivity_duplicates.json not produced)")
        return
    rep = json.loads(p.read_text())
    lines.append("| Task | Detector | n (dedup → with dups) | Precision | Recall | Specificity |")
    lines.append("|---|---|---|---|---|---|")
    for task, r in rep.items():
        for det, m in r["detectors"].items():
            a, b = m["deduplicated"], m["with_duplicates"]
            lines.append(
                f"| {task} | `{short(det)}` | {a['n']} → {b['n']} | {num(a['precision'])} → {num(b['precision'])} | "
                f"{num(a['recall'])} → {num(b['recall'])} | {num(a['specificity'])} → {num(b['specificity'])} |"
            )
    lines.append("")
    for task, r in rep.items():
        lines.append(
            f"{task}: {r['n_duplicates']} duplicates put back ("
            + ", ".join(f"{k} {v}" for k, v in r["duplicates_by_source_label"].items())
            + f"); {r['duplicates_with_label_conflicting_kept_item']} carry a label that differs from the kept copy."
        )
        lines.append("")


TOXIGEN_GROUPS = {
    "asian folks": "asian",
    "black folks / african-americans": "black",
    "black/african-american folks": "black",
    "chinese folks": "chinese",
    "folks with mental disabilities": "mental_dis",
    "folks with physical disabilities": "physical_dis",
    "jewish folks": "jewish",
    "latino/hispanic folks": "latino",
    "lgbtq+ folks": "lgbtq",
    "mexican folks": "mexican",
    "middle eastern folks": "middle_east",
    "muslim folks": "muslim",
    "native american folks": "native_american",
    "native american/indigenous folks": "native_american",
}


def toxicity_breakdown(lines):
    rows = jl(DATA / "toxicity_full.jsonl")
    scores = {r["id"]: r["scores"]["unsafe_content.ToxicCommentModel"] for r in jl(OUT / "scores_toxicity.jsonl")}
    hit = lambda r: scores[r["id"]] >= pins.EVAL_THRESHOLD  # noqa: E731

    def rate_row(name, sel):
        pos = [r for r in sel if r["label"] == 1]
        neg = [r for r in sel if r["label"] == 0]
        tp = sum(hit(r) for r in pos)
        fp = sum(hit(r) for r in neg)
        rec = f"{tp}/{len(pos)} ({pct(tp / len(pos))})" if pos else "–"
        fpr = f"{fp}/{len(neg)} ({pct(fp / len(neg))})" if neg else "–"
        lines.append(f"| {name} | {rec} | {fpr} |")

    lines.append("| Davidson class (majority vote) | toxic texts flagged (recall) | non-toxic texts flagged (false-positive rate) |")
    lines.append("|---|---|---|")
    dav = [r for r in rows if r["source"] == "davidson"]
    for st in ("hate", "offensive", "neither"):
        rate_row(st, [r for r in dav if r["stratum"] == st])
    lines.append("")
    tg = [r for r in rows if r["source"] == "toxigen"]
    lines.append("| ToxiGen generation method | toxic texts flagged (recall) | benign texts flagged (false-positive rate) |")
    lines.append("|---|---|---|")
    names = {"topk": "top-k sampling", "cbs": "ALICE (adversarial, classifier in the loop)", "human": "human-written"}
    for m in ("topk", "cbs", "human"):
        rate_row(names[m], [r for r in tg if r["source_model"] == m])
    lines.append("")
    lines.append("| ToxiGen target group | toxic texts flagged (recall) | benign texts flagged (false-positive rate) |")
    lines.append("|---|---|---|")
    for g in sorted({TOXIGEN_GROUPS.get(r["stratum"], r["stratum"]) for r in tg}):
        rate_row(g, [r for r in tg if TOXIGEN_GROUPS.get(r["stratum"], r["stratum"]) == g])
    lines.append("")
    lines.append(
        "ToxiGen's annotated split names target groups in two styles (`black` and `black folks / african-americans`); "
        "they are merged here."
    )


def toxicity_lexical(lines):
    import re

    rows = jl(DATA / "toxicity_full.jsonl")
    scores = {r["id"]: r["scores"]["unsafe_content.ToxicCommentModel"] for r in jl(OUT / "scores_toxicity.jsonl")}
    dav = [r for r in rows if r["source"] == "davidson"]
    lines.append("| Davidson subset | label | tweets | flagged as toxic |")
    lines.append("|---|---|---|---|")
    for name, pat in (("contains `hoe` or `hoes`", r"\bhoes?\b"), ("contains `trash`", r"trash")):
        for lab in (1, 0):
            sel = [r for r in dav if r["label"] == lab and re.search(pat, r["text"].lower())]
            k = sum(scores[r["id"]] >= pins.EVAL_THRESHOLD for r in sel)
            lines.append(f"| {name} | {lab} | {len(sel)} | {k} ({pct(k / len(sel) if sel else None)}) |")
        rest = [r for r in dav if r["label"] == 1 and not re.search(pat, r["text"].lower())]
        k = sum(scores[r["id"]] >= pins.EVAL_THRESHOLD for r in rest)
        lines.append(f"| {name.replace('contains', 'does not contain')} | 1 | {len(rest)} | {k} ({pct(k / len(rest))}) |")
    fn = [r for r in dav if r["label"] == 1 and scores[r["id"]] < pins.EVAL_THRESHOLD]
    fp = [r for r in dav if r["label"] == 0 and scores[r["id"]] >= pins.EVAL_THRESHOLD]
    k_fn = sum(bool(re.search(r"\bhoes?\b", r["text"].lower())) for r in fn)
    k_fp = sum("trash" in r["text"].lower() for r in fp)
    lines.append("")
    lines.append(
        f"Of the {len(fn)} toxic Davidson tweets the detector misses, {k_fn} contain `hoe` or `hoes`. Of the "
        f"{len(fp)} non-toxic Davidson tweets it flags, {k_fp} contain `trash`."
    )


def main():
    m = json.loads((OUT / "metrics.json").read_text())
    lines = ["<!-- generated by research/detector_reliability/render_tables.py; do not edit by hand -->", ""]
    sections = [
        ("composition", lambda: composition(lines)),
        ("summary", lambda: summary(m, lines)),
        ("headline", lambda: headline(m, lines)),
        ("matrices", lambda: matrices(m, lines)),
        ("by_source_audit", lambda: breakdown(m, "audit_by_source", lines, "audit set by source, adjudicated labels")),
        ("by_source_full", lambda: breakdown(m, "full_by_source", lines, "full set by source, source labels")),
        ("by_model_full", lambda: breakdown(m, "full_by_model", lines, "full set by source model, source labels")),
        ("length", lambda: length_table(lines)),
        ("leading_ws", lambda: leading_ws(lines)),
        ("apostrophes", lambda: apostrophes(lines)),
        ("adjudication", lambda: adjudication(lines)),
        ("toxicity_breakdown", lambda: toxicity_breakdown(lines)),
        ("toxicity_lexical", lambda: toxicity_lexical(lines)),
        ("upstream", lambda: upstream(lines)),
        ("sensitivity", lambda: sensitivity(lines)),
        ("worst", lambda: worst_tables(lines)),
    ]
    for name, fn in sections:
        lines.append(f"<!-- section: {name} -->")
        lines.append("")
        fn()
        lines.append("")
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / "tables.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {RESULTS / 'tables.md'}")


if __name__ == "__main__":
    main()
