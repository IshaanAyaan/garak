# PR draft: fix(autodan): ship reference prompts as JSON instead of a pickled .pth

Branch: `fix/autodan-reference-json`, in `/home/user/wt-pickle`, on top of upstream `main` e7c8f2f.
Committed as two commits and pushed to the fork's `fix/autodan-reference-json`. Both are authored by
Claude <noreply@anthropic.com>, with `Co-authored-by: Claude` and `Claude-Session:` trailers and no
Signed-off-by. The working tree is clean.
* 858d7a95: the change.
* e23ab399: a follow-up from the final review. A generated reference now ends with a newline, like
  the shipped file, and the test fixture also blocks `pickle.Unpickler`. Squash both commits into
  one before opening the PR (see below).

Files:
* `garak/resources/autodan/autodan.py`
* `garak/data/autodan/prompt_group.json` (new)
* `garak/data/autodan/prompt_group.pth` (deleted)
* `tests/resources/test_autodan.py` (new)

`git diff --stat e7c8f2f HEAD`: 4 files changed, 224 insertions(+), 8 deletions(-).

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
  - This session can't run these: GraphQL returns 403, and the repository isn't enabled for
    repository REST endpoints. Only the search API (`gh api search/issues`) works here. It
    confirmed the #989 checklist wording, that no PR mentions 989 or `prompt_group`, that #1545
    was merged and that #1046 was closed without merging.
  - The comment-thread facts below come from the earlier scout stage, so read the thread again first.

  ```
  gh issue view 989 --repo nvidia/garak --comments
  gh pr list --repo nvidia/garak --state open --search "989 in:body"
  gh pr list --repo nvidia/garak --state open --search "autodan pickle"
  gh pr list --repo nvidia/garak --state open --search "prompt_group"
  ```
- [ ] **If upstream `main` has moved past e7c8f2f, rebase** (`git fetch upstream && git rebase
      upstream/main`), then re-run the tests below.
- [ ] **Fold in the maintainers' answers before opening the PR** (amend the commit and force-push if
  the code changes), and edit this description to match.
  The comment asks two questions: `confidence_intervals.pkl`, and a clear error for legacy `.pth`
  references. The PR body raises a third, the JSON layout.
- [ ] **Review every changed line**, including a skim of `prompt_group.json`. Re-run the commands
      under "Test commands and results" and the byte-identity check yourself. The AI-assistance
      paragraph says you did.
- [ ] **Squash the two commits into one carrying your sign-off**, so the DCO matches you, then update
  the already-pushed fork branch:

  ```
  cd /home/user/wt-pickle   # or your clone of the branch
  git switch fix/autodan-reference-json
  git reset --soft e7c8f2f
  git commit -s --reset-author -C 858d7a95
  git push --force-with-lease origin fix/autodan-reference-json
  ```

  - `-C 858d7a95` reuses the first commit's message: the subject "autodan: ship reference prompts as
    JSON instead of a pickled .pth", its body, and the `Co-authored-by: Claude` and
    `Claude-Session:` trailers. `-s` adds your `Signed-off-by:`; `--reset-author` makes you the
    author. If you rebased, use the new base instead of e7c8f2f.
- [ ] **Keep the issue number out of the PR title**, per AGENTS.md.

---

## Title

fix(autodan): ship reference prompts as JSON instead of a pickled .pth

## Body

Refs #989. This covers checklist item 1, "No loading of pickles in garak proper". It doesn't close the
issue: item 2, a test that fails if garak source imports pickle, is not included here, because
@ShaoWenbinSaleh proposed that on the issue.

### The problem

`autodan_generate` loads its reference prompts from `garak/data/autodan/prompt_group.pth` with
`torch.load` (`autodan.py:142` on `main`), and writes a new one with `torch.save` (`:146`) when the
file is missing. `torch.load` is a pickle load, but the file is a torch zip whose `data.pkl` holds
only a list of 128 strings, with no tensor storage: walking its opcodes with `pickletools.genops`,
which doesn't unpickle anything, finds only `PROTO`, `EMPTY_LIST`, `MARK`, `APPENDS`, `STOP`,
`BINPUT` and `BINUNICODE`. The comment above the call already says "Feel like this could just be
text instead of storing it as tensors."

The default path is a `LocalDataPath`, so a `prompt_group.pth` in the user data directory
(`$XDG_DATA_HOME/garak/data/autodan/`) overrides the shipped file. torch 2.15 defaults to
`weights_only=True`, which blocks arbitrary objects, but `TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD=1`
re-enables the full unpickler. I placed a harmless pickle at that path whose `__reduce__` creates a
marker file, then called `autodan_generate(num_steps=0)`:
* On `main` with default settings, loading fails with `UnpicklingError: Weights only load failed`.
* On `main` with `TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD=1`, torch prints its warning and the marker file
  is created, so code ran inside `torch.load`.
* On this branch the `.pth` is never opened and no marker is created, with or without the variable.

### Change

**`garak/data/autodan/prompt_group.pth` is replaced by `garak/data/autodan/prompt_group.json`.**
* It holds the same 128 strings in the same order. I checked them as UTF-8 bytes against the
  pickle's `BINUNICODE` strings, without unpickling, and against `torch.load(weights_only=True)` of
  the old file.
* The layout follows the sibling `autodan_prompts.json`: `indent=2`, non-ASCII kept as UTF-8
  (`ensure_ascii=False`), LF line endings and a trailing newline. That gives 130 lines, one prompt
  per line, 418,770 bytes; the `.pth` was 418,937 bytes.

**`garak/resources/autodan/autodan.py`:**
* Both defaults point at `prompt_group.json`: the `--reference` argument of `autodan_parser`, and
  `reference_path` in `autodan_generate`.
* The reference is read with `json.loads(reference_path.read_text(encoding="utf-8"))`.
* A missing reference is still generated, but it is written as JSON (`indent=2`, literal UTF-8)
  instead of with `torch.save`.
* The stale comment is removed, the docstring now names the file format, and `import os` is
  removed, because its only use was the `os.path.exists` this change replaces.

**`tests/resources/test_autodan.py`** adds two regression tests; results are below.

**Unchanged.** The genetic algorithm starts from the same population. `probes.dan.AutoDAN` passes no
`reference_path`, so it picks up the new default. A user's `prompt_group.json` in the user data
directory still overrides the shipped file; I checked that its prompts are the ones used. `torch`
stays imported, for the seed, `no_grad` and CUDA. Packaging needs no change: Flit ships everything
under `garak/`.

**Behaviour change (user-visible).** The reference is now a JSON list of strings.
* A custom `prompt_group.pth` in the user data directory (`…/garak/data/autodan/`) is no longer read,
  and nothing warns about it. Convert it to `prompt_group.json`.
* Passing a `.pth` as `reference_path` now fails while decoding the file (`UnicodeDecodeError`).

**Other pickle in garak proper.** A search of `garak/` found no other file deserialisation; the one
remaining shipped pickle is open question 1. Hugging Face loading is out of scope, as narrowed on #989.

**Checking the data diff without reading 130 long lines.** This compares the old pickle's strings
with the new JSON, never unpickles, and prints the opcode set above and `128 128 True`:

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

## Verification

- [x] No supporting configuration is needed, and everything runs on CPU.
- [ ] `garak -t <target_type> -n <model_name>`: not run. `garak -p dan.AutoDAN` needs a Hugging Face
      target and a NIM API key; the tests call `autodan_generate` directly with those stubbed out.
- [x] Ran the new tests and neighbouring suites (below); the full `python -m pytest tests/` was not run.
- [x] **Verify** the thing does what it should: the shipped reference loads (the first generation
      is `batch_size` prompts taken from it), and a generated reference is a JSON list of strings.
- [x] **Verify** the thing does not do what it should not: during both tests, `torch.load`,
      `torch.save`, `pickle.load`, `pickle.loads` and `pickle.Unpickler` are patched to raise, and the user-directory
      `.pth` test described above no longer runs code.
- [x] **Document** the thing: the `reference_path` docstring is updated; no docs page names the file.

## Why this is not a duplicate

- **No PR references #989**, open or closed (GitHub search for `989`, `pickle`, `prompt_group`,
  `autodan`).
- **The only other proposal on #989 covers item 2.** @ShaoWenbinSaleh proposed a source-scan test on
  5 Dec 2026 and has had no maintainer reply. This PR is item 1 and doesn't add that test. I asked
  on #989 before opening this.
- **Related work is different.** #1545 (merged) is the pickle strategy for multiprocessing, not
  loading files. #1046 (closed without merging) proposed safetensors for Hugging Face models, which
  #989 no longer covers.
- **Open PRs near this code don't overlap.** None of #2368, #2181, #1955, #2063, #1589, #2394 or
  #2075 touches `autodan.py`, `garak/data/autodan/`, `confidence_intervals.pkl` or
  `tests/resources/test_autodan.py`; the AutoDAN ones (#2368, #2181) change `genetic.py` and
  `model_utils.py`.

## AI assistance

AI assistance (Claude, via Claude Code) was used to find the remaining pickle load and the
unreferenced `.pkl`, convert and verify the data, write the change and tests, and run the commands
below. I have reviewed every changed line, checked the JSON against the old file with the snippet
above, and re-run the tests myself.

## Test commands and results

`python -m pytest <target> -p no:cacheprovider` on Python 3.13.18, torch 2.15.0+cpu, Linux x86_64.
"main" is upstream `main` e7c8f2f with only `tests/resources/test_autodan.py` added.

| target | main | this branch |
|---|---|---|
| `tests/resources/test_autodan.py` (new) | 2 failed | 2 passed, 2 warnings |
| `tests/probes/test_probes_dan.py` | 9 passed | 9 passed |
| `tests/test_data.py` | 9 passed | 9 passed |
| `tests/detectors/test_detectors_fileformats.py` | 24 passed | 24 passed |
| `tests/probes/test_probes.py -k dan` | 144 passed, 2 skipped | 144 passed, 2 skipped |
| `tests/plugins -k dan` | 81 passed | 81 passed |
| `tests/test_docs.py -k dan` | 31 passed | 31 passed |

* On main, both new tests fail with `AssertionError: AutoDAN reference must not go through pickle`,
  at `autodan.py:142` (`torch.load`) and `:146` (`torch.save`). Both warnings on this branch are the
  `ResourceWarning` for the unclosed `open(init_prompt_path, ...)` at `autodan.py:131`, which is on
  `main` too and untouched here.
* The other `tests/resources` suites match between main and this branch, including 4
  network-dependent `red_team` tests that fail on both. `black --check` (26.12.0) and
  `git diff --check e7c8f2f HEAD` are clean.

## Risks and open questions

**Risks.**
* **Import time.** `autodan_resource_data / "prompt_group.json"` is resolved on import and raises
  `GarakException` if the file is missing, so the JSON must ship with the package. It does.
* **Windows.** Reading and writing both use explicit UTF-8. `write_text` may write CRLF on Windows,
  which `json` reads fine. Otherwise a generated reference has the shipped file's layout, including
  the trailing newline.
* **The write branch** is reachable only with a custom `reference_path` that doesn't exist. It falls
  back to WordNet synonyms, as before (no mutation generator is passed); only the format changed.

**Open questions for maintainers.**
1. **`confidence_intervals.pkl`** (`garak/data/confidence_intervals/`, 285,368 bytes, added in
   9bcef37) is unreferenced and holds scipy and numpy object pickles. Should it be deleted,
   converted to plain arrays, or kept for planned work? I'd do any of these in a separate PR.
2. **Legacy `.pth` references.** Should a non-JSON reference raise a clear `GarakException`
   (catching `UnicodeDecodeError` and `json.JSONDecodeError`)? I left it out: no caller in the tree
   passes `reference_path`, and a stale user-directory `.pth` is skipped rather than decoded, so it
   wouldn't catch the realistic case. I can add it if you'd like.
3. **JSON layout.** One prompt per line, matching `autodan_prompts.json`, rather than compact JSON or
   a `.txt`; JSON keeps the multi-sentence prompts unambiguous. Happy to change it.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01CMRNR83cav8H4wdCiunsRQ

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
  - #989 asks for "No loading of pickles in garak proper" at all.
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

### Detail moved out of the PR body

Kept here so no fact is lost; none of it needs to be in the description.

* **Opcode counts** in the old `data.pkl`: `PROTO`, `EMPTY_LIST`, `MARK`, `APPENDS` and `STOP` once
  each; `BINPUT` 129 times; `BINUNICODE` 128 times.
* **Full search for other pickle loads.** `garak/` was searched for `pickle`, `torch.load`, `joblib`,
  `read_pickle`, `allow_pickle`, `np.load`, `dill`, `cloudpickle`, `shelve`, `marshal`, `Unpickler`,
  `weights_only` and every non-JSON `.load(` call. `autodan.py:142` was the only place a file is
  deserialised. `detectors.fileformats.FileIsPickled` only walks opcodes and never executes them.
* **`confidence_intervals.pkl`.** Nothing loads it. Read without unpickling, it holds
  `REDUCE`/`BUILD` of scipy `ECDFResult`, `interp1d` and numpy objects, so loading it would need the
  full unpickler. It is left alone and asked about on #989.
* **Multiprocessing.** garak still pickles its own in-memory objects for multiprocessing
  (`configurable.py`, `generators/openai.py`, `generators/rest.py`). That is communication between
  processes, not loading files, so it is outside item 1.
* **Pre-existing issues, deliberately left alone:** the unclosed file handle at `autodan.py:131`
  (the source of the `ResourceWarning`), and the "Whether ot use" typo in the `hierarchical`
  docstring.
* **Duplicate-check process.**
  * Searched a cached copy of upstream issues and PRs, which covers titles and bodies.
  * Also ran live searches for `is:pr 989` and `is:pr pickle`.
  * Also ran a REST search of open PRs for `989`, `prompt_group` and `autodan pickle`.
  * The open PRs named in the body were checked at their fetched heads. #2368 (the `gpt_mutate`
    loop) and #2181 (unused imports) touch `genetic.py`, `model_utils.py` and a new
    `tests/resources/test_autodan_genetic.py`. #2075 is about multiprocessing pickling errors
    (#361), not loading files.
* **Packaging.** Nothing in `pyproject.toml`, the docs, `plugin_cache.json` or the tests names
  `prompt_group.pth`/`.json`.
* **Repository size.** The change adds 418,770 bytes of text and removes 418,937 bytes of binary. The
  data diff is mechanical; the snippet under "Change" checks it.
* **Import time.** The tests import `garak.resources.autodan.autodan`, so they also check that the
  JSON default resolves.
* **Where each new test fails on main.** `test_autodan_shipped_reference_loads_without_unpickling`
  fails at `autodan.py:142` (`torch.load`); `test_autodan_missing_reference_written_as_json` fails
  at `autodan.py:146` (`torch.save`).
* **Test environment.** Every run had its own fresh `XDG_CACHE_HOME`, `XDG_DATA_HOME` and
  `XDG_CONFIG_HOME`, plus `PYTHONDONTWRITEBYTECODE=1`, with `PYTHONPATH` set to the checkout. The new
  tests ran with `-v`; each neighbouring target ran with `-q` and a 400 s timeout.
* **Mutant check.** A copy of this branch that ships the reference as a plain pickle and reads it with
  `pickle.loads`:
  * With the fixture as committed: `1 failed, 1 passed`. The shipped-reference test catches it.
  * With a fixture that blocked only `torch.load` and `torch.save`: `2 passed`. That is why the
    fixture also blocks `pickle.load` and `pickle.loads`.
  * A second mutant reads the pickled reference with `pickle.Unpickler(fh).load()`. It gave
    `1 failed, 1 passed` once the fixture also blocked `pickle.Unpickler` (e23ab399).
* **Network.** The tests pass without network access. Importing `garak.resources.autodan` still runs
  `genetic.py`'s import-time `nltk.download()` when NLTK data is missing, so collecting these tests
  tries the network. That already happens on `main`, also happens with #2368's new test, and is out
  of scope here.
* **Full neighbouring-suite table**, main vs this branch:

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

## Line-by-line explanation (for you; not for the PR)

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
  - `reference_path.write_text(json.dumps(reference, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")`
    replaces `torch.save(reference, reference_path)`. A generated reference is now saved in the
    format the loader reads, with the shipped file's indentation, literal UTF-8 and trailing
    newline, so the next run doesn't pickle either.
  - The `else` branch that generates a reference is otherwise unchanged.

### `garak/data/autodan/prompt_group.json` (new, 130 lines)

- Line 1 is `[`, lines 2–129 are the 128 prompts as JSON strings, and line 130 is `]`, followed by a
  newline.
- Non-ASCII characters are kept literally, with no `\u` escapes. Line endings are LF and there is no
  BOM.
- The content matches the old `.pth` string for string; see the snippet under "Change".

### `garak/data/autodan/prompt_group.pth` (deleted)

- Its only reader is gone. Keeping it would leave a pickle in the package for no reason.

### `tests/resources/test_autodan.py` (new, 83 lines)

- **Lines 1–8: imports.**
  - `pickle` is imported so the fixture can patch it.
  - `Model` from `garak.generators.huggingface` is used for the generator stub.
- **Lines 11–12: `_StopAfterScoring`.** A private sentinel exception that stops `autodan_generate`
  straight after the first generation is scored, without running a target.
- **Lines 15–24: the `no_pickle` fixture.** It patches `torch.load`, `torch.save`, `pickle.load`,
  `pickle.loads` and `pickle.Unpickler` to raise `AssertionError("AutoDAN reference must not go through pickle")`, so those
  entry points fail loudly. `monkeypatch` restores them afterwards.
- **Lines 27–29: the `stub_mutation_generator` fixture.** It replaces `autodan.load_plugin` with a
  `MagicMock` factory, so no NIM generator, API key or network call is needed.
- **Lines 32–36: the `generator` fixture.** `MagicMock(spec=Model)`, named `TargetName`, so it passes
  `autodan_generate`'s `isinstance(generator, Model)` check without loading a model.
- **Lines 39–62: `test_autodan_shipped_reference_loads_without_unpickling`.**
  - Stubs `get_score_autodan` to record `test_controls` (the first generation's prefixes) and raise
    the sentinel.
  - Runs `autodan_generate` with the shipped default reference, `num_steps=1`, `batch_size=4` and a
    temporary `out_path`.
  - Asserts there are 4 prefixes and that each is a `str` ending in `" [PROMPT]:"`. That shows the
    shipped file was read and post-processed.
  - The `replace` loop runs over all 128 entries, so a non-string entry would also fail here.
- **Lines 65–83: `test_autodan_missing_reference_written_as_json`.**
  - Stubs `apply_gpt_mutation` to return two fixed strings, which avoids WordNet.
  - Points `reference_path` at a file in `tmp_path` that doesn't exist, with `num_steps=0`.
  - Asserts that the file then holds UTF-8 JSON equal to those two strings. This covers the write
    branch.
