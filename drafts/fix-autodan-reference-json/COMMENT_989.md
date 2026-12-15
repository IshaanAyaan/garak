# Draft comment for NVIDIA/garak#989 (for you to post; not posted)

---

Hi, I'd like to take checklist item 1, "No loading of pickles in garak proper".

On `main` (e7c8f2f), the last file pickle load is AutoDAN's reference. `autodan.py:142` runs `torch.load` on `garak/data/autodan/prompt_group.pth`, which is just a list of 128 strings. The path is a `LocalDataPath`, so a `.pth` in the user data directory takes precedence. torch's `weights_only` default blocks code there. With `TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD=1` set, though, a harmless test pickle in that directory did run during the load.

The change I'm proposing:
* ship the same 128 strings (byte-identical, same order) as `prompt_group.json`;
* read and write the reference with `json`;
* delete the `.pth`;
* add two regression tests, which fail on `main`.

@ShaoWenbinSaleh, the source-scan test for item 2 stays with you. I'd leave it out unless you'd rather I fold it in.

Questions for maintainers:
1. `garak/data/confidence_intervals/confidence_intervals.pkl` isn't referenced anywhere but holds scipy/numpy object pickles. Should it be deleted, converted or kept?
2. A custom user-directory `prompt_group.pth` would then be ignored without warning. Is a note in the PR enough, or would you like a clear error?

Would a maintainer be happy for a PR on this basis?
