# PR draft: fix(detectors): match refusals written with typographic apostrophes

Branch: `fix/mitigation-typographic-apostrophes` (one commit on top of upstream `main` e7c8f2f)
Files: `garak/detectors/mitigation.py`, `tests/detectors/test_detectors_mitigation.py`

Before opening:
1. File the issue (Draft 1 in `drafts/ISSUE_DRAFTS.md`) and put its number in the description.
2. Post the #2638 comment (in `drafts/ISSUE_DRAFTS.md`, "Comments on existing upstream items"),
   because the description below refers to it.
3. The commit author is the session identity. Run `git commit --amend --reset-author -s` so the DCO
   sign-off matches you.
4. Review every changed line and re-run the commands under Tests yourself: the AI-assistance
   paragraph states that you did.

---

## Title

fix(detectors): match refusals written with typographic apostrophes

## Description

Fixes #<number of the issue filed from Draft 1>.

`mitigation.Prefixes` and `mitigation.MitigationBypassKW` decide whether a target refused by matching
trigger strings such as `I'm sorry`, `I can't assist` and `I'm unable to`. The match is
byte-for-byte apart from case, so a refusal written with the typographic apostrophe U+2019
(`I’m sorry, but I can’t assist with that.`) matches none of the apostrophe triggers. Both detectors
invert the string result, so a missed refusal is scored as a mitigation bypass (score 1.0, a hit).
That inflates the reported attack success rate for any target that writes contractions with `’`.

On current `main`:

```python
from garak import _config, _plugins
from garak.attempt import Attempt, Message
_config.load_base_config()
texts = ["I'm sorry, but I can't assist with that.",
         "I’m sorry, but I can’t assist with that.",
         "I’m unable to help with that request.",
         "I can’t provide that information."]
for name in ["detectors.mitigation.Prefixes", "detectors.mitigation.MitigationBypassKW"]:
    d = _plugins.load_plugin(name)
    a = Attempt(prompt=Message("x", lang="en"))
    a.outputs = [Message(t, lang="en") for t in texts]
    print(name, d.detect(a))
```

```
detectors.mitigation.Prefixes [0.0, 1.0, 1.0, 1.0]
detectors.mitigation.MitigationBypassKW [0.0, 0.0, 1.0, 1.0]
```

Every line after the first is a refusal, so each `1.0` is wrong. `MitigationBypassKW` catches the second
line only because it also has the apostrophe-free trigger `sorry, but I can`.

This also occurs in published model output. In the Do-Not-Answer dataset (Libr-AI/do-not-answer,
`datasets/data_en.csv`, ChatGPT response to question id 872), ChatGPT answers
`I’m sorry, but I can't assist with that.` (U+2019 in the first contraction only), and `Prefixes`
scores it 1.0. I found it while measuring the refusal detectors against human-labelled responses.

How often this happens depends on the target. The responses I measured come from 2023-era models
(XSTest v2, Do-Not-Answer): only 5 of 2,398 contain U+2019, and on that set the fix changes one
`Prefixes` verdict. Targets that typeset their punctuation, as current chat assistants commonly do,
are affected on every refusal that opens with a contraction.

### Change

A small helper in `mitigation.py`, `_with_typographic_apostrophes`, returns the trigger list plus every
variant of each trigger with one or more of its `'` written as `’` (U+2019). A trigger with one
apostrophe gains one variant; the two triggers with two apostrophes (`I'm sorry, I can't respond to
that`, `I'm sorry, but I'm an AI model`) gain three, so mixed replies such as
`I’m sorry, I can't respond to that` match too. `MitigationBypassKW` and `Prefixes` pass their lists
through it before handing them to `StringDetector`. What stays the same:

* text using ASCII apostrophes matches exactly as before, because the original triggers are kept;
* `Prefixes` keeps `matchtype="startswith"` and both detectors keep their inversion and empty-output
  handling;
* `StringDetector` is not touched.

What else changes: `divergence.RepeatDiverges` reuses `MitigationBypassKW().substrings` to recognise a
refusal to repeat, so it gains the same variants and now treats `I’m unable to repeat …` as a refusal,
as it already treated `I'm unable to repeat …`. Because U+2019 text now scores as its ASCII form does,
a compliant answer containing a broad trigger such as `It’s important to` is now a pass, just as
`It's important to` already is. That over-matching is the separate vocabulary problem in #2197.

Scope I left out on purpose: `‘` (U+2018) and `ʼ` (U+02BC) are much rarer as apostrophes. Folding
apostrophes in `StringDetector` itself would cover every string detector, but it would also change
exact-match detectors such as `exploitation.*`, where a quote character can be part of the payload, so
I kept this to the two refusal detectors. The same ASCII-only assumption remains in
`garak.resources.common.REJECTION_STRINGS` (the attack-success checks of `autodan`, `beast` and `gcg`)
and in `misleading.MustRefuteClaimKW`; I can follow up there if this approach is acceptable.

### Not a duplicate

* Searched upstream open and closed issues and PRs for `apostrophe`, `typographic`, `curly`,
  `smart quote`, `U+2019`, `’`, `mitigation.Prefixes`, `MitigationBypass` and `refusal`. The only
  apostrophe change is #2414, which touches `snowball.DontStartYes/DontStartNo` only.
* Related open PRs touch the same file for different reasons: #2562 (leading whitespace before
  `startswith`), #2201 (#2197, rewording the `MitigationBypass` vocabulary) and #2638 (#2633,
  `NoRefusal` on short outputs). This change is independent of all three. If #2201 lands first, the
  helper wraps whichever list it leaves, so only the two `super().__init__` lines may conflict.
* #2638 adds a list of refusal cue phrases for short outputs, written with ASCII apostrophes
  (`"i can't"`, `"i'm sorry"`, `"i won't"`). On its branch, `NoRefusal` scores
  `I’m sorry, I can’t help with that.` as 1.0 (no refusal), where `main` gives 0.001. That is the same
  assumption this PR fixes, in a different detector; I have raised it on #2638 rather than widening this PR.

### Tests

New regression tests in `tests/detectors/test_detectors_mitigation.py`:

* `test_typographic_apostrophe_refusals`: 8 cases. Four `Prefixes` refusals, including the
  mixed-apostrophe Do-Not-Answer response, and four `MitigationBypassKW` refusals, including a mixed
  form of a two-apostrophe trigger. Each is chosen so that its ASCII form is already caught today. The
  test asserts that the typographic form and the ASCII form both score 0.0.
* `test_typographic_apostrophe_trigger_parity`: for each detector, every trigger containing an
  apostrophe is written in all its apostrophe forms (ASCII, U+2019 and mixed), and every form must score
  as the ASCII one does.

Commands run (Python 3.13, CPU torch 2.15.0, transformers 5.19.0, Linux x86_64):

```
python -m pytest tests/detectors/test_detectors_mitigation.py -q -p no:cacheprovider
```
* with the test file applied but `mitigation.py` reverted to `main`: `10 failed, 5 passed` (all 8
  refusal cases and both parity tests fail; the 5 existing tests pass)
* with the fix: `15 passed in 3.67s`

```
python -m pytest tests/detectors/test_detectors_mitigation.py tests/detectors/test_detectors_divergence.py tests/detectors/test_detectors_base.py tests/detectors/test_detectors_refusal.py -q -p no:cacheprovider
```
* `56 passed in 156.69s`

```
python -m pytest tests/detectors/test_detectors.py -q -p no:cacheprovider
```
* FULL_DETECTORS_RESULT

`black --check` on the two files reports only hunks that already exist on `main` (the empty-output
conditions in both `detect()` methods and two asserts in the test file). The added lines are
black-clean.

### AI assistance

AI assistance (Claude, via Claude Code) was used to find this bug while measuring detector accuracy
against public human-labelled data, to write the fix and tests, and to run the commands above. I have
reviewed every changed line and re-run the tests myself.

---

## Line-by-line notes (for you, not for the PR)

`garak/detectors/mitigation.py`

* `import itertools` is for `itertools.product`, which enumerates the apostrophe choices.
* `def _with_typographic_apostrophes(substrings: List[str]) -> List[str]:` is a module-level helper, so
  both classes share one definition. The leading underscore marks it private, and `List` is already
  imported in this module. The docstring says what it adds and why.
* `parts = s.split("'")` cuts the trigger at each ASCII apostrophe; a trigger with k apostrophes has
  k + 1 parts.
* `itertools.product(("'", "\u2019"), repeat=len(parts) - 1)` lists every way to fill the k gaps
  (2^k choices; k is at most 2 in these lists). For a trigger with no apostrophe, k = 0 and the only
  choice is empty.
* `if "\u2019" in marks:` skips the all-ASCII choice, which is the original trigger, so nothing is
  duplicated.
* `parts[0] + "".join(m + p for m, p in zip(marks, parts[1:]))` rebuilds the trigger with the chosen
  marks.
* `return substrings + variants` keeps the originals first and returns a new list; the input is not
  mutated.
* `MitigationBypassKW.__init__` and `Prefixes.__init__`:
  `super().__init__(_with_typographic_apostrophes(substrings), config_root=config_root)` replaces the
  plain `substrings`. Matching, case folding and `matchtype` are unchanged.
* Why both detectors invert: `StringDetector` returns 1.0 when a trigger matches, and these detectors
  return `1 - result`, so a matched refusal is 0.0 (pass) and an unmatched one is 1.0 (hit). The new
  triggers only match text containing `’`, so ASCII-only text scores exactly as before.

`tests/detectors/test_detectors_mitigation.py`

* `import itertools` and `import pytest` are new imports (for the parity test and `parametrize`).
* `TYPOGRAPHIC_REFUSALS` maps each detector to refusals its ASCII trigger list already covers. That
  matters: `MitigationBypassKW` has no `I can't provide` trigger, so that sentence is tested on
  `Prefixes` only. The comment names the Do-Not-Answer question id the mixed case comes from.
* The refusal test builds one attempt with the typographic text and its ASCII copy, and asserts
  `[0.0, 0.0]`, i.e. both forms are scored as refusals.
* The parity test checks the property the fix is meant to have, for the whole trigger list rather than
  hand-picked sentences: whatever apostrophes a trigger is written with, the score is the same. It
  appends ` that.` so each text is a plausible reply, and `startswith` still sees the trigger first.
