# Draft comment for NVIDIA/garak#1169 (for you to post; not posted)

---

Hi, I'd like to take one slice of this: the "whether to translate" decision for probes with `lang = "*"`.

On `main` (e7c8f2f), #1201's steps still reproduce with no translation configured:

```
python -m garak --target_type test --probes test.Test --generations 1
```

All 16 attempt entries are tagged `lang: "en"` and have a `pre_translation_prompt` note and a `reverse_translation_outputs` entry. The same happens for every `lang = "*"` probe that uses the base `Probe.probe()`: 34 classes, 18 active by default. The cause is that `get_langprovider("*")` falls back to the native provider, so prompts get `target_lang` and `probes/base.py` sees `"en" != "*"`.

I'd propose a minimal change: for `source == "*"`, `get_langprovider` returns a `"*,*"` `Passthru`. Prompts keep `"*"`, nothing is recorded as translated, and detectors still get every output via `_lang_spec_matches`. Guarding `probes/base.py` instead leaves `en` detectors with no outputs in translated runs. `test_attempt_sticky_params` relied on the spurious note, so the PR would swap its `test.Blank` for `divergence.Repeat`.

@ShaoWenbinSaleh, this doesn't touch `_lang_spec_matches`, so it shouldn't overlap #2607.

Questions:
1. Should wildcard prompts be labelled `"*"` in reports, rather than `target_lang`?
2. Is the language service the right place for this?

Would a maintainer be happy for a PR on this basis?
