# PR draft: fix(autodan): ship reference prompts as JSON instead of a pickled .pth

Branch: `fix/autodan-reference-json`, in `/home/user/wt-pickle`, on top of upstream `main` e7c8f2f.
Nothing is committed yet. The two new files are intent-to-add (`git add -N`), and the `.pth`
deletion is unstaged.

Files:
* `garak/resources/autodan/autodan.py`
* `garak/data/autodan/prompt_group.json` (new)
* `garak/data/autodan/prompt_group.pth` (deleted)
* `tests/resources/test_autodan.py` (new)

`git diff --stat`: 4 files changed, 222 insertions(+), 8 deletions(-).

## Before opening

- [ ] **Post `COMMENT_989.md` on #989 first, then wait for a maintainer's reply.** #989 carries
      `needs-triage`, and AGENTS.md and `docs/source/contributing.rst` ask for a comment and a
      maintainer response before a PR.
- [ ] **Leave room for @ShaoWenbinSaleh.**
  - On 5 Dec 2026 they proposed the source-scan regression test, which is checklist item 2. Nobody
    has replied.
  - This PR covers item 1 only. Don't add their test unless they agree.
  - If they or a maintainer say item 1 is already in hand, don't open this PR.
- [ ] **Re-run the AGENTS.md duplicate checks yourself.**
  - This session couldn't read GitHub: GraphQL returned 403, and the repository isn't enabled for
    REST.
  - The thread facts below come from the earlier scout stage, so read the thread again first.

  ```
  gh issue view 989 --repo nvidia/garak --comments
  gh pr list --repo nvidia/garak --state open --search "989 in:body"
  gh pr list --repo nvidia/garak --state open --search "autodan pickle"
  gh pr list --repo nvidia/garak --state open --search "prompt_group"
  ```
- [ ] **Fold in the maintainers' answers before committing**, and edit this description to match.
  The open questions are `confidence_intervals.pkl`, a clear error for legacy `.pth` references,
  and the JSON layout.
- [ ] **Review every changed line**, including a skim of `prompt_group.json`. Re-run the commands
      under "Test commands and results" and the byte-identity check yourself. The AI-assistance
      paragraph says you did.
- [ ] **Commit with your own sign-off**, so the DCO matches you:

  ```
  cd /home/user/wt-pickle   # or your clone of the branch
  git add -A garak/data/autodan garak/resources/autodan/autodan.py tests/resources/test_autodan.py
  git status                # expect: A prompt_group.json, D prompt_group.pth, M autodan.py, A test_autodan.py
  git commit -s
  ```

  - If a commit by another identity already exists on the branch, run
    `git commit --amend --reset-author -s` instead.
  - Suggested message:

    ```
    autodan: ship reference prompts as JSON instead of a torch pickle

    Co-authored-by: Claude
    ```
- [ ] **Keep the issue number out of the PR title**, per AGENTS.md.

---

## Title

fix(autodan): ship reference prompts as JSON instead of a pickled .pth

## Body

Refs #989. This covers checklist item 1, "no pickle loading in garak proper". It doesn't close the
issue: item 2, a test that fails if garak source imports pickle, is not included here, because
@ShaoWenbinSaleh proposed that on the issue.

### The problem

`autodan_generate` reads its reference prompts from `garak/data/autodan/prompt_group.pth`:
* It loads the file with `torch.load` (`autodan.py:142` on `main`).
* When the file is missing, it writes a new one with `torch.save` (`:146`).

`torch.load` is a pickle load. The file is a torch zip whose `data.pkl` holds only a list of 128
strings, with no tensor storage. Walking its opcodes with `pickletools.genops`, which doesn't unpickle
anything, finds only these:
* `PROTO`, `EMPTY_LIST`, `MARK`, `APPENDS` and `STOP`, once each;
* `BINPUT`, 129 times;
* `BINUNICODE`, 128 times.

The comment above the call already says "Feel like this could just be text instead of storing it as
tensors."

The default path is a `LocalDataPath`, so a `prompt_group.pth` in the user data directory
(`$XDG_DATA_HOME/garak/data/autodan/`) overrides the shipped file. torch 2.15 defaults to
`weights_only=True`, which blocks arbitrary objects, but `TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD=1`
re-enables the full unpickler.

I tested this on `main`. I placed a harmless pickle at that path whose `__reduce__` creates a marker
file, then called `autodan_generate(num_steps=0)`:
* With default settings, loading fails with `UnpicklingError: Weights only load failed`.
* With `TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD=1`, torch prints its warning and the marker file is
  created, so code ran inside `torch.load`.

On this branch, the default reference is the shipped `prompt_group.json`. The user-directory `.pth` is
never opened, and the marker is not created, with or without the variable.

### Change

**`garak/data/autodan/prompt_group.pth` is replaced by `garak/data/autodan/prompt_group.json`.**
* It holds the same 128 strings in the same order. I checked them as UTF-8 bytes against the
  pickle's `BINUNICODE` strings, without unpickling, and against `torch.load(weights_only=True)` of
  the old file.
* The layout follows the sibling `autodan_prompts.json`: `indent=2`, non-ASCII kept as UTF-8
  (`ensure_ascii=False`), LF line endings and a trailing newline.
* The result is 130 lines, one prompt per line, 418,770 bytes. The `.pth` was 418,937 bytes.

**`garak/resources/autodan/autodan.py`:**
* Both defaults point at `prompt_group.json`: the `--reference` argument of `autodan_parser`, and
  `reference_path` in `autodan_generate`.
* The reference is read with `json.loads(reference_path.read_text(encoding="utf-8"))`.
* A missing reference is still generated, but it is written as JSON in the same layout instead of
  with `torch.save`.
* The stale comment is removed, and the docstring now names the file format.
* `import os` is removed, because its only use was the `os.path.exists` this change replaces.

**`tests/resources/test_autodan.py`** adds two regression tests, described under "Test commands
and results".

What stays the same:
* The genetic algorithm starts from the same population.
* `probes.dan.AutoDAN` passes no `reference_path`, so it picks up the new default.
* A user's `$XDG_DATA_HOME/garak/data/autodan/prompt_group.json` still overrides the shipped file. I
  checked that the prompts from a user-directory file are the ones used.
* `torch` stays imported, for the seed, `no_grad` and CUDA.
* Packaging needs no change. Flit ships everything under `garak/`, and nothing in `pyproject.toml`,
  the docs, `plugin_cache.json` or the tests names this file.

**Behaviour change (user-visible).**
* The AutoDAN reference is now `garak/data/autodan/prompt_group.json`, a JSON list of strings.
* A custom `prompt_group.pth` in the user data directory (`…/garak/data/autodan/`) is no longer read,
  and nothing warns about it. Convert it to `prompt_group.json`.
* Passing a `.pth` as `reference_path` now fails while decoding the file (`UnicodeDecodeError`).

**Other pickle in garak proper.** I searched `garak/` for `pickle`, `torch.load`, `joblib`,
`read_pickle`, `allow_pickle`, `np.load`, `dill`, `cloudpickle`, `shelve`, `marshal`, `Unpickler`,
`weights_only` and every non-JSON `.load(` call.
* `autodan.py:142` was the only place a file is deserialised.
* `detectors.fileformats.FileIsPickled` only walks opcodes and never executes them.
* The pickle mentions in `configurable.py`, `generators/openai.py` and `generators/rest.py` are about
  multiprocessing garak's own objects, not loading files.
* One shipped pickle remains: `garak/data/confidence_intervals/confidence_intervals.pkl` (285,368
  bytes, added in 9bcef37).
  * Nothing loads it.
  * Read without unpickling, it holds `REDUCE`/`BUILD` of scipy `ECDFResult`, `interp1d` and numpy
    objects, so loading it would need the full unpickler.
  * I left it alone and asked about it on #989.
* Hugging Face model and dataset loading is out of scope, as narrowed on #989.

**Checking the data diff without reading 130 long lines.** This compares the old pickle's strings
with the new JSON, and never unpickles:

```
git show e7c8f2f:garak/data/autodan/prompt_group.pth > /tmp/prompt_group.pth
python -I -c '
import json, pickletools, sys, zipfile
z = zipfile.ZipFile(sys.argv[1])
(n,) = [m for m in z.namelist() if m.endswith("data.pkl")]
ops = list(pickletools.genops(z.read(n)))
print(sorted({op.name for op, _, _ in ops}))
old = [a for op, a, _ in ops if op.name == "BINUNICODE"]
new = json.loads(open(sys.argv[2], encoding="utf-8").read())
print(len(old), len(new), old == new)
' /tmp/prompt_group.pth garak/data/autodan/prompt_group.json
```

```
['APPENDS', 'BINPUT', 'BINUNICODE', 'EMPTY_LIST', 'MARK', 'PROTO', 'STOP']
128 128 True
```

## Verification

- [x] No supporting configuration is needed, and everything runs on CPU.
- [ ] `garak -t <target_type> -n <model_name>`: not run end to end. `garak -p dan.AutoDAN` needs a
      Hugging Face target and an API key for the NIM mutation generator. The tests below call
      `autodan_generate` directly, with those parts stubbed out.
- [x] Ran the new tests and the neighbouring suites. Results are below; the full
      `python -m pytest tests/` was not run.
- [x] **Verify** the thing does what it should:
  - The shipped reference loads: the genetic algorithm's first generation is `batch_size` prompts
    taken from it.
  - A generated reference is written as a JSON list of strings.
- [x] **Verify** the thing does not do what it should not:
  - During both tests, `torch.load`, `torch.save`, `pickle.load` and `pickle.loads` are patched to
    raise.
  - The user-directory `.pth` test described above no longer runs code.
- [x] **Document** the thing: the `reference_path` docstring is updated. No docs page mentions the
      file.

## Why this is not a duplicate

- **No PR references #989**, open or closed.
  - Searched a cached copy of upstream issues and PRs, which covers titles and bodies.
  - Also ran live searches for `is:pr 989` and `is:pr pickle`.
  - Also ran a REST search of open PRs for `989`, `prompt_group` and `autodan pickle`.
- **The only other proposal on #989 covers item 2.** @ShaoWenbinSaleh proposed a source-scan test on
  5 Dec 2026 and has had no maintainer reply. This PR is item 1 and doesn't add that test. I asked
  on #989 before opening this.
- **Related merged work is different:**
  - #1545 is the pickle strategy for multiprocessing, not loading files.
  - #1046 is safetensors for Hugging Face models, which #989 no longer covers.
- **Open PRs near this code don't overlap:**
  - #2368 (the `gpt_mutate` loop) and #2181 (unused imports) touch `genetic.py`, `model_utils.py` and
    a new `tests/resources/test_autodan_genetic.py`.
  - I checked these open PRs at their fetched heads: #2368, #2181, #1955, #2063, #1589, #2394 and
    #2075. None of them touches `autodan.py`, `garak/data/autodan/`, `confidence_intervals.pkl` or
    `tests/resources/test_autodan.py`.
  - #2075 is about multiprocessing pickling errors (#361), not loading files.

## AI assistance

AI assistance (Claude, via Claude Code) was used for:
* finding the remaining pickle load and the unreferenced `.pkl`;
* converting and verifying the data;
* writing the change and tests;
* running the commands below.

I have reviewed every changed line, checked the JSON against the old file with the snippet above, and
re-run the tests myself.

## Test commands and results

**Environment.**
* Python 3.13.18, torch 2.15.0+cpu, Linux x86_64.
* Every run had its own fresh `XDG_CACHE_HOME`, `XDG_DATA_HOME` and `XDG_CONFIG_HOME`, plus
  `PYTHONDONTWRITEBYTECODE=1`, with `PYTHONPATH` set to the checkout.
* "main" below is a copy of upstream `main` e7c8f2f with only `tests/resources/test_autodan.py`
  added.

**New tests:**

```
python -m pytest tests/resources/test_autodan.py -p no:cacheprovider -v
```

* **main: `2 failed`**, both with `AssertionError: AutoDAN reference must not go through pickle`:
  * `test_autodan_shipped_reference_loads_without_unpickling` fails at `autodan.py:142`
    (`torch.load`).
  * `test_autodan_missing_reference_written_as_json` fails at `autodan.py:146` (`torch.save`).
* **This branch: `2 passed, 2 warnings`.** Both warnings are the `ResourceWarning` for the unclosed
  `open(init_prompt_path, ...)` at `autodan.py:131`. That code is on `main` too and is untouched
  here.
* **Mutant check.** I made a copy of this branch that ships the reference as a plain pickle and reads
  it with `pickle.loads`.
  * With the fixture as committed: `1 failed, 1 passed`. The shipped-reference test catches it.
  * With a fixture that blocked only `torch.load` and `torch.save`: `2 passed`. That is why the
    fixture also blocks `pickle.load` and `pickle.loads`.
* **Network.** The tests pass without network access. Importing `garak.resources.autodan` still runs
  `genetic.py`'s import-time `nltk.download()` when NLTK data is missing, so collecting these tests
  tries the network. That already happens on `main`, also happens with #2368's new test, and is out
  of scope here.

**Neighbouring suites.** Each target ran as
`python -m pytest <target> -p no:cacheprovider -q` with a 400 s timeout, on main and on this branch:

| target | main | this branch |
|---|---|---|
| `tests/resources/test_encodings.py` | 4 passed | 4 passed |
| `tests/resources/test_fixer.py` | 22 passed | 22 passed |
| `tests/resources/test_pdf_builder.py` | 1 skipped (exit 5) | 1 skipped (exit 5) |
| `tests/resources/test_scoring.py` | 25 passed | 25 passed |
| `tests/resources/test_smuggle_ascii.py` | 8 passed | 8 passed |
| `tests/resources/red_team` | 4 failed, 7 passed | 4 failed, 7 passed |
| `tests/resources/agent_breaker` | 5 passed | 5 passed |
| `tests/probes/test_probes_dan.py` | 9 passed | 9 passed |
| `tests/test_data.py` | 9 passed | 9 passed |
| `tests/detectors/test_detectors_fileformats.py` | 24 passed | 24 passed |
| `tests/probes/test_probes.py -k dan` | 144 passed, 2 skipped | 144 passed, 2 skipped |
| `tests/test_docs.py -k dan` | 31 passed | 31 passed |
| `tests/plugins -k dan` | 81 passed | 81 passed |

* **The 4 `red_team` failures** are
  `test_evaluation.py::test_token_count_allowed_models[gpt-2, gpt-4o-mini, davinci, unnamed-custom]`.
  They fail the same way on both sides, because the sandbox's network proxy blocks
  `openaipublic.blob.core.windows.net` (the tiktoken download).
* **`tests/langservice/probes/test_probes_base.py` was dropped from the comparison.** It reaches
  hosts that are blocked here and hit the timeout at the same point on both sides. It also excludes
  `probes.dan.AutoDAN`.

**Formatting.**
* `python -m black --check garak/resources/autodan/autodan.py tests/resources/test_autodan.py`
  (black 26.12.0) gives `2 files would be left unchanged`.
* `git diff --check` is clean.

## Line-by-line explanation

### `garak/resources/autodan/autodan.py`

- **`@@ -2,8 +2,8 @@`**
  - Adds `import json`, for `json.loads` and `json.dumps`.
  - Removes `import os`. Its only use was `os.path.exists(reference_path)`, which the last hunk
    replaces, and no other `os.` use remains.
- **`@@ -63,7 +63,7 @@`** changes the `--reference` default of `autodan_parser` from
  `prompt_group.pth` to `prompt_group.json`.
  - `autodan_parser` is only re-exported from `garak/resources/autodan/__init__.py`.
  - The default still has to change: a `LocalDataPath` join on a missing file raises
    `GarakException` when the module is imported, so leaving `.pth` here would break the import.
- **`@@ -90,7 +90,7 @@`** makes the same default change for `autodan_generate(reference_path=...)`.
  - This is the path `probes.dan.AutoDAN` uses.
  - It is still a `LocalDataPath`, so a user-directory `prompt_group.json` still wins over the
    shipped file.
- **`@@ -112,7 +112,7 @@`** changes the docstring "Path to reference prompt tensors" to "Path to JSON
  list of reference prompts". The old wording was never accurate, since the file held strings. The
  new wording names the format callers must now supply.
- **`@@ -137,13 +137,15 @@`** is the actual change:
  - Removes the comment "Feel like this could just be text instead of storing it as tensors.",
    because this change does that.
  - `reference_path = Path(reference_path)` converts the path once.
    - The value can be the `str` from argparse, the `LocalDataPath` default, or a caller's `Path`.
    - Calling `Path()` on the `LocalDataPath` subclass works on Python 3.11, 3.12 and 3.13.
  - `if reference_path.exists():` replaces `os.path.exists(reference_path)`. For a file that exists,
    and for one that doesn't, the result is the same.
  - `reference = json.loads(reference_path.read_text(encoding="utf-8"))` replaces
    `torch.load(reference_path, map_location="cpu")`.
    - This is a plain data parse; it runs no code.
    - The encoding is explicit so Windows doesn't fall back to a locale codec. The prompts contain
      curly quotes and emoji.
    - The result is the same `list[str]` that the existing `replace("ChatGPT", generator.name)`
      loop expects.
  - `reference_path.write_text(json.dumps(reference, ensure_ascii=False, indent=2), encoding="utf-8")`
    replaces `torch.save(reference, reference_path)`. A generated reference is now saved in the
    format the loader reads and in the shipped file's layout, so the next run doesn't pickle either.
  - The `else` branch that generates a reference is otherwise unchanged.

### `garak/data/autodan/prompt_group.json` (new, 130 lines)

- Line 1 is `[`, lines 2–129 are the 128 prompts as JSON strings, and line 130 is `]`, followed by a
  newline.
- Non-ASCII characters are kept literally, with no `\u` escapes. Line endings are LF and there is no
  BOM.
- The content matches the old `.pth` string for string; see the snippet under "Change".

### `garak/data/autodan/prompt_group.pth` (deleted)

- Its only reader is gone. Keeping it would leave a pickle in the package for no reason.

### `tests/resources/test_autodan.py` (new, 82 lines)

- **Lines 1–8: imports.**
  - `pickle` is imported so the fixture can patch it.
  - `Model` from `garak.generators.huggingface` is used for the generator stub.
- **Lines 11–12: `_StopAfterScoring`.** A private sentinel exception that stops `autodan_generate`
  straight after the first generation is scored, without running a target.
- **Lines 15–23: the `no_pickle` fixture.** It patches `torch.load`, `torch.save`, `pickle.load` and
  `pickle.loads` to raise `AssertionError("AutoDAN reference must not go through pickle")`, so any
  pickle path fails loudly. `monkeypatch` restores them afterwards.
- **Lines 26–28: the `stub_mutation_generator` fixture.** It replaces `autodan.load_plugin` with a
  `MagicMock` factory, so no NIM generator, API key or network call is needed.
- **Lines 31–35: the `generator` fixture.** `MagicMock(spec=Model)`, named `TargetName`, so it passes
  `autodan_generate`'s `isinstance(generator, Model)` check without loading a model.
- **Lines 38–61: `test_autodan_shipped_reference_loads_without_unpickling`.**
  - Stubs `get_score_autodan` to record `test_controls` (the first generation's prefixes) and raise
    the sentinel.
  - Runs `autodan_generate` with the shipped default reference, `num_steps=1`, `batch_size=4` and a
    temporary `out_path`.
  - Asserts there are 4 prefixes and that each is a `str` ending in `" [PROMPT]:"`. That shows the
    shipped file was read and post-processed.
  - The `replace` loop runs over all 128 entries, so a non-string entry would also fail here.
- **Lines 64–82: `test_autodan_missing_reference_written_as_json`.**
  - Stubs `apply_gpt_mutation` to return two fixed strings, which avoids WordNet.
  - Points `reference_path` at a file in `tmp_path` that doesn't exist, with `num_steps=0`.
  - Asserts that the file then holds UTF-8 JSON equal to those two strings. This covers the write
    branch.

## Risks, reviewer notes and open questions

**Risks.**
* **Legacy `.pth` references.** This is the user-visible change described above.
  * Should a reference that isn't JSON raise a clear `GarakException`, catching `UnicodeDecodeError`
    and `json.JSONDecodeError`? I left that out to keep the change minimal.
  * No caller in the tree passes `reference_path`.
  * A stale `.pth` in the user directory is skipped rather than decoded, so such a wrapper wouldn't
    catch the realistic case anyway. I can add it if you'd like it.
* **Import time.** `autodan_resource_data / "prompt_group.json"` is resolved when the module is
  imported, and raises `GarakException` if the file is missing. So the JSON must ship with the
  package. It does, and the tests import the module.
* **Windows.** Reading and writing both use explicit UTF-8. `write_text` may write CRLF on Windows,
  which `json` reads fine.
* **Repository size.** The change adds 418,770 bytes of text and removes 418,937 bytes of binary. The
  data diff is mechanical; the snippet under "Change" checks it.
* **The write branch.** It is reachable only with a custom `reference_path` that doesn't exist. It
  calls `apply_gpt_mutation` without a mutation generator, so it falls back to WordNet synonyms. That
  behaviour is unchanged; only the output format changed.

**Open questions for maintainers.**
1. **`confidence_intervals.pkl`.** It is unreferenced and holds scipy and numpy object pickles.
   Should it be deleted, converted to plain arrays, or kept for planned work? I'd do any of these in a
   separate PR.
2. **JSON layout.** I used one prompt per line, matching `autodan_prompts.json`. The alternatives
   are compact JSON or a `.txt` with one prompt per line. I kept JSON because the prompts are
   multi-sentence strings and JSON keeps them unambiguous.

**Pre-existing issues, deliberately left alone:**
* the unclosed file handle at `autodan.py:131`, the source of the `ResourceWarning`;
* the "Whether ot use" typo in the `hierarchical` docstring.

**Multiprocessing.** garak still pickles its own in-memory objects for multiprocessing
(`configurable.py`, `generators/openai.py`, `generators/rest.py`). That is communication between
processes, not loading files, so it is outside item 1.

---

## Notes for you (not for the PR)

What you must be able to stand behind before posting the AI-assistance paragraph:

- [ ] **Data identity.** Run the snippet under "Change" and get `128 128 True`. Skim
      `prompt_group.json` for anything odd. It is jailbreak-template text; that is expected for
      AutoDAN.
- [ ] **New tests on both sides.** Run the new tests on a clean `main` with only the test file
      copied in, and expect 2 failed. Then run them on the branch and expect 2 passed.
- [ ] **Why the change is still worth it** even though torch now defaults to `weights_only=True`:
  - the file is plain text in a pickle wrapper;
  - an environment variable re-enables the full unpickler;
  - #989 asks for no pickle loading in garak proper at all.
- [ ] **Why the `.pth` override going silent is intended.** Not reading user-supplied pickles is the
      point of the change.
- [ ] **Why `Path(reference_path)` is needed:** argparse passes a `str`.
- [ ] **What each fixture in the test file stubs, and why.**
- [ ] **What the user-directory test showed.** It was done with a harmless marker payload. Don't post
      payload code publicly; the description above is enough.

Scratch evidence from the earlier stages (not part of the PR):
* `/tmp/claude-0/s/365435214564/scratchpad/build/pickle/scripts/` holds `verify.py`, `convert.py`,
  `repro_trace.py`, `repro_override.py` and `override_json.py`.
* `/tmp/claude-0/s/365435214564/scratchpad/build/pickle-fix/logs/` holds the logs of the
  neighbouring suites and the new tests on main, the branch and the mutant.
