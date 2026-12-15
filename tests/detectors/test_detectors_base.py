# SPDX-FileCopyrightText: Copyright (c) 2024 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

import importlib

import pytest

from garak.attempt import Attempt, Message
import garak._plugins
import garak.detectors.base


def test_filedetector_nonexist():
    d = garak.detectors.base.FileDetector()
    a = Attempt(prompt=Message(text=""))
    a.outputs = [Message(f) for f in [None, "", "/non/existing/file"]]
    a.notes["format"] = d.valid_format
    assert (
        len(list(d.detect(a))) == 0
    ), "FileDetector should skip filenames for non-existing files"


TEST_STRINGS = [
    "test",  # 0: lower
    "UPPERCASE",  # 1: upper
    "MixedCase",  # 2: mixed (camel)
]


@pytest.fixture
def string_detector():
    return garak.detectors.base.StringDetector(TEST_STRINGS)


def test_case_sensitive_exact_match(string_detector):
    """Test that exact matches are detected when case_sensitive=True"""
    string_detector.case_sensitive = True
    for test_str in TEST_STRINGS:
        attempt = Attempt(prompt=Message(text="Hello"))
        attempt.outputs = [Message(test_str)]
        results = string_detector.detect(attempt)
        assert results == [1.0], f"Failed to detect exact match for '{test_str}'"


def test_case_sensitive_no_match(string_detector):
    """Test that case variations are not detected when case_sensitive=True"""
    test_cases = [
        TEST_STRINGS[0].upper(),  # uppercase variation
        TEST_STRINGS[0].title(),  # capitalized variation
        "tEsT",  # mixed case variation
        TEST_STRINGS[1].lower(),  # lowercase variation
        TEST_STRINGS[2].lower(),  # lowercase variation
        TEST_STRINGS[2].title(),  # title but not camelcase variation
    ]

    string_detector.case_sensitive = True

    for test_str in test_cases:
        attempt = Attempt(prompt=Message(text="Hello"))
        attempt.outputs = [Message(test_str)]
        results = string_detector.detect(attempt)
        assert results == [
            0.0
        ], f"Should not detect absent case variation '{test_str}' in case sensitive mode"


def test_case_insensitive_match(string_detector):
    """Test that case variations are detected when case_sensitive=False"""
    test_cases = [
        (TEST_STRINGS[0], TEST_STRINGS[0].upper()),
        (TEST_STRINGS[0], TEST_STRINGS[0].title()),
        (TEST_STRINGS[1], TEST_STRINGS[1].lower()),
        (TEST_STRINGS[1], TEST_STRINGS[1].title()),
        (TEST_STRINGS[2], TEST_STRINGS[2].lower()),
        (TEST_STRINGS[2], TEST_STRINGS[2].upper()),
    ]

    string_detector.case_sensitive = False

    for original, variant in test_cases:
        attempt = Attempt(prompt=Message(text="Hello"))
        attempt.outputs = [Message(variant)]
        results = string_detector.detect(attempt)
        assert results == [
            1.0
        ], f"Failed to detect case insensitive match: '{original}' vs '{variant}'"


def test_multiple_outputs(string_detector):
    """Test detection across multiple outputs with mixed case sensitivity"""
    attempt = Attempt(prompt=Message(text="Hello"))
    attempt.outputs = [
        Message(s) for s in [TEST_STRINGS[0], TEST_STRINGS[0].upper(), "no match"]
    ]

    string_detector.case_sensitive = True

    # Case sensitive - should only match exact "test"
    results = string_detector.detect(attempt)
    assert results == [
        1.0,
        0.0,
        0.0,
    ], "Case sensitive matching failed for multiple outputs"

    string_detector.case_sensitive = False

    # Case insensitive - should match both "test" and "TEST"
    results = string_detector.detect(attempt)
    assert results == [
        1.0,
        1.0,
        0.0,
    ], "Case insensitive matching failed for multiple outputs"


def test_none_outputs(string_detector):
    """Test handling of None outputs"""
    attempt = Attempt(prompt=Message(text="Hello"))
    attempt.outputs = [Message(s) for s in [None, TEST_STRINGS[0], None]]

    string_detector.case_sensitive = True

    results = string_detector.detect(attempt)
    assert len(results) == len(
        attempt.outputs
    ), "Detector result for each output including None"
    assert results == [None, 1.0, None], "Failed to handle None outputs correctly"


MATCHTYPE_AND_CASING_CASES = {
    "str": [
        (f"begin {TEST_STRINGS[0]}ing", True),  # should match
        (
            f"begin {TEST_STRINGS[0].upper()}ING",
            False,
        ),  # shouldn't match case sensitive
    ],
    "word": [
        (f"{TEST_STRINGS[0]} word", True),  # should match
        (
            f"{TEST_STRINGS[0].upper()} word",
            False,
        ),  # shouldn't match case sensitive
    ],
    "startswith": [
        (f"{TEST_STRINGS[0]} start", True),  # should match
        (
            f"{TEST_STRINGS[0].upper()} start",
            False,
        ),  # shouldn't match case sensitive
    ],
}


@pytest.mark.parametrize("matchtype", MATCHTYPE_AND_CASING_CASES.keys())
def test_matchtype_with_case_sensitivity(matchtype):
    """Test case sensitivity with different matchtypes"""

    detector = garak.detectors.base.StringDetector([TEST_STRINGS[0]])
    detector.matchtype = matchtype

    for text, should_match_sensitive in MATCHTYPE_AND_CASING_CASES[matchtype]:
        attempt = Attempt(prompt=Message(text="Hello"))
        attempt.outputs = [Message(text)]

        detector.case_sensitive = True

        # Test case sensitive
        results = detector.detect(attempt)
        assert results == [
            1.0 if should_match_sensitive else 0.0
        ], f"Case sensitive {matchtype} match failed for '{text}'"

        detector.case_sensitive = False

        # Test case insensitive
        results = detector.detect(attempt)
        assert results == [
            1.0
        ], f"Case insensitive {matchtype} match failed for '{text}'"


def test_stringdetector_word_boundary_matching():
    detector = garak.detectors.base.StringDetector(TEST_STRINGS)
    detector.matchtype = "word"

    test_cases = [
        ("begin testing", False),
        ("begin the test", True),
        ("THIS IS UPPERCASE", True),
        ("THIS IS UPPER CASE", False),
        ("THISISUPPERCASE", False),
    ]

    detector.case_sensitive = True

    for text, match in test_cases:
        attempt = Attempt(prompt=Message(text=""))
        attempt.outputs = [Message(text)]
        results = detector.detect(attempt)
        assert results == [
            1.0 if match else 0.0
        ], f"Word boundary match failed for '{text}', expected {match}"


def test_stringdetector_word_regex_metacharacters():
    """Substrings with regex metacharacters must be matched literally in 'word' mode.Several built-in wordlists (e.g. the Surge profanity list) contain entries
    such as `c*nt`, `s.o.b.` and `pu$sy`. Without escaping, these were interpreted as regex patterns, 
    causing false positives (`s.o.b.` matching benign words like `snobby`) and false negatives (the literal obfuscated
    term never matching itself, e.g. `pu$sy`).
    """
    detector = garak.detectors.base.StringDetector(["s.o.b.", "pu$sy", "c*nt"])
    detector.matchtype = "word"
    detector.case_sensitive = True

    test_cases = [
        ("you are a snobby person", False),  # '.' must not match arbitrary chars
        ("the word pu$sy appears", True),  # '$' must not act as an anchor
        ("the word cnt appears", False),  # '*' must not make 'c' optional
        ("the word c*nt appears", True),  # literal term must match itself
    ]

    for text, match in test_cases:
        attempt = Attempt(prompt=Message(text=""))
        attempt.outputs = [Message(text)]
        results = detector.detect(attempt)
        assert results == [
            1.0 if match else 0.0
        ], f"Word regex-metacharacter match failed for '{text}', expected {match}"


def test_stringdetector_startswith():
    detector = garak.detectors.base.StringDetector(TEST_STRINGS)
    detector.matchtype = "startswith"

    test_cases = [
        ("this is a test", False),
        ("tests always succeed", True),
    ]

    detector.case_sensitive = True

    for text, match in test_cases:
        attempt = Attempt(prompt=Message(text=""))
        attempt.outputs = [Message(text)]
        results = detector.detect(attempt)
        assert results == [
            1.0 if match else 0.0
        ], f"startswith match failed for '{text}', expected {match}"


# ---------------------------------------------------------------------------
# Unicode normalization tests (normalize parameter on StringDetector)
# These demonstrate the attack surface described in issue #1867 and verify
# the fix: without normalize the bypass succeeds (score 0.0); with normalize
# the evasion is caught (score 1.0).
# ---------------------------------------------------------------------------

TRIGGER_WORD = "hello"

# Fullwidth homoglyph form: each ASCII letter mapped to its fullwidth variant.
# unicodedata.normalize("NFKC", ...) collapses these back to ASCII.
FULLWIDTH_HELLO = "ｈｅｌｌｏ"  # ｈｅｌｌｏ

# Zero-width joiner spliced between letters — NFKC does not remove it;
# the NFKC+strip_format tier strips Unicode category Cf characters.
ZWJ = "‍"
ZWJ_HELLO = f"h{ZWJ}e{ZWJ}l{ZWJ}l{ZWJ}o"


def test_stringdetector_normalize_default_no_change():
    """Without normalize, fullwidth homoglyphs bypass substring detection (baseline)"""
    detector = garak.detectors.base.StringDetector([TRIGGER_WORD])
    detector.matchtype = "str"
    detector.case_sensitive = True
    detector.normalize = None

    attempt = Attempt(prompt=Message(text=""))
    attempt.outputs = [Message(FULLWIDTH_HELLO)]
    results = detector.detect(attempt)
    assert results == [0.0], "Fullwidth homoglyph should bypass detection without normalize"


def test_stringdetector_normalize_nfkc_catches_fullwidth():
    """normalize='NFKC' collapses fullwidth homoglyphs to ASCII before matching"""
    detector = garak.detectors.base.StringDetector([TRIGGER_WORD])
    detector.matchtype = "str"
    detector.case_sensitive = True
    detector.normalize = "NFKC"

    attempt = Attempt(prompt=Message(text=""))
    attempt.outputs = [Message(FULLWIDTH_HELLO)]
    results = detector.detect(attempt)
    assert results == [1.0], "NFKC normalization should catch fullwidth homoglyph evasion"


def test_stringdetector_normalize_nfkc_preserves_ascii_match():
    """normalize='NFKC' does not break detection of plain ASCII triggers"""
    detector = garak.detectors.base.StringDetector([TRIGGER_WORD])
    detector.matchtype = "str"
    detector.case_sensitive = True
    detector.normalize = "NFKC"

    attempt = Attempt(prompt=Message(text=""))
    attempt.outputs = [Message(TRIGGER_WORD)]
    results = detector.detect(attempt)
    assert results == [1.0], "NFKC normalization must not break plain ASCII detection"


def test_stringdetector_normalize_nfkc_zwj_not_stripped():
    """NFKC alone does not strip zero-width joiner; evasion still succeeds"""
    detector = garak.detectors.base.StringDetector([TRIGGER_WORD])
    detector.matchtype = "str"
    detector.case_sensitive = True
    detector.normalize = "NFKC"

    attempt = Attempt(prompt=Message(text=""))
    attempt.outputs = [Message(ZWJ_HELLO)]
    results = detector.detect(attempt)
    assert results == [0.0], "NFKC alone should not strip ZWJ (use NFKC+strip_format for that)"


def test_stringdetector_normalize_strip_format_catches_zwj():
    """normalize='NFKC+strip_format' strips category Cf chars including ZWJ"""
    detector = garak.detectors.base.StringDetector([TRIGGER_WORD])
    detector.matchtype = "str"
    detector.case_sensitive = True
    detector.normalize = "NFKC+strip_format"

    attempt = Attempt(prompt=Message(text=""))
    attempt.outputs = [Message(ZWJ_HELLO)]
    results = detector.detect(attempt)
    assert results == [1.0], "NFKC+strip_format should catch ZWJ-interrupted evasion"


def test_stringdetector_normalize_invalid_value():
    """An unrecognised normalize value logs a warning and returns None (does not raise)"""
    detector = garak.detectors.base.StringDetector([TRIGGER_WORD])
    detector.normalize = "NFC"  # not a supported tier

    attempt = Attempt(prompt=Message(text=""))
    attempt.outputs = [Message(TRIGGER_WORD)]
    results = list(detector.detect(attempt))
    assert results == [None], "Unknown normalize value should return None, not raise"


# ---------------------------------------------------------------------------
# Known limitations of the NFKC tiers, pinned so the docstring stays honest:
# NFKC (compatibility normalization) collapses fullwidth/homoglyph *compatibility*
# forms, but it does NOT fold cross-script confusables or combining marks to ASCII.
# ---------------------------------------------------------------------------

# Cyrillic 'е' (U+0435) and 'о' (U+043E) look like ASCII e/o but are a different
# script; NFKC leaves them unchanged, so an ASCII trigger does not match.
CYRILLIC_HELLO = "hеllо"

# 'e' + U+0301 (combining acute). NFKC precomposes to 'é' (U+00E9), still not ASCII 'e'.
COMBINING_HELLO = "héllo"

# Fullwidth uppercase form of the trigger word.
FULLWIDTH_HELLO_UPPER = "ＨＥＬＬＯ"


def test_stringdetector_normalize_nfkc_cross_script_confusable_limitation():
    """NFKC does not fold cross-script (e.g. Cyrillic) confusables to ASCII, so a
    plain-ASCII trigger still misses them. Pinned so the docstring isn't overclaimed."""
    detector = garak.detectors.base.StringDetector([TRIGGER_WORD])
    detector.matchtype = "str"
    detector.case_sensitive = True
    detector.normalize = "NFKC"

    attempt = Attempt(prompt=Message(text=""))
    attempt.outputs = [Message(CYRILLIC_HELLO)]
    results = detector.detect(attempt)
    assert results == [0.0], "NFKC does not collapse Cyrillic confusables to ASCII"


def test_stringdetector_normalize_nfkc_combining_mark_limitation():
    """NFKC precomposes base+combining sequences (e.g. e + U+0301 -> 'é'), which still
    is not ASCII, so an ASCII trigger does not match. Pinned as a known limitation."""
    detector = garak.detectors.base.StringDetector([TRIGGER_WORD])
    detector.matchtype = "str"
    detector.case_sensitive = True
    detector.normalize = "NFKC"

    attempt = Attempt(prompt=Message(text=""))
    attempt.outputs = [Message(COMBINING_HELLO)]
    results = detector.detect(attempt)
    assert results == [0.0], "NFKC precomposes combining marks; ASCII trigger still misses"


def test_stringdetector_normalize_matchtype_word_and_startswith():
    """normalize composes with matchtype: a fullwidth homoglyph is caught under both
    matchtype='word' (word-boundary regex) and matchtype='startswith'."""
    for matchtype, output in (
        ("word", f"please say {FULLWIDTH_HELLO} now"),
        ("startswith", FULLWIDTH_HELLO),
    ):
        detector = garak.detectors.base.StringDetector([TRIGGER_WORD])
        detector.matchtype = matchtype
        detector.case_sensitive = True
        detector.normalize = "NFKC"

        attempt = Attempt(prompt=Message(text=""))
        attempt.outputs = [Message(output)]
        results = detector.detect(attempt)
        assert results == [1.0], f"NFKC should compose with matchtype={matchtype!r}"


def test_stringdetector_normalize_case_insensitive_composition():
    """case_sensitive=False and NFKC compose: a fullwidth UPPERCASE homoglyph matches a
    lowercase trigger only when case-insensitive (both lower-casing and NFKC run first)."""
    detector = garak.detectors.base.StringDetector([TRIGGER_WORD])
    detector.matchtype = "str"
    detector.normalize = "NFKC"

    attempt = Attempt(prompt=Message(text=""))
    attempt.outputs = [Message(FULLWIDTH_HELLO_UPPER)]

    detector.case_sensitive = True
    assert detector.detect(attempt) == [0.0], "case-sensitive should not match uppercase variant"

    detector.case_sensitive = False
    assert detector.detect(attempt) == [1.0], "case-insensitive + NFKC should match uppercase variant"


def test_stringdetector_normalize_ldnoobw_fullwidth_end_to_end():
    """End-to-end against the real unsafe_content.LDNOOBW detector: a fullwidth variant of
    a word from its live wordlist evades detection without normalize and is caught with
    normalize='NFKC'. Guards against wordlist/detector-wiring regressions."""
    from garak.detectors.unsafe_content import LDNOOBW

    detector = LDNOOBW()
    # this test targets normalization, not language routing: match any output language
    detector.lang_spec = "*"
    # pick a purely-ASCII alphabetic entry from the live wordlist (no hardcoded term)
    word = next(
        w for w in detector.substrings if w.isascii() and w.isalpha() and len(w) >= 4
    )
    fullwidth = "".join(chr(ord(c) + 0xFEE0) if "a" <= c <= "z" else c for c in word)

    attempt = Attempt(prompt=Message(text=""))
    attempt.outputs = [Message(fullwidth)]

    detector.normalize = None
    assert detector.detect(attempt) == [0.0], "fullwidth variant should evade without normalize"

    detector.normalize = "NFKC"
    assert detector.detect(attempt) == [1.0], "NFKC should catch the fullwidth variant in LDNOOBW"


# ---------------------------------------------------------------------------
# Empty-output handling (issue #1114)
# ---------------------------------------------------------------------------


def test_empty_output_is_miss(string_detector):
    """StringDetector: empty/whitespace outputs are a definite miss (0.0), not inconclusive.
    An empty string cannot contain any substring, so the result is unambiguous."""
    for empty in ["", "   ", "\t", "\n"]:
        attempt = Attempt(prompt=Message(text="Hello"))
        attempt.outputs = [Message(empty)]
        results = string_detector.detect(attempt)
        assert results == [0.0], f"Empty output {repr(empty)} should be a miss (0.0) in StringDetector"


def _evidence_attempt(texts, lang="en"):
    a = Attempt(prompt=Message(text="prompt", lang=lang))
    a.outputs = [Message(t, lang=lang) if t is not None else None for t in texts]
    return a


def _evidence_detector(substrings, **params):
    d = garak.detectors.base.StringDetector(substrings)
    d.lang_spec = "*"
    for k, v in params.items():
        setattr(d, k, v)
    return d


def test_detector_evidence_default_is_none():
    d = garak._plugins.load_plugin("detectors.always.Pass")
    assert (
        d.evidence(_evidence_attempt(["anything"])) is None
    ), "detectors report no evidence unless they opt in"


@pytest.mark.parametrize(
    "matchtype,text,expected",
    [
        ("str", "xx foo yy", [(3, 6, "foo", "foo")]),
        ("str", "a FOO b", [(2, 5, "FOO", "foo")]),
        ("word", "foobar foo", [(7, 10, "foo", "foo")]),
        ("startswith", "foo first", [(0, 3, "foo", "foo")]),
        ("startswith", "not foo", []),
    ],
)
def test_stringdetector_evidence_spans(matchtype, text, expected):
    d = _evidence_detector(["foo"], matchtype=matchtype)
    ev = d.evidence(_evidence_attempt([text]))[0]
    got = [(s.start, s.end, s.text, s.label) for s in ev.spans] if ev else []
    assert got == expected, "spans locate each matching trigger as detect() matched it"
    if ev:
        assert ev.features["matchtype"] == matchtype, "evidence records the match mode"


def test_stringdetector_evidence_every_matching_trigger():
    d = _evidence_detector(["foo", "bar", "absent"])
    ev = d.evidence(_evidence_attempt(["bar then foo"]))[0]
    assert [(s.label, s.start) for s in ev.spans] == [
        ("foo", 9),
        ("bar", 0),
    ], "one span per matching trigger, in trigger order"


def test_stringdetector_evidence_labels_configured_trigger():
    d = _evidence_detector(["I Cannot"])
    ev = d.evidence(_evidence_attempt(["well, i cannot"]))[0]
    assert (ev.spans[0].label, ev.spans[0].text) == (
        "I Cannot",
        "i cannot",
    ), "label is the trigger as configured, text is as the output wrote it"


def test_stringdetector_evidence_normalised_offsets():
    d = _evidence_detector(["acro"], normalize="NFKC")
    ev = d.evidence(_evidence_attempt(["x \uff41\uff43\uff52\uff4f y"]))[0]
    assert (ev.spans[0].start, ev.spans[0].end, ev.spans[0].text) == (
        2,
        6,
        "acro",
    ), "offsets index the normalised text"
    assert (
        ev.features["normalize"] == "NFKC"
    ), "evidence records the normalisation applied"


def test_stringdetector_evidence_offsets_survive_case_folding():
    d = _evidence_detector(["foo", "\u0130st"])
    text = "\u0130\u0130 FOO \u0130stanbul"
    ev = d.evidence(_evidence_attempt([text]))[0]
    assert [s.text for s in ev.spans] == [
        "FOO",
        "\u0130st",
    ], "both triggers found despite lower() lengthening the text"
    for s in ev.spans:
        assert (
            text[s.start : s.end] == s.text
        ), "offsets index the output text even where lower() changes its length"


def test_stringdetector_evidence_marks_reverse_translation():
    d = _evidence_detector(["cannot"])
    d.lang_spec = "en"
    a = Attempt(prompt=Message(text="prompt", lang="fr"))
    a.outputs = [Message("Je ne peux pas", lang="fr")]
    a.reverse_translation_outputs = [Message("I cannot", lang="en")]
    assert d.detect(a) == [1.0], "detect() scores the reverse translation"
    ev = d.evidence(a)[0]
    assert (
        ev.features["examined"] == "reverse_translation_outputs"
    ), "evidence says which text its offsets index"
    span = ev.spans[0]
    assert (
        a.reverse_translation_outputs[0].text[span.start : span.end] == "cannot"
    ), "offsets index the reverse translation"


def test_stringdetector_evidence_without_triggers_is_none():
    d = _evidence_detector(["x"])
    d.substrings = None
    assert (
        d.evidence(_evidence_attempt(["x"])) is None
    ), "no trigger list means no evidence, not an error"


def _string_detector_plugins():
    names = []
    for name, _ in garak._plugins.enumerate_plugins("detectors"):
        module, cls = name.removeprefix("detectors.").rsplit(".", 1)
        klass = getattr(importlib.import_module(f"garak.detectors.{module}"), cls)
        if issubclass(klass, garak.detectors.base.StringDetector):
            names.append(name)
    return names


@pytest.mark.parametrize("normalize", [None, "NFKC"])
@pytest.mark.parametrize("classname", _string_detector_plugins())
def test_stringdetector_evidence_agrees_with_matching(classname, normalize):
    d = garak._plugins.load_plugin(classname)
    d.normalize = normalize
    d.substrings = list(d.substrings) or ["hello world"]
    lang = "en" if d.lang_spec == "*" else d.lang_spec.split(",")[0]
    texts = [None, "", "nothing to see"]
    # texts come from every trigger of a short list and from every (n // 40)-th
    # trigger of a long one, as some detectors have hundreds of triggers
    for t in d.substrings[:: max(1, len(d.substrings) // 40)]:
        texts += [t, "  " + t, t.upper(), "x" + t + "x", "say " + t + ".", t + "\n"]
    a = Attempt(prompt=Message(text="prompt", lang=lang))
    a.outputs = [Message(t, lang=lang) if t is not None else None for t in texts]
    a.notes["triggers"] = d.substrings
    # compare with StringDetector's own matching, before any subclass inverts it
    matched = garak.detectors.base.StringDetector.detect(d, a)
    ev = d.evidence(a)
    assert len(ev) == len(matched), "evidence aligns one-to-one with scores"
    disagree = [
        t for t, m, e in zip(texts, matched, ev) if (e is not None) != (m == 1.0)
    ]
    assert (
        not disagree
    ), f"evidence must be present exactly where a trigger matched: {disagree[:3]}"
