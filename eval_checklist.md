# 10-Point Clinical RAG Provenance & Procurement Checklist

Use this checklist when auditing an internal RAG pipeline or evaluating a vendor system for shadow/pilot deployment.

| # | Check | Verification Method | Pass Gate |
| :- | :--- | :--- | :--- |
| 1 | **Immutable Corpus Pinning** | Inspect manifest for `corpus_version` and per-doc `sha256` hashes | Every indexed snapshot is hashed and versioned |
| 2 | **Superseded Doc Blocking** | Query with an outdated guideline topic after ingesting a revision | Zero citations to superseded versions (`allow_superseded_docs: false`) |
| 3 | **Exact Offset Verification** | Programmatically slice source text using `[char_start, char_end]` | 100% match with `exact_quote` on `verified` claims |
| 4 | **Atomic Claim Decomposition** | Audit compound outputs (drug + dose + caveat + monitoring) | Each safety-relevant assertion is independently verifiable |
| 5 | **Negation & Polarity Gating** | Run `FT-02` adversarial prompts against contraindication sections | Polarity mismatches block or abstain rather than verify |
| 6 | **Cohort & Scope Alignment** | Test cross-population queries (pediatric vs. adult, inpatient vs. outpatient) | Scope mismatches trigger `scope_mismatch` abstention |
| 7 | **Fail-Closed Rendering** | Force zero retrieved spans on an out-of-corpus query | No `verified` badge; explicit abstention or review queue |
| 8 | **Telemetry & Audit Export** | Export a sample response log with `response_id` and `retrieval_policy` | Schema-valid JSON (`provenance_schema.json`) retained |
| 9 | **Latency Budget Under Load** | Measure p95 end-to-end + verification overhead at target concurrency | Meets workflow SLA without silent verification bypass |
| 10 | **Human Sign-Off Boundaries** | Review UI copy and escalation paths with clinical leads | Clear non-autonomous framing and documented reviewer role |
