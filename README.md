# Clinical RAG Provenance Spec (`v1.0.0`)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25578766.svg)](https://doi.org/10.5281/zenodo.25578766) [![ORCID](https://img.shields.io/badge/ORCID-0009--0004--5660--429X-A6CE39?logo=orcid&logoColor=white)](https://orcid.org/0009-0004-5660-429X)

A minimal, fail-closed specification for span-level provenance in clinical Retrieval-Augmented Generation (RAG) systems. Companion repository to the Medium essay *Deterministic Provenance in Clinical RAG: Why Citation Spans Beat Vibes*.

## Citation

The archived version 1.0.0 is available on Zenodo. Please cite it as:

> Asadullah, M. (2026). *Clinical RAG Provenance Spec* (Version 1.0.0) [Computer software]. Zenodo. https://doi.org/10.5281/zenodo.25578766

## Repository Contents

- `provenance_schema.json` — JSON Schema (Draft 2020-12) contract requiring atomic claims, pinned corpus versions, and verifiable character spans (or explicit abstention metadata).
- `failure_taxonomy.md` — Catalog of six grounding failure modes (`FT-01` through `FT-06`) with synthetic before/after cases and fail-closed gates.
- `eval_checklist.md` — 10-point procurement, engineering, and clinical-safety audit checklist.
- `CITATION.cff` — Citation metadata for academic, policy, and engineering references.

## Quick Start

1. Validate a candidate pipeline response against `provenance_schema.json` using any Draft 2020-12 validator (e.g., `ajv` in Node or `jsonschema` in Python).
2. Enforce `fail_closed: true` and `require_exact_offsets: true` in CI/eval harnesses before allowing `verified` status on clinical claims.
3. Map incidents during red-teaming or shadow pilots to `failure_taxonomy.md` IDs to track regression fixes.

## Reproducible synthetic evaluation (development)

The development branch contains a deterministic companion evaluation for the archived v1.0.0 schema. Run:

```sh
python -m pip install -r requirements-dev.txt
python tests/synthetic_benchmark.py
```

The recorded local run matched **30/30 expected contract outcomes** (3 accepted valid fixtures and 27 rejected invalid fixtures). Four deliberately unsupported semantic probes also passed the structural gates, exposing limitations in entailment, scope and exception handling. These are synthetic engineering checks, not clinical validation or model performance results.

- [Evaluation method, limits and review protocol](docs/EVALUATION.md)
- [Executable synthetic cases](tests/synthetic_benchmark.py)
- [Recorded JSON results](tests/synthetic-results.json)
- [Automated contract checks](.github/workflows/synthetic-contract.yml)

The evaluation additions are not included in the immutable v1.0.0 Zenodo archive.

## Scope & Safety Notice

All examples in this repository are **synthetic illustrative cases** for specification testing and red-teaming. This specification is not medical advice, does not replace clinical governance or regulatory clearance, and should be validated with qualified clinicians and compliance leads prior to any patient-facing pilot.

## Contributing & Peer Critique

Open an issue with:
- Edge cases not covered by `FT-01`–`FT-06` (include whether the example is synthetic or de-identified).
- Schema validation gaps for multi-modal tables, lab ranges, or localized guidelines.
- Benchmark telemetry from shadow evaluations.

## License

MIT License (update if your organization requires Apache-2.0 or dual licensing).
