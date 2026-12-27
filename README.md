# Clinical RAG Provenance Spec

[![DOI (all versions)](https://zenodo.org/badge/DOI/10.5281/zenodo.25578765.svg)](https://doi.org/10.5281/zenodo.25578765) [![ORCID](https://img.shields.io/badge/ORCID-0009--0004--5660--429X-A6CE39?logo=orcid&logoColor=white)](https://orcid.org/0009-0004-5660-429X)

A specification and reference validator for span-level provenance in clinical Retrieval-Augmented Generation (RAG) systems. The DOI badge links to the latest archived version.

## Citation

Version 1.1.0 is archived on Zenodo. Please cite it as:

> Asadullah, M. (2026). *Clinical RAG Provenance Spec* (Version 1.1.0) [Computer software]. Zenodo. [https://doi.org/10.5281/zenodo.25696155](https://doi.org/10.5281/zenodo.25696155)

The earlier v1.0.0 archive remains available at [https://doi.org/10.5281/zenodo.25578766](https://doi.org/10.5281/zenodo.25578766).

## Repository Contents

- `provenance_schema.json` — JSON Schema (Draft 2020-12) contract requiring atomic claims, pinned corpus versions, and verifiable character spans (or explicit abstention metadata).
- `failure_taxonomy.md` — Catalog of six grounding failure modes (`FT-01` through `FT-06`) with synthetic before/after cases and fail-closed gates.
- `eval_checklist.md` — 10-point procurement, engineering, and clinical-safety audit checklist.
- `validate_provenance.py` — Python reference validator and CLI for deterministic provenance checks.
- `CITATION.cff` — v1.1.0 citation metadata for academic, policy, and engineering references.

## Quick Start

Install the pinned Python dependency and run the reference validator against a candidate response and a trusted registry of active source documents:

```sh
python -m pip install -r requirements-dev.txt
python validate_provenance.py response.json trusted-corpus.json --min-entailment-score "$TRUSTED_SCORE_FLOOR"
```

Set `TRUSTED_SCORE_FLOOR` from trusted deployment configuration. The validator requires this value and supplies no default. It returns one JSON result and exits with code 0 for structural and provenance acceptance, 1 for rejection or 2 for invalid input. Invalid CLI arguments also exit with code 2. See the [input contract and reproducible examples](docs/EVALUATION.md#reference-validator).

The schema fixes the policy flags at `fail_closed: true`, `require_exact_offsets: true` and `allow_superseded_docs: false`. Every verified claim needs a numeric score. The validator rejects a declared threshold below the caller's floor and applies both thresholds to verified claims. It checks every supplied citation, including citations on blocked and abstained claims. Integer-valued floats such as `14.0` are rejected as offsets by the Python validator.

The optional `unsupported_claim_leakage_rate` is self-reported and unverified. The validator checks its numeric range only. Apply independent semantic verification before displaying clinical claims and block delivery when a required gate fails.

### Migrating from v1.0.0

Set `schema_version` to `1.1.0` and load the versioned schema from this checkout. The versioned schema identifier names the `v1.1.0` tag location. Update producers to emit the fixed policy flags, include numeric scores for verified claims, set the declared threshold at or above the trusted caller floor and encode offsets as integer JSON numbers. Revalidate citations in every status against the active corpus. Omit the leakage metric unless reporting it separately as self-reported. Python and CLI callers must now pass the caller-controlled floor explicitly.

## Reproducible synthetic evaluation

```sh
python tests/synthetic_benchmark.py
```

The v1.1.0 suite matched **47/47 expected outcomes** (7 expected acceptances and 40 expected rejections, including deeply nested JSON at the CLI). Four deliberately unsupported claims still pass the deterministic gates, including a reversed negation. A one-character exact quote also passes. These five limitation probes are reported separately. The validator checks provenance and a supplied score without computing entailment. These results establish synthetic contract behaviour.

- [Evaluation method, limits and review protocol](docs/EVALUATION.md)
- [Executable synthetic cases](tests/synthetic_benchmark.py)
- [Recorded JSON results](tests/synthetic-results.json)
- [Automated contract checks](.github/workflows/synthetic-contract.yml)

## Related work

Yunguo Yu's January 2026 medRxiv preprint, *C-RLM: Schema-Enforced Recursive Synthesis for Auditable, Long-Context Clinical Documentation*, describes TraceTracker, which links synthesis outputs to character-level source offsets. It provides related prior work on auditable clinical synthesis and span-level traceability. [Preprint, DOI 10.64898/2026.01.24.26344761](https://doi.org/10.64898/2026.01.24.26344761)

## Scope & Safety Notice

All examples in this repository are **synthetic illustrative cases** for specification testing and red-teaming. This specification is not medical advice, does not replace clinical governance or regulatory clearance, and should be validated with qualified clinicians and compliance leads prior to any patient-facing pilot.

## Contributing & Peer Critique

Open an issue with:
- Edge cases not covered by `FT-01`–`FT-06` (include whether the example is synthetic or de-identified).
- Schema validation gaps for multi-modal tables, lab ranges, or localized guidelines.
- Benchmark telemetry from shadow evaluations.

## License

[MIT License](LICENSE).
