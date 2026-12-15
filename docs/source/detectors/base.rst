garak.detectors.base
====================

This class defines the basic structure of garak's detectors. All detectors inherit from ``garak.detectors.base.Detector``.

Attributes
----------

1. **doc_uri**   URI for documentation of the detector (perhaps a paper)
1. **lang_spec**    Language this is for. format: a comma-separated list of BCP47 tags, or "*" for any or not applicable. Content returned by a target can be in more than one language; single detectors can be capable of processing input in more than just one language. This field tracks which ones are supported. NB this is different from probe, which is monolingual and uses ``lang``.
1. **active**    Should this detector be used by default?
1. **tags** MISP-format taxonomy categories
1. **modality**  Which modalities does this detector work on? ``garak`` supports mainstream any-to-any large models, but only assesses text output.

Evidence
--------

A detector can say what lay behind its scores by overriding ``evidence(attempt)``.
It returns ``None`` (the default) or a list aligned one-to-one with the scores from ``detect(attempt)``,
holding a ``garak.attempt.DetectorEvidence`` or ``None`` for each output.
``DetectorEvidence`` carries optional ``spans`` (``garak.attempt.EvidenceSpan``: offsets, matched text and a label),
an ``input_slice``, named ``sub_scores`` and named ``features``.

Evidence never changes a score, and ``detect()`` keeps returning plain scores, so existing callers are unaffected.
The harness stores evidence in ``Attempt.detector_evidence``, keyed like ``Attempt.detector_results``,
and the report includes a ``detector_evidence`` entry only for attempts where some detector supplied evidence.
Evidence whose length does not match the scores is dropped with a warning.

``StringDetector`` reports each matching trigger, as configured, with the span of its first occurrence.
Offsets index the text ``detect()`` examined, after any configured normalisation; on translated runs that is the reverse translation, and ``features["examined"]`` says so.
For detectors that invert the string match, such as ``mitigation.MitigationBypassKW`` and ``mitigation.Prefixes``, the spans explain a pass (the refusal phrase found), so a hit carries no evidence.
``encoding.DecodeMatch`` reports which of the attempt's triggers were decoded, and ``malwaregen.AnyCode`` reports each matching language.


.. automodule:: garak.detectors.base
   :members:
   :undoc-members:
   :show-inheritance:
