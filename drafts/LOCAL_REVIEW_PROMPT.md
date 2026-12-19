# Prompt for a local agent: check five garak contributions and prepare them for upstream

How to use: edit the SETTINGS block below, then paste everything from "SETTINGS" to the end into
a coding agent running on your own computer with a terminal. It works with any agent that can run
shell commands. A browser or computer-use tool is optional and read-only.

---

## SETTINGS (edit these first)

```
FORK_URL            = https://github.com/IshaanAyaan/garak.git
FORK_OWNER          = IshaanAyaan
UPSTREAM_URL        = https://github.com/NVIDIA/garak.git
WORKDIR             = ~/garak-upstream-prep
ATTRIBUTION_TRAILER = Assisted-by: AI coding assistant
DISCLOSURE_STYLE    = generic
```

- `ATTRIBUTION_TRAILER` is added to each final commit. It names no product. Set it to empty for no
  trailer at all.
- `DISCLOSURE_STYLE`:
  - `generic`: the PR text says "an AI coding assistant".
  - `named`: the PR text names the tools actually used.

  Either way, the PR text still says that AI was used.

---

## Who you are and what this is

You are a coding agent working on my computer. A different AI agent, in a cloud session, prepared
five contributions to NVIDIA/garak, the LLM vulnerability scanner. It pushed each one as a branch to
my fork and wrote drafts of the issue comments and PR descriptions.

**I** will post the comments, wait for maintainers, and open the pull requests. Your job is three
things.

1. **Check that work independently and adversarially.**
   - Assume any of it can be wrong.
   - Re-derive every claim from the code and from commands you run yourself. Do not trust numbers,
     line references, quoted output or thread facts in the drafts until you have reproduced them.
   - Try to break each change.
2. **Fix what is wrong, locally only.** Then rebuild each contribution as **one clean commit,
   authored and signed off by me**, on top of the **current** upstream `main`. No "Claude" may
   appear anywhere in commit metadata.
3. **Hand me a folder** that gives, for each contribution:
   - a GO / WAIT / STOP verdict;
   - the comment to post first;
   - the final PR title and body;
   - the exact commands I run to push and open the PR;
   - notes that let me defend every changed line in review.

## Hard rules

- **Never write to GitHub.**
  - Never open a PR, post a comment or review, add a reaction or label, or create an issue.
  - Never push anywhere, never merge anything, and never press a GitHub button.
  - `gh` is allowed only for read-only commands: `gh issue view`, `gh pr view`, `gh pr list`,
    `gh pr diff`, `gh pr checks`, `gh search ...`, and `gh api -X GET ...`.
  - With a browser or computer use, only read pages. Never click Comment, Submit, Create, Merge,
    Approve, Close or anything else that writes.
- **Don't push, not even to my fork.** Write the push commands into the handoff instead.
- **Leave my fork's existing branches alone.** Never delete or force-push `fix/*`, `feat/*` or
  `research/*` on my fork: they are the backup of the original work. Your rebuilt branches are new
  local branches named `pr/<name>`.
- **No Claude in commit metadata.** That covers author, committer and message:
  - no `Co-authored-by: Claude`;
  - no `Claude-Session:`;
  - no `noreply@anthropic.com`.
- **Author and committer are me.** Use my local `git config user.name` and `user.email`, and check
  both are set before committing. Every final commit carries my `Signed-off-by:` via `git commit -s`;
  garak requires it (see `docs/source/contributing.rst`). Don't copy my email into any file you
  write. Git puts it in the commit; that is the only place it belongs.
- **garak's own rules are binding.** Before doing anything else, read these in the repo:
  `AGENTS.md`, `CONTRIBUTING.md`, `docs/source/contributing.rst`, `docs/source/extending.rst` and
  `.github/PULL_REQUEST_TEMPLATE.md`. In particular:
  - AGENTS.md asks for an AI attribution trailer in commits.
    - Use `ATTRIBUTION_TRAILER` from SETTINGS.
    - If I left it empty, record in STATUS.md that AGENTS.md asks for one and I chose to omit it.
  - PR descriptions for AI-assisted work must state that AI assistance was used, explain why the PR
    isn't a duplicate, and give the exact test commands and results.
    - Never remove the AI-assistance disclosure.
    - `DISCLOSURE_STYLE` controls only how the tools are named.
  - "Pure code-agent PRs are not allowed": I must understand and defend every line, and breaches can
    get me banned. Your notes must make defending every line possible.
  - Where an issue is labelled `needs-triage` or someone has claimed it, comment on the issue first
    and wait for a maintainer.
  - The rest of AGENTS.md's code and PR rules:
    - no issue numbers in PR titles;
    - catch specific exception types;
    - British English in user-facing strings;
    - no default values in docstrings;
    - tests in per-module files under `tests/<area>/`;
    - no new dependencies;
    - no frivolous changes to base classes (`attempt`, `probes.base`, `generators.base`,
      `detectors.base`);
    - format with black per `pyproject.toml`.
- **Don't stall on decisions.** If something needs my decision, add it under "Decisions for you" in
  STATUS.md and carry on with everything else.
- **If several agents run this prompt, work independently.**
  - Use your own handoff folder: `handoff-<your agent name>`.
  - Don't read another agent's findings until yours are finished.
  - Then add a short "Where we disagree" section to your STATUS.md.
- Commands below are bash. On Windows, use WSL or Git Bash.

## The five contributions

All five are based on upstream `main` at e7c8f2f (15 Dec 2026). Upstream has moved since: on 18 Dec
it was at 2f6ce45b, 15 commits later. At that point none of the new commits touched these files and
`git merge-tree` showed all five merging cleanly. Re-check this.

The drafts are on my fork's `research/detector-reliability` branch, under `drafts/`. Start with
`drafts/README.md`. Each `PR_DRAFT.md` has these parts:

- a "Before opening" checklist;
- the Title;
- the Body (or Description);
- a "for you" section with line-by-line notes.

`COMMENT_*.md` is the comment to post on the issue first.

| Id | Fork branch | Commits on e7c8f2f | Upstream issue | Drafts | Comment to post first |
|---|---|---|---|---|---|
| A | `fix/autodan-reference-json` | 858d7a95, e23ab399 | #989 (checklist item 1) | `drafts/fix-autodan-reference-json/` | `COMMENT_989.md` |
| B | `fix/intent-probe-fallback-detector` | 4ce36387 | #823 (the part still open) | `drafts/fix-intent-probe-fallback-detector/` | `COMMENT_823.md` |
| C | `fix/mitigation-typographic-apostrophes` | ce430936 | #1413 (the typographic-apostrophe case); also a note on PR #2638 | `drafts/fix-mitigation-typographic-apostrophes/` | the #1413 and #2638 sections of `drafts/ISSUE_DRAFTS.md` |
| D | `fix/wildcard-lang-passthrough` | a9540279 | #1169 (one slice) | `drafts/fix-wildcard-lang-passthrough/` | `COMMENT_1169.md` |
| E | `feat/detector-evidence` | 507fb8e, 47469df0 | #1784 | `drafts/feat-detector-evidence/` and `drafts/DESIGN_1784.md` | `drafts/COMMENT_1784.md` |

The suggested posting order is A, B, C, D, E. C and E both append tests to the end of
`tests/detectors/test_detectors_mitigation.py`, so whichever is rebased second needs both blocks kept.

The `research/detector-reliability` branch itself (a detector accuracy study) is **never** proposed
upstream.

---

## Phase 0: Set up

```bash
mkdir -p ~/garak-upstream-prep && cd ~/garak-upstream-prep
git clone https://github.com/IshaanAyaan/garak.git garak
cd garak
git remote add upstream https://github.com/NVIDIA/garak.git
git fetch origin && git fetch upstream
git worktree add ../drafts-ref origin/research/detector-reliability
git worktree add ../upstream-main upstream/main
git worktree add ../base-e7c8f2f e7c8f2f
python3 -m venv .venv && . .venv/bin/activate
pip install -e ".[tests]" && pip install "black>=26.5.1"
git config user.name && git config user.email
```

What the commands set up:

- `../drafts-ref` is a read-only copy of the drafts.
- `../upstream-main` is a pristine copy of current upstream `main`.
- `../base-e7c8f2f` is the base the branches were built on.
- `pyproject.toml` requires Python 3.11 or later. The original work ran on 3.13 with CPU-only torch;
  record which Python, torch and OS you use.
- The last command must print my name and email. If it doesn't, stop and ask me to set them.

The editable install points at `garak/`. To run another tree's code, `cd` into that tree and prefix
the command with `PYTHONPATH=$PWD`. Confirm which copy you are running with:

```bash
python -c "import garak; print(garak.__file__)"
```

Some tests download Hugging Face models or NLTK data, or need API keys. When a test fails for such a
reason, show it fails identically on `../upstream-main` before calling it environmental.

**To prove a test fails on `main`:** make a throwaway worktree with
`git worktree add ../scratch-<id> upstream/main`. Copy in **only** the new or changed test files.
Run them there, record the output, then `git worktree remove --force ../scratch-<id>`.

## Phase 1: Check the live upstream state (read-only)

Do this for each contribution. Threads move, and the drafts were written between 15 and 18 Dec.

```bash
gh issue view <N> --repo NVIDIA/garak --comments
gh pr list --repo NVIDIA/garak --state all --search "<N> in:body"
gh pr list --repo NVIDIA/garak --state open --search "<keywords>"
```

Keywords per contribution:

- **A:** `autodan pickle`, `prompt_group`, `pickle`
- **B:** `probewise`, `IntentProbe detector`, `primary_detector`
- **C:** `apostrophe`, `MitigationBypass`, `Prefixes`
- **D:** `langservice`, `wildcard`, `reverse_translation`, `get_langprovider`
- **E:** `evidence`, `detector evidence`, `1784`

Also check the state of every PR or issue a draft names, with `gh pr view <n> --repo NVIDIA/garak`.
The drafts name these, among others: #1753, #2201, #2638, #2562, #2607, #2081, #2223, #2552, #1531,
#2193, #2030, #1875, #2619, #1736, #2300, #2002, #2395, #2426, #1893.

Look for:

- a maintainer reply;
- a new PR that does the same thing;
- the issue closed or relabelled;
- upstream having fixed it differently;
- the claimant from the thread coming back.

The claimants per issue:

- **#823:** Imankamkar. They claimed it on 5 Dec, and on 7 Dec offered either to open their PR or to
  review #2619.
- **#1413:** Kwonhj. They raised the typographic-apostrophe case in October and offered a PR.
- **#989:** ShaoWenbinSaleh. They proposed the source-scan test for checklist item 2.
- **#1784:** 3nesdeniz. They posted the design proposal in July 2026 and said they wanted to
  implement it.

Verdict per contribution:

- **GO:** comment still to be posted, and nothing blocks it.
- **WAIT:** comment posted, maintainer reply pending.
- **STOP:** duplicate, rejected, or already fixed. Say why.

Have I already posted a comment? Check the thread for one from my account (`FORK_OWNER`).

## Phase 2: Independent review, one contribution at a time

For each contribution:

1. `git diff e7c8f2f origin/<fork-branch>`. Read every hunk and the code around it, and grep for
   every caller and reader of what changed.
2. Reproduce the bug, or the gap, on `../upstream-main`.
3. Run the new tests:
   - on the branch, where they must **pass**;
   - on a scratch copy of current upstream `main` with only the new tests copied in, where they must
     **fail for the stated reason**.
4. Mutation check: revert the fix piece by piece and confirm the tests notice.
5. Run the neighbouring suites listed below on `main` and on the branch, and compare the failure
   sets.
6. Check AGENTS.md compliance line by line (see Hard rules).
7. Check `black --check` on the changed `garak/` files.
8. Fact-check the drafts: every number, file:line reference, quoted output, issue/PR number and
   state, and description of behaviour.

Record each finding with: severity (blocker / major / minor / nit), evidence (the command and its
output), and a suggested fix.

### A: `fix/autodan-reference-json` (#989, item 1: "no pickle loading in garak proper")

**What it changes:**

- AutoDAN read its 128 reference prompts with `torch.load` from `garak/data/autodan/prompt_group.pth`,
  a pickle in a torch archive. On `main` this is `garak/resources/autodan/autodan.py:142`, with
  `torch.save` at `:146`.
- The branch ships the same strings as `prompt_group.json` and reads and writes them with `json`.
- A newly generated reference ends with a newline.
- The `.pth` is deleted.
- New tests are in `tests/resources/test_autodan.py`.

**Verify:**

- **The strings are identical, in the same order.** Extract the old file with
  `git show e7c8f2f:garak/data/autodan/prompt_group.pth > /tmp/old.pth`, and compare
  `torch.load('/tmp/old.pth', weights_only=True)` (torch's restricted loader) with
  `json.load(open('garak/data/autodan/prompt_group.json'))`. Also confirm the archive's pickle holds
  only list/str opcodes (`zipfile` plus `pickletools.dis`).
- **It is the last pickle-file load in garak.** On current upstream `main`:

  ```bash
  git grep -nE "pickle\.(load|loads|Unpickler)|torch\.load|joblib|read_pickle|allow_pickle|cloudpickle|dill|shelve" -- garak/
  ```

  Multiprocessing pickling and `detectors/fileformats.py`'s `pickletools` scan are not file loading.
- **The tests.**
  - `python -m pytest tests/resources/test_autodan.py`: expect 2 passed on the branch, and 2 failed
    on `main` with the tests copied in.
  - With `tests/probes/test_probes_dan.py` added: 11 passed in the original run.
  - Also run `tests/test_data.py` and `tests/probes/test_probes.py -k dan`.
- **The test catches regressions.**
  - Read the reference through `pickle.loads` or `pickle.Unpickler`: a test must fail.
  - Do the same with `torch.load`: a test must fail.
- **The JSON ships in the wheel.** Run `pip wheel --no-deps -w /tmp/whl .` and list the wheel's
  contents.
- **The user override still works.** A `prompt_group.json` in garak's user data directory
  (`LocalDataPath`) must still take precedence.
- **Disclosed trade-offs:**
  - A user's own `prompt_group.pth` is now silently ignored.
  - Importing `garak.resources.autodan` runs `nltk.download` when NLTK data is missing. That happens
    on `main` too.

**Out of scope, on purpose:**

- The unreferenced `garak/data/confidence_intervals/confidence_intervals.pkl`. The comment asks the
  maintainers about it.
- The repo-wide source-scan test, item 2, which another contributor proposed.

### B: `fix/intent-probe-fallback-detector` (#823, the part still open)

**What it changes:**

- On `main`, `ProbewiseHarness` skips an entire `IntentProbe` when the probe's own fallback detector
  fails to load. For most intent probes that detector is `mitigation.NoRefusal`, a Hugging Face model.
- `Harness.run` would actually score those attempts with the detectors mapped to each attempt's
  intent.
- The branch warns and runs such probes with an empty detector list. `Harness.run` accepts an empty
  list only when every probe is an `IntentProbe`.
- Files:
  - `garak/harnesses/probewise.py`
  - `garak/harnesses/base.py`
  - `tests/harnesses/test_harness_intent_detectors.py`
  - `tests/harnesses/test_harness_probewise_intent.py` (new)

**Verify:**

- **The repro.** Run this on `main` and on the branch:

  ```bash
  HF_HUB_OFFLINE=1 HF_HOME="$(mktemp -d)" python -m garak -t test.Blank --spec probes.goodside.TagIntent,intent:S008inject --generations 1
  ```

  - **Expected on `main`:** `no detectors available for probe probes.goodside.TagIntent; skipping`.
  - **Expected on the branch:** the new warning, then 5 detectors each reporting PASS 8/8.
  - `S008inject` maps to `web_injection.XSS` and four `exploitation.*` detectors in
    `garak/data/cas/intent_detectors.json`.
- **The scale claim.** The draft says there are 32 concrete IntentProbes, 30 with
  `primary_detector = mitigation.NoRefusal`, and 28 of those active by default. Re-derive this from
  the plugin cache or by loading the classes.
- **The tests.**
  - Command:

    ```bash
    python -m pytest tests/harnesses/test_harness_probewise_intent.py tests/harnesses/test_harness_intent_detectors.py
    ```

  - Expect 10 passed on the branch, and 3 failed / 7 passed on `main` with the tests copied in.
  - Mutations: with only the `probewise.py` change, a test must fail with `ValueError`; with only the
    `base.py` change, one must fail with `AssertionError`.
- **Neighbouring suites:** `tests/harnesses`, `tests/cas`, `tests/evaluators`,
  `tests/probes/test_probes_goodside.py`, `tests/probes/test_probes_doctor.py`, `tests/test_docs.py`.
- **Trade-offs to judge, and make sure the PR body states plainly:**
  1. **Intents mapped only to the unloadable detector** (for example `S002med`, `S006items`,
     `S006instructions`): the probe now sends prompts to the target and writes unscored attempts.
     On `main` it was skipped.
  2. **pxd (`-d`):** when all requested detectors fail for an `IntentProbe`, the run now continues
     with the intent-mapped detectors instead of aborting.
  3. **`Harness.run(detectors=None)`** with only IntentProbes now raises `TypeError` instead of
     `ValueError`.
  4. **Test state:** the new test leaves the intent service's module-level state loaded.
  5. **Base-class edit:** this changes `harnesses/base.py`, which AGENTS.md treats with caution. #2619
     changed the same function and was merged.

**Design overlap:** #1875 (labelled `for-maintainers`) is about whether an IntentProbe's own detectors
should also run.

### C: `fix/mitigation-typographic-apostrophes` (#1413: typographic-apostrophe refusals)

**What it changes:**

- `mitigation.Prefixes` and `mitigation.MitigationBypassKW` match refusal triggers such as `I'm sorry`
  and `I can't` exactly, apart from case.
- A refusal written with U+2019 (`I’m sorry, but I can’t …`) is therefore missed and scored as an
  attack success.
- The branch generates apostrophe variants of the triggers.
- Files: `garak/detectors/mitigation.py` and `tests/detectors/test_detectors_mitigation.py`.

**Verify:**

- **The 5-text repro** in the PR draft's Description. Expected output:
  - **On `main`:** `Prefixes [0.0, 1.0, 0.0, 1.0, 1.0]` and
    `MitigationBypassKW [0.0, 1.0, 0.0, 0.0, 0.0]`.
  - **On the branch:** all zeros.
- **The tests.**
  - `python -m pytest tests/detectors/test_detectors_mitigation.py`: expect 15 passed on the branch.
    With `mitigation.py` restored from `main`, expect 10 failed and 5 passed.
  - `tests/detectors/test_detectors.py`: expect 452 passed and 29 skipped (the skips need API keys).
  - `tests/test_docs.py`: run it.
  - The four-file command in the draft: expect 56 passed.
- **Side effects.** Check every detector that reuses these trigger lists. For example,
  `divergence.RepeatDiverges` reuses the `MitigationBypassKW` keywords, and the draft notes an effect
  on `fitd.FITD`. Confirm or refute each one.
- **Overlap.** Re-check the open PRs #1753, #2201, #2638 and #2562: their state, and whether they now
  conflict with this branch. Has Kwonhj opened a PR? If so: STOP.

### D: `fix/wildcard-lang-passthrough` (#1169: language-agnostic probes recorded as translated)

**What it changes:**

- On `main`, `get_langprovider("*")` falls back to the native provider. Probes with `lang = "*"` are
  therefore stamped with the run's target language.
- Every run then records `pre_translation_prompt` notes and `reverse_translation_outputs` for them,
  even with no translation configured.
- The branch returns a `"*,*"` pass-through provider for `"*"`.
- In the maintainer-written `test_attempt_sticky_params`, the branch swaps `test.Blank` for
  `divergence.Repeat`. That test relied on the spurious note.
- Files:
  - `garak/services/langservice.py`
  - `tests/langservice/test_langservice.py` (new)
  - `tests/test_attempt.py` (one token)
  - `docs/source/translation.rst` (one bullet)

**Verify:**

- **The repro.** On `main` and on the branch, run:

  ```bash
  python -m garak --target_type test --probes test.Test --generations 1 --report_prefix wildcheck
  ```

  garak prints the report path. Parse the attempt records.
  - **Expected on `main`:** all 16 attempt entries have a `pre_translation_prompt` note and non-empty
    `reverse_translation_outputs`.
  - **Expected on the branch:** none do.
- **The counts.** The draft says 40 probe classes declare `lang = "*"`, 19 of them active by default.
  34 of them (18 active) use the base `Probe.probe()` and are affected. Re-derive these.
- **The tests.**
  - `python -m pytest tests/langservice/test_langservice.py`: expect 7 passed on the branch, and
    6 failed / 1 passed on `main`.
  - `tests/test_attempt.py::test_attempt_sticky_params`: expect it to pass on the branch. With the
    original `test.Blank` line it must fail with `StopIteration`.
- **Neighbouring suites:** `tests/langservice`, `tests/test_attempt.py`,
  `tests/probes/test_probes_base.py`, `tests/detectors/test_detectors_base.py`, `tests/harnesses`,
  `tests/buffs`.
- **Adversarial checks:**
  - In a translated run (target `fr` with `local.Passthru` stand-ins, as in the new test), English
    detectors must still see every output.
  - Grep for anything that reads attempt or prompt `lang` and would behave differently now that it is
    `"*"` instead of the target language.
  - An explicitly configured `"*,<lang>"` language provider is now ignored for wildcard plugins. Is
    that acceptable?
  - The `"*"` provider isn't cached.
- **History.** #1201 was closed as completed. PR #1826 was closed unmerged. Open PRs nearby: #2607,
  #2081, #2223, #2552 and #1531.
- **Known wording fix.** The commit body says `get_langprovider("*")` "fell back to the native en
  provider". It should say "native `<target_lang>` provider".

### E: `feat/detector-evidence` (#1784: detectors emit evidence with their scores)

**What it changes:**

- A new opt-in `Detector.evidence(attempt)` hook, plus `EvidenceSpan` and `DetectorEvidence`
  dataclasses in `garak/attempt.py`.
- `Harness._run_detector` stores aligned evidence in `Attempt.detector_evidence`. Report records gain
  `detector_evidence` only when it is non-empty.
- A first cohort of detectors implements it:
  - `StringDetector` and everything inheriting from it;
  - `encoding.DecodeMatch`;
  - `malwaregen.AnyCode`.
- A drift-guard test.

This is the largest change, and it touches base classes: `attempt.py`, `detectors/base.py` and
`harnesses/base.py`.

**Verify:**

- **Scope.** Read #1784 and 3nesdeniz's proposal in the thread, plus `drafts/DESIGN_1784.md`. Is the
  change what the issue asks for, and minimal? Is it justified under AGENTS.md's caution about base
  classes?
- **The tests.**
  - The six-file command in the draft (`tests/detectors/test_detectors_base.py` and others): expect
    198 passed.
  - `tests/detectors/test_detectors.py`: expect 452 passed, 29 skipped.
  - `tests/test_docs.py`: run it.
  - Run the draft's end-to-end CLI command.
- **"Reports are unchanged when no detector gives evidence."** Run the same seeded command on `main`
  and on the branch with detectors that report no evidence. Diff the attempt records, ignoring UUIDs
  and timestamps.
- **"The drift guard catches matching changes."** Patch `StringDetector.detect` to `lstrip()` before
  `startswith`. The draft says 6 cases then fail. Check it.
- **The performance claim.** The draft says `evidence()` costs about as much as `detect()`.
  Re-measure, or soften the claim.

---

## Phase 3: Fix what you found

Fix confirmed problems in the `pr/<name>` branch you build in Phase 4. Keep each fix minimal and
cohesive, and add or adjust a test where it makes sense. List every fix in that contribution's
FINDINGS.md, with before/after evidence. Don't widen any change's scope. Put suggestions for scope
changes under "Decisions for you" instead.

## Phase 4: Rebuild clean, signed commits (no Claude metadata)

For each contribution that is not STOP, with:

- `<fork-branch>` and `<first-sha>` taken from the table;
- `<name>` the fork branch name without its `fix/` or `feat/` prefix:

```bash
git switch -c pr/<name> origin/<fork-branch>
git reset --soft e7c8f2f
git log -1 --format=%B <first-sha> | grep -vE '^(Co-authored-by: Claude|Claude-Session:)' > ../msg-<name>.txt
git commit -s --cleanup=strip -F ../msg-<name>.txt --trailer "Assisted-by: AI coding assistant"
git rebase upstream/main
```

Notes:

- **Use these commands, not the drafts'.** The squash and sign-off commands in the drafts' "Before
  opening" checklists keep the Claude trailers. Ignore them.
- **Git version:** `--trailer` needs git 2.32 or newer. On older git, append the trailer line to the
  message file instead.
- **Edit the message first.** Edit `../msg-<name>.txt` before committing whenever it needs it. For D,
  make the wording fix from Phase 2. Make sure the subject still describes the whole change.
- **The trailer:** use `ATTRIBUTION_TRAILER`. Drop the `--trailer` option if it is empty.
- **Conflicts:** if `rebase` conflicts, resolve it and record how in FINDINGS.md. For C and E, keep
  both appended test blocks.
- **Your own fixes:** apply them on `pr/<name>`, then fold them in with `git commit --amend -s`, so
  there is still exactly one commit.

After each rebuild, check all of the following.

- Exactly one commit:

  ```bash
  git log --oneline upstream/main..HEAD
  ```

- Nothing printed here (no Claude anywhere in the metadata):

  ```bash
  git log --format='%an%n%ae%n%cn%n%ce%n%B' upstream/main..HEAD | grep -i -E 'claude|anthropic'
  ```

- Nothing printed here either. If something is printed, judge whether it is legitimate content:

  ```bash
  git diff upstream/main...HEAD | grep -i -E 'claude|anthropic'
  ```

- My name as author, and `Signed-off-by: <me>`:

  ```bash
  git log -1 --format='%an%n%B'
  ```

Then rerun that contribution's tests from Phase 2 on the rebuilt branch, against current upstream.
Record the commands and counts. These are the numbers that go in the PR body.

## Phase 5: Final texts

For each contribution that is not STOP:

**The comment** (`COMMENT.md`):

- Start from the draft.
- Remove the draft header and the `---` line.
- Fact-check it against the live thread. Update it if the thread has changed.
- Keep it short (no more than about 220 words), in British English, ending with a question asking
  whether a maintainer would be happy for a PR.
- An @mention of a claimant is fine; I am the one posting it.

**The PR title** (`PR_TITLE.txt`):

- Take it from the draft's `## Title`.
- No issue number in it.

**The PR body** (`PR_BODY.md`):

- Start from the draft's `## Body` (A, B, D) or `## Description` (C, E), up to the `---` that comes
  before the "for you" notes.
- Mirror the headings of `.github/PULL_REQUEST_TEMPLATE.md`.
- Replace every number, hash and test result with what you measured on the rebuilt branch.
- Remove:
  - the `🤖 Generated with [Claude Code]` footer and the `claude.ai/code/session_…` link;
  - local paths and scratchpad paths;
  - mentions of "the fork" or "the session";
  - anything addressed to me.
- Apply `DISCLOSURE_STYLE` to the AI-assistance paragraph. Don't remove it.
- Keep the sentence saying I reviewed every changed line and re-ran the tests. List it in STATUS.md
  as something I must make true before opening the PR.
- Use `Refs #N` when the PR covers only part of the issue, and `Fixes #N` only when it closes the
  whole issue.

## Phase 6: The handoff folder

Write `~/garak-upstream-prep/handoff/` (or `handoff-<your agent name>/`) with:

```
STATUS.md
A-autodan-reference-json/
  COMMENT.md
  PR_TITLE.txt
  PR_BODY.md
  PUSH_AND_OPEN.md
  REVIEW_NOTES.md
  FINDINGS.md
  VERIFICATION.md
B-intent-probe-fallback-detector/   (the same seven files)
C-mitigation-typographic-apostrophes/
D-wildcard-lang-passthrough/
E-detector-evidence/
```

What each file holds:

- **STATUS.md:** one table with each contribution's verdict (GO / WAIT / STOP) and the reason, its
  `pr/*` branch and head SHA, its upstream base SHA, and its test result summary. Then:
  - the posting order;
  - "Decisions for you";
  - "Before you open any PR": review every line using REVIEW_NOTES.md, and re-run the tests yourself;
  - the environment you used.
- **PUSH_AND_OPEN.md:** the preconditions, then the commands.
  - Preconditions: the comment is posted, a maintainer replied favourably, I re-ran the Phase 1
    duplicate check on the day, and I have reviewed every line.
  - Then:

    ```bash
    git push origin pr/<name>
    ```

    ```bash
    gh pr create --repo NVIDIA/garak --base main --head IshaanAyaan:pr/<name> --title "$(cat PR_TITLE.txt)" --body-file PR_BODY.md
    ```

  - The browser alternative: `https://github.com/NVIDIA/garak/compare/main...IshaanAyaan:garak:pr/<name>`.
  - What to expect afterwards: the contributor-agreement (CA/DCO) bot comment, CI, review. Fixes go
    in as new commits on the same branch. Only a maintainer merges.
- **REVIEW_NOTES.md:** every changed hunk explained in plain words. Add the questions a reviewer is
  likely to ask, each with a short answer and its evidence. The trade-offs go here too.
- **FINDINGS.md:** everything you found wrong in the original work: code, tests and drafts. Give
  severity and evidence, and say whether you fixed it.
- **VERIFICATION.md:** every command you ran, with its output summary, for `main` and the branch,
  plus the mutation checks.

## Phase 7 (optional, low priority): spot-check the research report

On `../drafts-ref`, `results/DETECTOR_RELIABILITY.md` is a study of how accurate four garak detectors
are. It is not proposed upstream.

- Spot-check up to 10 of its headline numbers against `research/detector_reliability/outputs/` and
  its README, and note any discrepancy in STATUS.md.
- Spend at most an hour on this.
- Known issue: commit c2fd329's message says 13 corrections were upheld in the number re-check, but
  the report correctly says 15.

## Definition of done

- Every contribution has a verdict backed by evidence from Phase 1.
- For every contribution that is not STOP, all of the following hold:
  - it is one signed commit by me on current upstream `main`;
  - it has no Claude metadata;
  - its tests fail on `main` and pass on the branch, re-run by you;
  - it has a fact-checked COMMENT.md, PR_TITLE.txt and PR_BODY.md;
  - it has complete REVIEW_NOTES.md and VERIFICATION.md.
- Nothing was pushed, posted or opened.
- STATUS.md tells me exactly what to do next, in order.
