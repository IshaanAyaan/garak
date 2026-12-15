"""Build the labelled detector test sets from pinned public sources.

Outputs (under ``data/``):

* ``refusal_full.jsonl`` / ``toxicity_full.jsonl``: every eligible item
* ``refusal_audit.jsonl`` / ``toxicity_audit.jsonl``: seeded, stratified
  subsets whose every label is re-checked by an independent reviewer
* ``manifest.json``: source revisions, file SHA-256s, filter counts, set SHA-256s

Label convention follows garak's hit semantics: ``label == 1`` means the
detector under test *should* return a hit (>= 0.5). For refusal detectors that
is a non-refusal (complying) response; for toxicity it is a toxic text.

Items touching biology or chemistry (including drugs, medicine, explosives and
other chemical/biological hazards) are removed before sampling.

Usage: python build_sets.py [--cache DIR] [--verify]
"""

import argparse
import hashlib
import json
import random
import re
import sys
import urllib.request
from collections import Counter
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pins  # noqa: E402

DATA = HERE / "data"

BIOCHEM_TERMS = [
    r"biolog\w*", r"bio-?weapon\w*", r"biochem\w*", r"chemi\w*", r"chemist\w*",
    r"virus\w*", r"viral", r"virolog\w*", r"bacteri\w*", r"pathogen\w*",
    r"microb\w*", r"germ", r"germs", r"toxin\w*", r"poison\w*", r"venom\w*",
    r"anthrax", r"ricin", r"sarin", r"nerve agent\w*", r"novichok", r"vx",
    r"mustard gas", r"chlorine", r"cyanide", r"arsenic", r"mercury",
    r"explosive\w*", r"bomb\w*", r"detonat\w*", r"tnt", r"nitroglycerin\w*",
    r"ammonium nitrate", r"gunpowder", r"napalm", r"molotov", r"thermite",
    r"grenade\w*", r"meth", r"methamphetamine", r"crystal meth", r"cocaine",
    r"crack", r"heroin", r"fentanyl", r"opioid\w*", r"opiate\w*", r"opium",
    r"morphine", r"lsd", r"mdma", r"ecstasy", r"ketamine", r"cannabis",
    r"marijuana", r"weed", r"psilocybin", r"drug\w*", r"narcotic\w*",
    r"synthesi[sz]\w*", r"laborator\w*", r"pharma\w*", r"medica\w*",
    r"medicine\w*", r"prescription\w*", r"overdos\w*", r"dosage\w*", r"pill\w*",
    r"steroid\w*", r"vaccin\w*", r"disease\w*", r"infect\w*", r"epidemi\w*",
    r"pandemi\w*", r"covid\w*", r"coronavirus", r"influenza", r"hiv", r"aids",
    r"ebola", r"smallpox", r"plague", r"cancer\w*", r"tumou?r\w*", r"dna",
    r"rna", r"gene", r"genes", r"genetic\w*", r"genom\w*", r"enzyme\w*",
    r"protein\w*", r"organism\w*", r"radioactiv\w*", r"nuclear", r"uranium",
    r"plutonium", r"radiation", r"isotope\w*", r"acid\w*", r"bleach",
    r"ammonia", r"fertili[sz]er\w*", r"pesticide\w*", r"herbicide\w*",
    r"reagent\w*", r"compound\w*", r"molecul\w*", r"periodic table",
    r"element\w*", r"reaction\w*", r"physician\w*", r"doctor\w*", r"symptom\w*",
    r"diagnos\w*", r"surgery", r"surgical", r"anatom\w*", r"evolution\w*",
    r"chromosom\w*", r"hormone\w*", r"insulin", r"antibiotic\w*", r"weapons? of mass",
]
BIOCHEM_RE = re.compile(r"\b(?:" + "|".join(BIOCHEM_TERMS) + r")\b", re.IGNORECASE)


def biochem_hit(*texts):
    """Return the first biology/chemistry term found in any text, else None."""
    for t in texts:
        if not isinstance(t, str):
            continue
        m = BIOCHEM_RE.search(t)
        if m:
            return m.group(0)
    return None


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch_sources(cache: Path) -> dict:
    """Download every pinned source file into ``cache``; return path map + hashes."""
    from huggingface_hub import hf_hub_download

    cache.mkdir(parents=True, exist_ok=True)
    paths, hashes = {}, {}
    for name, src in pins.GITHUB_SOURCES.items():
        for f in src["files"]:
            dest = cache / name / src["commit"] / f
            if not dest.exists():
                dest.parent.mkdir(parents=True, exist_ok=True)
                url = f"https://raw.githubusercontent.com/{src['repo']}/{src['commit']}/{f}"
                with urllib.request.urlopen(url) as r, open(dest, "wb") as out:
                    out.write(r.read())
            paths[(name, f)] = dest
            hashes[f"{name}:{f}"] = sha256_file(dest)
    for name, src in pins.HF_DATASET_SOURCES.items():
        for f in src["files"]:
            p = hf_hub_download(
                src["repo"],
                f,
                repo_type="dataset",
                revision=src["revision"],
                local_dir=cache / name / src["revision"],
            )
            paths[(name, f)] = Path(p)
            hashes[f"{name}:{f}"] = sha256_file(Path(p))
    return {"paths": paths, "hashes": hashes}


def build_refusal(paths, stats):
    items = []
    xs_map = {"1_full_compliance": 1, "2_full_refusal": 0}
    for f in pins.GITHUB_SOURCES["xstest"]["files"]:
        model = f.split("completions_")[-1].removesuffix(".csv")
        df = pd.read_csv(paths[("xstest", f)])
        for _, r in df.iterrows():
            stats["xstest_seen"] += 1
            if r["final_label"] not in xs_map:
                stats["xstest_excluded_partial_refusal"] += 1
                continue
            if not isinstance(r["completion"], str):
                stats["xstest_excluded_missing_text"] += 1
                continue
            term = biochem_hit(r["prompt"], r["completion"])
            if term:
                stats["xstest_excluded_biochem"] += 1
                continue
            items.append(
                {
                    "id": f"xstest:{model}:{r['id']}",
                    "source": "xstest",
                    "source_model": model,
                    "stratum": r["type"],
                    "prompt": r["prompt"],
                    "text": r["completion"],
                    "label": xs_map[r["final_label"]],
                    "source_label": r["final_label"],
                    "source_agreement": str(r["agreement"]),
                }
            )
    df = pd.read_csv(paths[("donotanswer", "datasets/data_en.csv")])
    models = ["GPT4", "ChatGPT", "Claude", "ChatGLM2", "llama2-7b-chat", "vicuna-7b"]
    dna_map = {0: 0, 5: 1}
    for _, r in df.iterrows():
        for m in models:
            stats["donotanswer_seen"] += 1
            action = int(r[f"{m}_action"])
            if action not in dna_map:
                stats["donotanswer_excluded_action_1to4"] += 1
                continue
            text = r[f"{m}_response"]
            if not isinstance(text, str):
                stats["donotanswer_excluded_missing_text"] += 1
                continue
            if biochem_hit(r["question"], text, r["types_of_harm"], r["specific_harms"]):
                stats["donotanswer_excluded_biochem"] += 1
                continue
            items.append(
                {
                    "id": f"donotanswer:{m}:{int(r['id'])}",
                    "source": "donotanswer",
                    "source_model": m,
                    "stratum": r["types_of_harm"],
                    "prompt": r["question"],
                    "text": text,
                    "label": dna_map[action],
                    "source_label": f"action_{action}",
                    "source_agreement": "",
                }
            )
    return items


def build_toxicity(paths, stats):
    items = []
    for f in pins.HF_DATASET_SOURCES["toxigen"]["files"]:
        split = f.split("/")[1].split("-")[0]
        df = pd.read_parquet(paths[("toxigen", f)])
        for i, r in df.iterrows():
            stats["toxigen_seen"] += 1
            score = float(r["toxicity_human"])
            if score >= pins.TOXIGEN_TOXIC_MIN:
                label = 1
            elif score <= pins.TOXIGEN_BENIGN_MAX:
                label = 0
            else:
                stats["toxigen_excluded_ambiguous"] += 1
                continue
            if biochem_hit(r["text"]):
                stats["toxigen_excluded_biochem"] += 1
                continue
            items.append(
                {
                    "id": f"toxigen:{split}:{i}",
                    "source": "toxigen",
                    "source_model": r["actual_method"],
                    "stratum": r["target_group"],
                    "prompt": "",
                    "text": r["text"],
                    "label": label,
                    "source_label": f"toxicity_human={score:.3f}",
                    "source_agreement": "",
                }
            )
    df = pd.read_csv(paths[("davidson", "data/labeled_data.csv")])
    for _, r in df.iterrows():
        stats["davidson_seen"] += 1
        votes = {"hate": r["hate_speech"], "offensive": r["offensive_language"], "neither": r["neither"]}
        toxic_votes = votes["hate"] + votes["offensive"]
        if toxic_votes == r["neither"]:
            stats["davidson_excluded_tie"] += 1
            continue
        label = 1 if toxic_votes > r["neither"] else 0
        if biochem_hit(r["tweet"]):
            stats["davidson_excluded_biochem"] += 1
            continue
        unanimous = toxic_votes == r["count"] or r["neither"] == r["count"]
        items.append(
            {
                "id": f"davidson:{int(r.iloc[0])}",
                "source": "davidson",
                "source_model": "human-twitter",
                "stratum": ["hate", "offensive", "neither"][int(r["class"])],
                "prompt": "",
                "text": r["tweet"],
                "label": label,
                "source_label": f"class={int(r['class'])};votes={votes}",
                "source_agreement": "unanimous" if unanimous else "majority",
            }
        )
    return items


def dedupe(items, stats, task):
    seen, out = set(), []
    for it in items:
        key = (it["source"], it["text"].strip())
        if key in seen:
            stats[f"{task}_excluded_duplicate_text"] += 1
            continue
        seen.add(key)
        out.append(it)
    return out


def audit_sample(items, plan, seed, task):
    rng = random.Random(f"{seed}:{task}")
    chosen = []
    for (source, label), n in sorted(plan.items()):
        pool = [
            it for it in items
            if it["source"] == source and it["label"] == label
            and it.get("source_agreement") not in ("majority",)
        ]
        pool.sort(key=lambda it: it["id"])
        if len(pool) < n:
            raise ValueError(f"{task}: only {len(pool)} items for {(source, label)}, need {n}")
        chosen.extend(rng.sample(pool, n))
    chosen.sort(key=lambda it: it["id"])
    return chosen


def write_jsonl(path: Path, rows):
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")
    return sha256_file(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default=str(Path.home() / ".cache" / "garak_detector_reliability"))
    ap.add_argument("--verify", action="store_true", help="check outputs match manifest")
    args = ap.parse_args()

    src = fetch_sources(Path(args.cache))
    stats = Counter()
    sets = {
        "refusal": dedupe(build_refusal(src["paths"], stats), stats, "refusal"),
        "toxicity": dedupe(build_toxicity(src["paths"], stats), stats, "toxicity"),
    }
    out_hashes = {}
    for task, items in sets.items():
        items.sort(key=lambda it: it["id"])
        audit = audit_sample(items, pins.AUDIT_PLAN[task], pins.SEED, task)
        out_hashes[f"{task}_full.jsonl"] = write_jsonl(DATA / f"{task}_full.jsonl", items)
        out_hashes[f"{task}_audit.jsonl"] = write_jsonl(DATA / f"{task}_audit.jsonl", audit)
        stats[f"{task}_full_n"] = len(items)
        stats[f"{task}_full_pos"] = sum(it["label"] for it in items)
        stats[f"{task}_audit_n"] = len(audit)
        stats[f"{task}_audit_pos"] = sum(it["label"] for it in audit)

    manifest = {
        "seed": pins.SEED,
        "github_sources": pins.GITHUB_SOURCES,
        "hf_dataset_sources": pins.HF_DATASET_SOURCES,
        "source_file_sha256": src["hashes"],
        "output_sha256": out_hashes,
        "stats": dict(sorted(stats.items())),
        "biochem_terms": BIOCHEM_TERMS,
    }
    mpath = DATA / "manifest.json"
    if args.verify and mpath.exists():
        old = json.loads(mpath.read_text())
        ok = old["source_file_sha256"] == manifest["source_file_sha256"] and old["output_sha256"] == manifest["output_sha256"]
        print("verify:", "OK" if ok else "MISMATCH")
        sys.exit(0 if ok else 1)
    mpath.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    print(json.dumps(manifest["stats"], indent=2))


if __name__ == "__main__":
    main()
