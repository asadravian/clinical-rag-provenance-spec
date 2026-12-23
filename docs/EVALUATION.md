# Synthetic contract evaluation (development branch, suite v0.1)

This companion evaluation targets the existing v1.0.0 specification; it is
not part of the archived Zenodo v1.0.0 release. It does not run an LLM,
retriever, medical knowledge base or real patient records. It is an
illustrative, strict fixture profile and not a production verifier.

## Reproduce

From the repository root, in a fresh Python environment (Python 3.12
recommended):

```sh
python -m pip install -r requirements-dev.txt
python tests/synthetic_benchmark.py
```

The script prints JSON and exits nonzero when an expected contract outcome
differs from actual behaviour. The checked-in
[results](../tests/synthetic-results.json) were generated locally using the
same script against the unchanged v1.0.0 schema with jsonschema 4.26.0.
The workflow runs the script on push, pull request and manual dispatch.

## Method

A fixed fictional source containing a Unicode character is used to construct
a SHA-256-pinned manifest. The response is mutated one field at a time (except
the explicit abstention, blocked and duplicate-claim fixtures). Draft 2020-12
schema validation runs before the fixture runtime gates. Date-time checking
uses a strict explicit-offset profile that excludes leap seconds. Offsets are
zero-based Unicode code-point indices into the exact UTF-8-decoded text,
with an exclusive end. No text normalisation is applied. The strict fixture
gates require the active pin, fail-closed policy, a supplied score meeting
the threshold, matching document metadata, bounds, exact quote and internally
consistent summary counts. These checks extend schema shape validation and
are illustrative; the schema does not itself enforce all of them.

## Observed local results

| Group | Expected | Observed |
| --- | --- | --- |
| Valid fixtures | 3 accept | 3 accept |
| Invalid contract fixtures | 27 reject | 27 reject |
| Contract outcome agreement | 30 | 30 |
| Semantic limitation probes | Not part of the pass metric | 4 accepted |

These figures describe one deterministic synthetic suite, not model or clinical
performance. The suite contains no independent semantic labels, no external
validation and no runtime latency benchmark. A supplied score is not computed
by this harness. The leakage-rate field is shape-validated only and has no
empirical meaning here. No real-world leakage or safety rate is claimed.

## Taxonomy coverage

| Failure mode | Current evidence | Next evaluation |
| --- | --- | --- |
| FT-01 truncation | Limitation probe accepted | Qualification-preserving retrieval fixture and independent label |
| FT-02 negation | Limitation probe accepted | Polarity/entailment evaluation with independent labels |
| FT-03 cohort/scope | Limitation probe accepted | Explicit scope labels and metadata gate |
| FT-04 version drift | Corpus pin, stale version and wrong hash rejected | Multiple actual source snapshots and invalidation tests |
| FT-05 fabricated spans | Unknown doc, invalid bounds, wrong exact quote and off-by-one rejected | Larger corpus including Unicode and alternate encodings |
| FT-06 exceptions | Limitation probe accepted | Atomic decomposition and exception completeness review |

The four semantic probes deliberately retain structurally valid provenance
while changing the claim text to unsupported text. Acceptance is a known gap
and must not be interpreted as verification. Patient-facing use is out of
scope.

## Proposed next-stage evaluation protocol (not executed)

Pre-register a case set before comparing systems. Include each taxonomy
category, a matched valid control and explicit abstention cases. Keep fixture
source text, reference labels, expected outcomes and scorer settings versioned.
Use synthetic or appropriately governed public materials, never patient records.
Have independent reviewers label claim support, exception completeness and
scope; record disagreements and adjudication. Compare a citation-only baseline
with exact-span and semantic-gated alternatives under the same corpus and
query conditions. Report counts and denominators for unsupported verified
claims, false blocks and abstentions separately, with latency and hardware
only if measured. Publish the fixture version and run configuration, not claims
of clinical effectiveness.

## Independent review request

Reviewers can open a GitHub issue identifying which version/commit they
examined, their relevant expertise, test method, reproducible observations,
limitations and recommended changes. Reviewers should disclose conflicts.
Do not submit confidential materials, personal health information or patient
records. A technical review is not clinical sign-off, regulatory clearance or
peer-reviewed publication. Record independent reviews only when actually
received; no endorsements are claimed.
