# Clinical RAG Provenance Spec

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25578766.svg)](https://doi.org/10.5281/zenodo.25578766) [![ORCID](https://img.shields.io/badge/ORCID-0009--0004--5660--429X-A6CE39?logo=orcid&logoColor=white)](https://orcid.org/0009-0004-5660-429X)

A specification and reference validator for span-level provenance in clinical Retrieval-Augmented Generation (RAG) systems. This branch contains the **v1.1.0 review draft**. The DOI identifies the published v1.0.0 archive.

## Citation

The archived version 1.0.0 is available on Zenodo. Please cite it as:

> Asadullah, M. (2026). *Clinical RAG Provenance Spec* (Version 1.0.0) [Computer software]. Zenodo. https://doi.org/10.5281/zenodo.25578766

## Repository Contents

- `provenance_schema.json` — JSON Schema (Draft 2020-12) contract requiring atomic claims, pinned corpus versions, and verifiable character spans (or explicit abstention metadata).
- `failure_taxonomy.md` — Catalog of six grounding failure modes (`FT-01` through `FT-06`) with synthetic before/after cases and fail-closed gates.
- `eval_checklist.md` — 10-point procurement, engineering, and clinical-safety audit checklist.
- `validate_provenance.py` — Python reference validator and CLI for deterministic provenance checks.
- `CITATION.cff` — Published v1.0.0 citation metadata for academic, policy, and engineering references.

## Quick Start

Install the pinned Python dependency and run the reference validator against a candidate response and a trusted registry of active source documents:

```sh
python -m pip install -r requirements-dev.txt
python validate_provenance.py response.json trusted-corpus.json
```

The validator returns one JSON result and exits with code 0 for structural and provenance acceptance, 1 for rejection or 2 for unreadable or invalid input. See the [input contract and reproducible examples](docs/EVALUATION.md#reference-validator).

Draft 2020-12 schema validation requires `fail_closed: true` and a numeric `entailment_score` for every `verified` claim. The reference validator checks the document and corpus pins, exact quote, ordered in-bounds offsets, claim counts and supplied score threshold. Apply independent semantic verification and abstain or block the response when any required gate fails before displaying a clinical claim.

### Migrating from v1.0.0

The v1.1.0 draft uses `schema_version: "1.1.0"` and a versioned schema identifier. Producers must provide the required policy and verified-claim score and revalidate against the active corpus. A version-field edit alone cannot establish conformance. The schema identifier names the intended release-tag location. The draft schema can be loaded from this checkout.

## Reproducible synthetic evaluation

```sh
python tests/synthetic_benchmark.py
```

The v1.1.0 draft matched **35/35 expected contract outcomes** (3 accepted valid fixtures and 32 rejected invalid fixtures). Four deliberately unsupported claims still pass the deterministic gates, including a reversed negation. The validator checks provenance and a supplied score without computing entailment. These results establish synthetic contract behaviour.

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
