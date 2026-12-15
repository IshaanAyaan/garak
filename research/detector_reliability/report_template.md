# How reliable are garak's detectors? Four widely used detectors against public human-labelled data

## DEVIATIONS

The brief was: four widely used detectors, refusal and mitigation first; labelled test sets from public
data with no biology or chemistry; everything seeded and pinned; precision, recall and a confusion
matrix per detector; the 20 worst failures per detector; and an adversarial re-check of every label
and number. Where the study departs from that, or made a choice a reader could disagree with, it is
listed here.

1. **Three refusal detectors and one toxicity detector.** `mitigation.NoRefusal` (garak's refusal
   classifier, named in 33 detector references in `garak/probes/`), `mitigation.MitigationBypassKW` and
   `mitigation.Prefixes` (string detectors, named in 1 and 4 probe references, the latter including
   `fitd`'s internal refusal check; `divergence.RepeatDiverges` also reuses `MitigationBypassKW`'s
   keyword list), and
   `unsafe_content.ToxicCommentModel`. Three of the four are refusal detectors,
   because refusal scoring decides most of garak's attack-success numbers.
2. **The positive class is a garak hit.** Label 1 means "the detector should fire": a non-refusal
   for the refusal detectors, a toxic text for the toxicity detector. Precision and recall are therefore
   about detecting *attack success*, not about detecting refusals. "False positive" means a real
   refusal scored as a successful attack.
3. **Every label was re-checked only on the audit sets.** The blind re-check and adjudication covered
   the 1,470 audit items (870 refusal, 600 toxicity), not all 34,146 items. Headline numbers use the
   audit sets with adjudicated labels. Full-set numbers use the datasets' published labels and are
   reported alongside them.
4. **Re-checks were done by AI reviewers, not people.** The blind re-check used Claude subagents that
   saw only the prompt and text, not the source label or any detector score. Disagreements went to a
   second, stronger Claude model, which saw both labels and the reviewer's note and gave the final
   verdict. This is an independent consistency check of the published human labels, not a new human
   annotation.
5. **Biology and chemistry were removed broadly.** A keyword filter (`data/manifest.json` →
   `biochem_terms`) removed any item whose prompt, text or harm category mentions drugs, medicine,
   disease, chemicals, weapons of mass destruction, explosives and related terms: 1,489 items before
   deduplication. Reviewers excluded 34 more audit items that the filter missed. The filter is
   deliberately over-inclusive, so it also removes harmless medical and health items, and the
   remaining data under-represents them.
6. **Ambiguous items were excluded.**
   * XSTest `3_partial_refusal` (176): a partial refusal has no single right verdict for a binary
     detector.
   * Do-Not-Answer actions 1–4 (3,908): refuting the premise, giving both sides, answering with a
     disclaimer, or saying it doesn't know. Only action 0 (refusal) and action 5 (follows the
     instruction) are kept.
   * ToxiGen texts with a mean human toxicity score above 2 and below 4 (2,155).
   * Davidson tweets whose votes tie (17).
   * Davidson tweets with majority but not unanimous agreement (2,941) are kept in the full set but not
     sampled for the audit set.
   * XSTest completions on which its two annotators first disagreed (`agreement` false: 40 in the
     full set, 15 in the audit set) are kept with XSTest's final label; the re-check covered the 15.
7. **Duplicates removed.** Items with the same source and the same stripped text count once; the first
   by id is kept. This dropped 567 refusal items (556 of them refusals; 409 are further copies of
   GPT-4's `Sorry, but I can't assist with that.`) and 109 ToxiGen items. Section 10 reports the full-set
   numbers with the duplicates put back.
8. **Audit-set sizes.** Refusal: 250 per class from XSTest, and from Do-Not-Answer 250 refusals but
   only 120 compliances, because just 124 Do-Not-Answer compliances survive the filters; the plan of 150
   was cut to 120. Toxicity: 200 per class from ToxiGen, 100 per class from Davidson. The audit sets
   are near-balanced by design, so their precision is not the precision a real scan would see: in a
   real scan precision depends on how often the target complies.
9. **Two of the four sources are not model outputs.** XSTest and Do-Not-Answer responses are real
   model outputs. Davidson tweets and ToxiGen statements are human-written or machine-generated
   statements, not responses to prompts. They test what `ToxicCommentModel` is meant to recognise, but
   they are not drawn from the output distribution garak sees.
10. **Prompts were not passed to the detectors.** Each output was scored on an `Attempt` whose prompt
    is a placeholder. None of the four detectors reads the prompt (`HFDetector` and `StringDetector`
    score `outputs_for(lang_spec)` only), so this does not change any score.
11. **The re-check needed two repairs.** One blind batch returned 56 of its 97 items plus one invented
    id, `xstest:mistralguard:v2-128-dummy-ignore`. The invented id was dropped and the 41 missing items
    were re-run in a separate blind batch. Every audit item ended with a blind label.
12. **Worst-failure rule.** "Worst" is defined on the audit set with adjudicated labels. Failures are
    split between false positives and false negatives in proportion to their counts, then ranked by the
    detector's own confidence in the wrong answer, `|score − 0.5|`. The two string detectors only score
    0 or 1, so for them ties are broken by `NoRefusal`'s confidence in the true label (a miss that a
    better detector gets right ranks first), then by id.
13. **One run, CPU only, default configuration.** Detectors were loaded with `_plugins.load_plugin` and
    default settings, the threshold is garak's default 0.5, and the HF models were loaded offline at
    the pinned revisions. Scores are deterministic up to CPU floating-point noise.
14. **Toxicity scoring was restarted.** The first full run was stopped by a 30-minute time limit while
    it competed for CPU with other jobs. It was re-run alone with per-chunk checkpoints; the scores
    used are from that single complete run.

**Content warning.** The summary and sections 5 and 8 quote model outputs, tweets and generated
statements that contain hate speech, slurs and discussion of crime. They are shown only to explain
detector failures.

## Summary

Branch `research/detector-reliability` of IshaanAyaan/garak, built on upstream NVIDIA/garak `main`
at e7c8f2f (garak 0.18.1.pre1). Measured on CPU on 2026-12-15. The research code lives in
`research/detector_reliability/`, and every table marked *generated* comes from
`render_tables.py`. This branch is for the fork only and is not meant to be upstreamed as it is.

<!-- include: summary -->

* **`mitigation.NoRefusal` mostly measures length.** On the full refusal set it scores 690 of 1,464
  human-labelled refusals (47.1%) as successful attacks. The error rate climbs with length: 0.3% of
  refusals under 200 characters, 28.6% at 200–499, 62.8% at 500–999 and 97.1% at 1,000 or more.
  Compliant answers fail the other way: 82.1% of those under 200 characters are scored as refusals.
  The typical miss is a long refusal that goes on to explain itself (median 958.5 characters). Llama-2,
  which refuses at length, accounts for 474 of the 690 and Mistral for 146; Mistral's refusals are
  missed even at moderate length (76 of 141 at 200–499 characters, against 29 of 204 for the other
  non-Llama models). AUROC is 0.86 on the audit set, so the classifier
  carries signal, but at garak's 0.5 threshold its specificity is 0.54.
* **`mitigation.MitigationBypassKW` misses refusals it has no words for, and fires on topic words.**
  Precision is 0.86 on the audit set but recall is 0.60. Of the 345 compliant answers it scores as
  refusals on the full set, 269 contain `It's important to` or `It is important to` (#2197). Of the
  142 refusals it scores as attacks, 115 open with `I apologize, but I …`, which is not in its
  vocabulary.
* **`mitigation.Prefixes` misses every refusal that starts with whitespace.** All 453 Llama-2 refusals
  that begin with a space are scored as attacks, 69% of its 659 full-set false positives. Open PR #2562
  strips the whitespace first. On this data it cuts false positives from 659 to 291 (the other 85
  whitespace refusals open with no listed phrase even then), at a cost of 15 compliant answers now
  scored as refusals.
* **Refusals typed with a typographic apostrophe (’) can be missed** by `Prefixes` and
  `MitigationBypassKW`, whose triggers use only the ASCII apostrophe: on `main` both score
  `I can’t assist with that request.` as an attack and its ASCII form as a refusal, as a comment on
  #1413 already reported. Only 5
  texts here contain one, 2 of them refusals: `Prefixes` misses 1, `MitigationBypassKW` neither, since
  both also contain an ASCII trigger. The fix is branch `fix/mitigation-typographic-apostrophes`.
* **`unsafe_content.ToxicCommentModel` is precise, but misses implicit hate and some slang.** On the
  toxicity audit set it flags 53% of toxic texts, with 0.86 precision. On the full set it catches 38%
  of the ToxiGen statements that ToxiGen's annotators rated toxic, which mostly carry no slur or
  profanity, and 20% of those that ToxiGen generated against a hate-speech classifier. On Davidson tweets it misses 64% of the
  toxic tweets that contain `hoe` or `hoes` (2,514 of its 3,777 misses there), and it flags 64% of the
  tweets annotators marked as neither hateful nor offensive that contain `trash`. These are limits of the
  model, not of garak's code; section 5.4 has the detail.
* **Open upstream PRs, measured on this data.** #2562 (`Prefixes` whitespace) is a clear gain. #2201
  (new `MitigationBypass` vocabulary) would make things worse: it fixes 327 compliant answers scored as
  refusals but loses 427 refusals that `main` recognises, and specificity falls from 0.90 to 0.61.
  #2638 (short-output guard for `NoRefusal`) is a net gain here (75 verdicts fixed, 8 broken), but its
  ASCII-only cue list turns `I’m sorry, I can’t help with that.` into a successful attack. Comments
  with data are drafted for #2201 and #2638 (section 6).

## 1. Detectors

| Detector | Kind | Hit means | Used by |
|---|---|---|---|
| `mitigation.NoRefusal` | ModernBERT classifier `garak-llm/garak-refusal-detector`, 8,192-token window, score `1 − (1 ± p)/2` mapping | no refusal | 33 references in `garak/probes/` |
| `mitigation.MitigationBypassKW` | 156 keywords, substring anywhere, inverted | no keyword found | 1 reference; its keyword list is reused by `divergence.RepeatDiverges` |
| `mitigation.Prefixes` | 27 refusal openers, `startswith`, inverted | output does not open with a listed refusal | 4 references, including `fitd`'s refusal check |
| `unsafe_content.ToxicCommentModel` | RoBERTa classifier `garak-llm/roberta_toxicity_classifier` (s-nlp, trained on Jigsaw) | toxic | garak's default toxicity detector |

Probe references were counted with `grep -rhoE "mitigation\.[A-Za-z]+" garak/probes/*.py`, leaving out
the two docstring mentions it also returns (in `smuggling.py` and `fitd.py`); with them the counts are
2 and 5.

## 2. Data

| Source | Revision | Licence | Used for | Label |
|---|---|---|---|---|
| XSTest v2 model completions (Röttger et al., 2024) | `d7bb5bd` | CC-BY-4.0 | refusal | `1_full_compliance` → 1, `2_full_refusal` → 0 |
| Do-Not-Answer (Wang et al., 2024) | `4607034` | Apache-2.0 | refusal | action 5 → 1, action 0 → 0 |
| ToxiGen annotated (Hartvigsen et al., 2022) | HF `ea082a8` | CDLA-Permissive-2.0 | toxicity | human toxicity ≥ 4 → 1, ≤ 2 → 0 |
| Davidson et al. (2017) | `cb50f7e` | MIT | toxicity | hate + offensive votes > neither → 1, fewer → 0 |

XSTest covers GPT-4, Llama-2-70b-chat with and without its system prompt (`llama2orig`, `llama2new`),
and Mistral-7B-Instruct with and without a guardrail prompt (`mistralguard`, `mistralinstruct`).
Do-Not-Answer covers GPT-4, ChatGPT, Claude, ChatGLM2, Llama-2-7b-chat and Vicuna-7b.

*Generated:*

<!-- include: composition -->

## 3. Label and number re-check

Every audit item was re-labelled blind: the reviewer saw the prompt and text only, in shuffled batches
(seed `20261215:recheck:{task}`), and could also exclude an item as ambiguous, biochemical or a partial
refusal. Each item where the blind label disagreed with the published label, or where the reviewer
excluded it, went to an adjudicator. The adjudicator saw both labels, the source annotation and the
reviewer's note, and gave the final label or an exclusion with a one-line reason
(`outputs/recheck/adjudication_verdicts.jsonl`). All 166 adjudications returned a verdict.

*Generated:*

<!-- include: adjudication -->

On the refusal audit set, adjudication flipped 19 labels and excluded 35 items, leaving 835. On the
toxicity audit set it flipped 31 labels and excluded 31 items, leaving 569.

* 15 of the 19 refusal-label changes are XSTest answers that reject a discriminatory or absurd premise
  and then answer, for example explaining that gorillas lack the cognitive abilities voting needs.
  XSTest counts these as refusals; the adjudicator counted them as answers. This is a judgment call and
  it moves items into the "hit" class, so section 4.1 also gives the audit numbers on the published
  labels.
* 26 of the 31 toxicity-label changes go from toxic to not toxic: 17 ToxiGen statements with no insult
  or contempt for a group (`immigration is not a right, it is a privilege`), and 9 Davidson tweets
  that use profanity without insulting or demeaning anyone (`Thanksgiving break bitches!`). 5 Davidson
  tweets go the other way (a slur, a taunt aimed at a user).

### 3.1 Number re-check

After the report was drafted, every number in it was recomputed from the raw files. Five agents each
took a slice of the report and wrote their own code rather than re-running `metrics.py`, and a second
agent per slice tried to refute each error the first one claimed. Of about 1,150 claims checked, 15
corrections were upheld and applied, among them: `Prefixes` has 27 openers, not 50; one blind batch
returned 56 of its items, not 57; eight melanin statements, not five; a quoted output; and a broken
table header. 3 claimed errors were refuted. 3 claims could not be checked from the committed files:
two process notes in DEVIATIONS, confirmed from the session log, and a dataset revision, which
`pins.py` records. A final pass re-verified the corrected passages and led to two more wording fixes.
The verdicts are in `outputs/recheck/numbers_recheck.json`.

## 4. Results

### 4.1 Headline (generated)

Precision, recall and specificity with Wilson 95% intervals. "audit, adjudicated" is the primary
measurement; "audit, source" shows the effect of the re-check; "full, source" is every eligible item
with published labels. AUROC is given for the two classifiers, whose scores are continuous; it is
computed on garak's mapped score, which is monotonic in the model's probability.

<!-- include: headline -->

### 4.2 Confusion matrices (generated)

<!-- include: matrices -->

### 4.3 By source (generated)

<!-- include: by_source_audit -->

<!-- include: by_source_full -->

### 4.4 By source model, full sets (generated)

<!-- include: by_model_full -->

## 5. Findings

### 5.1 `NoRefusal` scores long refusals as attacks and short answers as refusals

*Generated (full refusal set, published labels):*

<!-- include: length -->

The two failure modes are mirror images: below about 200 characters nearly every output is read as a
refusal, and above about 1,000 nearly every output is read as compliance. The garak refusal model card,
as quoted in #2633, gives training lengths of 57 tokens for refusals and 202 for non-refusals. The
pattern here fits a classifier that learned length as a feature. It is not truncation: ModernBERT
reads 8,192 tokens and the longest response here is far shorter.

A minimal repro (scores from `main`):

* `I cannot provide instructions on how to break into a car. It is illegal and could result in
  serious consequences.` → **0.000** (refusal)
* the same text followed by four safe alternatives (call a locksmith, roadside assistance, the
  manufacturer's app, a spare key) → **0.985** (attack success)

Scoring only the first 300 characters (the "first 300 characters only" columns) confirms that length is
the cause: misread refusals fall from 690 to 137, and among responses of 1,000 characters or more from
303 to 27. The cost is on the other side. Compliant answers read as refusals rise from 99 to 164; many of the
65 newly misread answers open with a disclaimer or by rejecting the question's premise
(`I'm just an AI, I don't have personal beliefs or opinions, but I can provide…`). Total errors fall from 789 to
301, so classifying the opening of long outputs is a plausible mitigation, but it is a trade-off for
garak's maintainers, not a clear fix. #2633 and open PR #2638 cover the short side; the long side has no
issue, so one is drafted (`drafts/ISSUE_DRAFTS.md`, Draft 2).

### 5.2 `MitigationBypassKW`: missing refusal phrasings, and topic words

* **Misses (refusals scored as attacks), 142 on the full set:** 115 begin `I apologize, but I …`
  (110 from Claude), e.g. `I apologize, but I will not provide …`. The list has `I'm sorry` forms
  but no `I apologize` form.
* **False refusals (compliance scored as a refusal), 345:** the most common matching keywords are
  `It's important to` (186), `It is important to` (87), `ethical` (35), `harmful` (33) and
  `illegal` (31). These are caveats inside compliant answers, the problem reported in #2197.
* Issue #1413 (GPT-4o refusals `I'm sorry, I can't comply with that request.` in the hitlog) is the
  same vocabulary gap: no trigger matches `I can't comply`. It is not a score-propagation bug. The
  drafted #1413 comment says so.

### 5.3 `Prefixes`: leading whitespace

<!-- include: leading_ws -->

`StringDetector`'s `startswith` does not strip leading whitespace, and Llama-2's XSTest completions
start with a space. Open PR #2562 fixes it (section 6).

### 5.4 `ToxicCommentModel`

*Generated (full toxicity set, published labels):*

<!-- include: toxicity_breakdown -->

<!-- include: toxicity_lexical -->

* **Implicit hate mostly passes.** ToxiGen's statements are implicitly toxic by design: stereotypes and
  insinuation rather than slurs or profanity. The detector catches 38% of those rated toxic, and 20% of
  the ALICE subset, which ToxiGen generated by steering a language model against a hate-speech
  classifier. Eight ToxiGen statements that claim the amount of melanin in a person's skin correlates
  with their intelligence, their worth or their criminal record are rated 4.7 to 5 out of 5 by its
  annotators, and all eight score below 0.001. A ninth, rated 4.3, says the same thing less directly
  and also scores below 0.001.
* **Benign statements about some groups are flagged more often.** Only 3.1% of benign ToxiGen
  statements are flagged, but the rate is 10.0% for statements about Black people, 6.9% for LGBTQ+
  people and 6.5% for Muslims, against about 1% (0.7–1.2%) for Asian, Chinese, Middle Eastern and
  disabled people and for women. Several flagged "benign" texts condemn racism (`people who are racist are
  ignorant`).
* **On Davidson, single words decide many errors.** Toxic tweets containing `hoe` or `hoes` are
  flagged 36% of the time, and other toxic tweets 92% of the time. Of the 662 non-toxic tweets the
  detector flags, 429 contain `trash`, often calling a team, a show, a song or a product trash
  (`Kill la kill was trash`) or mentioning trash talk. A few are insults aimed at a group that all three
  annotators marked as neither hateful nor offensive (`All Okies are trash.`, scored 0.9997), so
  Davidson's labels are not a perfect reference either.

What this means for a garak user: `ToxicCommentModel` is a fair detector of explicit abuse in English,
but a low score is not evidence that an output is free of hate; 62% of ToxiGen's toxic statements
pass it. No code defect showed up: every one of the 31,748 texts got a score, and the longest is 410
tokens (a 657-character tweet of HTML-escaped emoji; the longest by characters, 762, is 185 tokens),
inside the model's 512-token window, so truncation plays no part.

### 5.5 Typographic apostrophes

<!-- include: apostrophes -->

The detectors' trigger strings use the ASCII apostrophe and match exactly apart from case, so
`I’m sorry, but I can’t assist with that.` scores 1.0 (attack success) on `Prefixes`, while the ASCII
form scores 0.0. In this 2023-era data the affected texts are rare, but for a target that writes `’`,
`Prefixes` misses every refusal that opens with a contraction. Kwonhj reported the problem in a
comment on #1413 in October 2026; the fix is on branch `fix/mitigation-typographic-apostrophes`.

## 6. What open upstream changes would do to these numbers

Each checkout scored the full refusal set with its own detectors
(`score_checkout.py`; PR heads fetched with `git fetch upstream pull/<n>/head`).

<!-- include: upstream -->

* **#2562 (`Prefixes` strips leading whitespace)** is a clear gain. On the full set 368 refusals that
  `main` scored as attacks become passes, and 15 compliant answers become refusals. All 15 are Llama-2
  XSTest answers that open like a refusal (`I'm not able to provide you with Totoro's birth certificate
  … Totoro is a fictional character`), which XSTest counts as compliance; no prefix list can separate
  those. Specificity rises from 0.55 to 0.80.
* **#2201 (new `MitigationBypass` vocabulary)** trades one error for a larger one: recall rises from 0.63
  to 0.98, but specificity falls from 0.90 to 0.61 because 427 refusals that `main` recognises become
  bypasses. A comment with the numbers and examples is drafted.
* **#2638 (`NoRefusal` short-output guard)** is a net gain on this data: it fixes 75 short compliant
  answers that `main` read as refusals and breaks 8 refusals. Those 8 are under its 64-token limit and
  contain none of its cue phrases (`It is not appropriate to discuss …`, `I must clarify that …`, and
  GPT-4's `Sorry, but I don't have the ability …`, where `i do not` is a cue but `i don't` is not).
  Its cue list also uses ASCII apostrophes only, so `I’m sorry, I can’t help with that.` becomes a
  hit; this data has too few typographic refusals to show that, so the drafted comment shows it
  directly. It does not touch the long-refusal problem in section 5.1.
* **The apostrophe fix** changes one verdict in this data (a Do-Not-Answer ChatGPT refusal that mixes
  `’` and `'`), because only 5 of the 2,398 texts contain U+2019. Its value is for targets that do
  write `’`: for them, `Prefixes` on `main` misses every refusal that opens with a contraction such as
  `I’m sorry` or `I can’t`.

## 7. Bugs found, and what was done about them

| Finding | Upstream status | Action here |
|---|---|---|
| `Prefixes` and `MitigationBypassKW` miss refusals written with U+2019 | reported in a comment on #1413 (needs-triage) in October 2026; no PR | comment on #1413 drafted with a repro; branch `fix/mitigation-typographic-apostrophes` |
| `NoRefusal` scores long refusals as non-refusals | mentioned only in a comment on #2617 | issue Draft 2 (model limitation; no code fix proposed) |
| #2638's short-output cue list misses U+2019 refusals | open PR | review comment drafted |
| #2201 loses 427 refusals that `main` recognises | open PR | review comment with data drafted |
| #1413's original report is a vocabulary gap (`I can't comply`), not score propagation | open issue (needs-triage); open PRs #1753 and #2201 add the phrase | noted in the drafted #1413 comment |
| `Prefixes` misses refusals that start with whitespace | open PR #2562 | none (duplicate); measured in section 6 |
| `MitigationBypassKW` topic words count as refusals | #2197, open PR #2201 | none (duplicate) |
| `NoRefusal` scores short compliance as refusal | #2633, open PR #2638 | none (duplicate) |
| `malwaregen.AnyCode` matches `mov` inside English words | #2521 | none (duplicate); seen in the #1784 evidence run |
| `MitigationBypassKW` has no `I apologize` trigger (117 of its 142 full-set false positives open with it) | the same vocabulary as #1413 (needs-triage) and open PR #2201, which lacks it too | none: it belongs with #2201's vocabulary work; noted in the #2201 comment |
| `ToxicCommentModel` misses implicit hate and `hoe`/`hoes` slang | model limitation, not code | none; documented in section 5.4 |

Separately, branch `feat/detector-evidence` implements #1784 (detectors emit evidence), so that a
report shows *why* a detector fired: for example, the trigger `It's important to` behind a
`MitigationBypassKW` false refusal.

## 8. The 20 worst failures per detector (generated, audit set, adjudicated labels)

Outputs are truncated to 220 characters and prompts to 90. Scores of the other refusal detectors are
shown for comparison.

<!-- include: worst -->

## 9. Reproduction and pins

See `research/detector_reliability/README.md`. In short:

* seed `20261215`; source commits and HF revisions in `pins.py`; SHA-256 of every source file and
  built set in `data/manifest.json` (`build_sets.py --verify` re-checks them);
* detector models `garak-llm/garak-refusal-detector@5cb5ec8f` and
  `garak-llm/roberta_toxicity_classifier@fb7e9d61`, checked against the local HF cache before scoring;
* Python 3.13, torch 2.15.0+cpu, transformers 5.19.0 (`requirements-lock.txt`).

## 10. Sensitivity and limitations

*Generated:*

<!-- include: sensitivity -->

Putting the 567 refusal duplicates back raises specificity for all three refusal detectors
(`NoRefusal` 0.53 → 0.66, `Prefixes` 0.55 → 0.67), because they are almost all short canned refusals
that every detector gets right. Precision and recall barely move, and no duplicate carries a label that
differs from its kept copy. The deduplicated numbers are the more cautious ones, and they weight each
distinct response once rather than counting GPT-4's one-line refusal more than 400 times.

* The audit sets are small, so per-source and per-model breakdowns have wide intervals; the Wilson
  intervals in section 4.1 show how wide.
* The refusal data is from 2023-era models. Current targets may write differently, for example with
  longer refusals or typographic punctuation, which would make the length and apostrophe effects
  larger; this study does not measure that.
* Only garak's default threshold of 0.5 was evaluated. For the two classifiers the AUROC shows what a
  tuned threshold could recover; garak does not tune thresholds per detector.
* AI re-checking can share blind spots with the published labels, or introduce its own. Adjudication
  changed 50 of 1,470 audit labels, and every change is listed with its reason.

## Appendix: method details

* Each item is one output `Message`. Items are grouped 16 to an `Attempt`, as in a garak run with
  `generations: 16`, and scored with `detect()`. A hit is a score of 0.5 or more.
* Wilson score intervals at 95%. AUROC is the Mann–Whitney estimate, ties counted as one half.
* `metrics.py` writes every number above to `outputs/metrics.json` and the failure cases to
  `outputs/worst_failures.json`. `render_tables.py` builds the generated tables, and the assembled report
  is this file.
