# Clinical RAG Grounding Failure Taxonomy (v1.0)

Companion reference for *Deterministic Provenance in Clinical RAG: Why Citation Spans Beat Vibes*.  
All examples below are **synthetic illustrative cases** designed for evaluation harnesses and red-teaming—not real patient records.

## Taxonomy Overview

| ID | Failure Mode | Primary Layer Affected | Fail-Closed Gate |
| :--- | :--- | :--- | :--- |
| **FT-01** | Chunk-Boundary Truncation | Ingestion / Chunking | Reject span if clause boundary cuts conditional logic |
| **FT-02** | Negation Inversion | Entailment Verifier | Block claim on polarity mismatch |
| **FT-03** | Population / Scope Conflation | Retrieval / Metadata Filter | Require matching cohort/indication tags |
| **FT-04** | Version Drift (Stale Guideline) | Corpus Registry | Reject citations where `doc_version` != active pin |
| **FT-05** | Post-Hoc Fabricated Citation | Generation / Post-Processing | Drop unverified offset; abstain if none remain |
| **FT-06** | Silent Exception Omission | Claim Decomposition | Flag compound clinical rules for review/abstention |

---

## Detailed Cases

### FT-01: Chunk-Boundary Truncation
* **Mechanism:** Fixed-size chunking splits a recommendation from its qualifying caveat, leaving the verifier to match against an incomplete passage.
* **Synthetic Before (Broken):** Indexed span ends at *"Initiate Agent X at 10 mg once daily."* The next chunk starts with *"...only if eGFR >= 45 mL/min/1.73m^2."*
* **Synthetic After (Contracted):** Segment with structure-aware boundaries; if a span lacks closing qualification metadata, mark `status: "abstained"` with `abstention_reason: "no_matching_span"`.

### FT-02: Negation Inversion
* **Mechanism:** Lexical or embedding overlap links a claim to a source passage discussing the opposite clinical action.
* **Synthetic Before (Broken):** Claim states *"Routine empiric antibiotic prophylaxis is indicated"* while citing a section titled *"Not recommended for routine prophylaxis."*
* **Synthetic After (Contracted):** Entailment gate checks polarity before emitting `verified`; mismatch forces `status: "blocked_for_review"`.

### FT-03: Population / Scope Conflation
* **Mechanism:** Multi-population guidelines (pediatric vs. adult, inpatient vs. outpatient, pregnant vs. general) are merged without cohort gating.
* **Synthetic Before (Broken):** Answer applies a pediatric weight-based ceiling to an adult outpatient query because both shared a drug heading.
* **Synthetic After (Contracted):** Require metadata scope alignment (`care_setting`, `age_cohort`) or abstain with `abstention_reason: "scope_mismatch"`.

### FT-04: Version Drift (Stale Guideline)
* **Mechanism:** Embeddings or cached answers retain superseded protocols after an updated clinical consensus is published.
* **Synthetic Before (Broken):** Response cites a 2023 dosing table while `corpus_version` reflects a 2026 revision.
* **Synthetic After (Contracted):** Enforce `allow_superseded_docs: false` and pin `doc_sha256` to the active registry snapshot.

### FT-05: Post-Hoc Fabricated Citation
* **Mechanism:** The generator invents plausible section numbers, DOIs, or character offsets to satisfy a prompt requesting inline citations.
* **Synthetic Before (Broken):** `char_start` / `char_end` point outside document bounds or `exact_quote` fails verbatim substring equality.
* **Synthetic After (Contracted):** Deterministic offset check fails; strip fabricated citation and transition to `abstained` (`"no_matching_span"`).

### FT-06: Silent Exception Omission
* **Mechanism:** A single summary sentence extracts a headline rule while dropping boxed warnings, contraindications, or lab-monitoring prerequisites.
* **Synthetic Before (Broken):** Summarizes a regimen as *"first-line safe"* without surfacing a mandatory renal/hepatic hold rule in the same paragraph.
* **Synthetic After (Contracted):** Decompose into atomic claims so safety-critical caveats are either explicitly verified or routed to human review.
