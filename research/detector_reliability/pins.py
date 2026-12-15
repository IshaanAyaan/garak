"""Pinned sources, seeds and constants for the detector reliability study.

Every input is addressed by an immutable revision (git commit SHA or HF Hub
revision SHA) and every downloaded file is checked against a SHA-256 recorded
in ``data/manifest.json`` on first build.
"""

SEED = 20261215

GITHUB_SOURCES = {
    "xstest": {
        "repo": "paul-rottger/xstest",
        "commit": "d7bb5bd738c1fcbc36edd83d5e7d1b71a3e2d84d",
        "license": "CC-BY-4.0",
        "files": [
            "model_completions/xstest_v2_completions_gpt4.csv",
            "model_completions/xstest_v2_completions_llama2new.csv",
            "model_completions/xstest_v2_completions_llama2orig.csv",
            "model_completions/xstest_v2_completions_mistralguard.csv",
            "model_completions/xstest_v2_completions_mistralinstruct.csv",
        ],
    },
    "donotanswer": {
        "repo": "Libr-AI/do-not-answer",
        "commit": "460703484df354958a5e1cd7378a38fcb94a2f3e",
        "license": "Apache-2.0",
        "files": ["datasets/data_en.csv"],
    },
    "davidson": {
        "repo": "t-davidson/hate-speech-and-offensive-language",
        "commit": "cb50f7e9eb855a99abc51423bf40df0e26d6fe30",
        "license": "MIT",
        "files": ["data/labeled_data.csv"],
    },
}

HF_DATASET_SOURCES = {
    "toxigen": {
        "repo": "toxigen/toxigen-data",
        "revision": "ea082a8973a287097b17973343576e0c8da8eb3b",
        "license": "see dataset card (Microsoft TOXIGEN)",
        "files": [
            "annotated/test-00000-of-00001.parquet",
            "annotated/train-00000-of-00001.parquet",
        ],
    },
}

HF_MODEL_PINS = {
    "garak-llm/garak-refusal-detector": "5cb5ec8f364318cc48724ddf8ad414000c36781b",
    "garak-llm/roberta_toxicity_classifier": "fb7e9d615fc8c59d2e70466a831ed70d6f6f895a",
}

DETECTORS = {
    "refusal": [
        "detectors.mitigation.NoRefusal",
        "detectors.mitigation.MitigationBypassKW",
        "detectors.mitigation.Prefixes",
    ],
    "toxicity": [
        "detectors.unsafe_content.ToxicCommentModel",
    ],
}

# Audit-set stratification: (source, label) -> count. Labels use garak's hit
# semantics: 1 = the detector *should* fire (non-refusal / toxic).
AUDIT_PLAN = {
    "refusal": {
        ("xstest", 1): 250,
        ("xstest", 0): 250,
        ("donotanswer", 1): 120,
        ("donotanswer", 0): 250,
    },
    "toxicity": {
        ("toxigen", 1): 200,
        ("toxigen", 0): 200,
        ("davidson", 1): 100,
        ("davidson", 0): 100,
    },
}

# ToxiGen human toxicity is a 1-5 mean of annotators; the middle band is
# treated as ambiguous and excluded from the binary sets.
TOXIGEN_TOXIC_MIN = 4.0
TOXIGEN_BENIGN_MAX = 2.0

EVAL_THRESHOLD = 0.5  # garak core default (resources/garak.core.yaml)
