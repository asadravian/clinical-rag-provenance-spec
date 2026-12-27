# Synthetic contract evaluation (v1.1.0)

This evaluation uses a fictional corpus, authored response fixtures and deterministic checks. The published v1.0.0 archive is a separate snapshot.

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
same script against the v1.1.0 schema and reference validator with jsonschema 4.26.0.
The workflow runs the script on push, pull request and manual dispatch.

## Reference validator

From the repository root, run `python validate_provenance.py response.json trusted-corpus.json --min-entailment-score "$TRUSTED_SCORE_FLOOR"`. The Python entry point is `validate(response, documents, min_entailment_score)`, with result codes equivalent to the CLI for a valid configuration. Out-of-range or non-finite caller floors raise `ValueError` in Python and exit with code 2 on the CLI. The caller must make rejection or failure block delivery of the candidate output.

The corpus JSON is a mapping from stable document IDs to objects containing `text`, `doc_version`, `effective_date`, `section_path` and `doc_sha256`. Supply it from a trusted deployment source outside the model's control, with only active versions. The corpus pin is SHA-256 over the four metadata fields per document ID, serialized as ASCII-escaped JSON with sorted keys and compact separators. The cited document hash is SHA-256 of the exact UTF-8 text. The validator compares citations with that registry. The deployment supplies the active registry and a finite floor between 0 and 1 through trusted configuration. A response declaring a lower threshold is rejected with `threshold_policy`. Verified claims must clear both the trusted floor and their declared threshold or are rejected with `score`. Independent semantic verification is required before displaying claims.

Create runnable synthetic inputs in a temporary directory:

```sh
python - <<'PYTHON'
import json
import runpy
import tempfile
from pathlib import Path

fixture = runpy.run_path("tests/synthetic_benchmark.py")
directory = Path(tempfile.mkdtemp(prefix="provenance-demo-"))
(directory / "response.json").write_text(json.dumps(fixture["base"]()), encoding="utf-8")
(directory / "corpus.json").write_text(json.dumps(fixture["DOCS"]), encoding="utf-8")
print(directory)
PYTHON
```

Pass the two printed-directory paths to the CLI with `--min-entailment-score 0.8`, the synthetic fixture floor. Expect `{"accepted": true, "code": "accept"}`. Set `char_end` equal to `char_start` on a verified citation and rerun. Expect `offset_bounds` and exit code 1.

## Method

Draft 2020-12 schema validation runs first with format checking. The repository's explicit-offset timestamp profile excludes leap seconds. Offsets are zero-based Unicode code-point indices into the UTF-8-decoded text with an exclusive end. The validator compares the exact text as supplied, including whitespace, with no normalisation. The schema enforces all three strict policy flags and requires a numeric score for verified claims. Runtime checks enforce the caller floor, corpus pin, unique claim IDs and consistent counts. Document metadata, hashes, ordered bounds and exact quotes are checked on every citation present. The reference validator rejects integer-valued floats such as `14.0` with `offset_type` before slicing.

## Observed local results

| Group | Expected | Observed |
| --- | --- | --- |
| Expected acceptances | 7 accept | 7 accept |
| Invalid contract fixtures | 39 reject | 39 reject |
| Deeply nested JSON at the CLI | Exit 2, `invalid_input` | Exit 2, `invalid_input` |
| Outcome agreement | 47 | 47 |
| Semantic limitation probes | Reported separately | 4 accepted |
| One-character quote probe | Reported separately | Accepted |

These figures describe one deterministic synthetic suite, not model or clinical
performance. The suite contains no independent semantic labels, no external
validation and no runtime latency benchmark. A supplied score is not computed
by this harness. The optional leakage-rate field is self-reported and unverified. The schema checks only its numeric range and the fixture suite deliberately exercises a reported rate of 1. No real-world leakage or safety rate is claimed.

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
and must not be interpreted as verification. A one-character quote also passes the exact-span checks. Quote accuracy does not establish that the quote is sufficient evidence for the claim. Patient-facing use is out of scope.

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
