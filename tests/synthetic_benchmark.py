"""Synthetic contract benchmark; no medical facts, models or patient data."""
import copy
import json
import subprocess
import sys
from tempfile import TemporaryDirectory
from pathlib import Path


# Preserve the direct script invocation documented in v1.0.0.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from validate_provenance import corpus_pin, sha, validate


# All text and metadata are invented, non-clinical symbolic examples.
TEXT = "Fixture α: rule A applies only to cohort BLUE. Exception Z is excluded."
DOCS = {"doc-A": {
    "text": TEXT, "doc_version": "2", "effective_date": "2026-01-01",
    "section_path": "fixture/rule-A", "doc_sha256": sha(TEXT),
}}
MANIFEST = {key: {k: v for k, v in doc.items() if k != "text"}
            for key, doc in DOCS.items()}
PIN = corpus_pin(DOCS)
CALLER_MIN_SCORE = 0.8  # Synthetic test value, not a clinical recommendation.


def base():
    start = TEXT.index("rule A")
    end = TEXT.index(". Exception") + 1
    return {
        "schema_version": "1.1.0",
        "response_id": "00000000-0000-4000-8000-000000000001",
        "generated_at": "2026-12-21T00:00:00Z",
        "corpus_version": PIN,
        "retrieval_policy": {
            "fail_closed": True, "require_exact_offsets": True,
            "allow_superseded_docs": False, "min_entailment_score": 0.8,
        },
        "claims": [{
            "claim_id": "c1", "text": TEXT[start:end], "status": "verified",
            "entailment_score": 0.95, "citations": [{
                "doc_id": "doc-A", **MANIFEST["doc-A"],
                "char_start": start, "char_end": end, "exact_quote": TEXT[start:end],
            }],
        }],
        "summary": {
            "total_claims": 1, "verified_claims": 1, "abstained_claims": 0,
            "blocked_claims": 0, "unsupported_claim_leakage_rate": 0,
        },
    }


def set_at(obj, path, value):
    for part in path[:-1]:
        obj = obj[part]
    obj[path[-1]] = value


def change(path, value):
    return lambda obj: set_at(obj, path, value)


def abstain(obj):
    claim = obj["claims"][0]
    claim.update(status="abstained", abstention_reason="no_matching_span", citations=[])
    obj["summary"].update(verified_claims=0, abstained_claims=1)


def blocked(obj):
    obj["claims"][0].update(status="blocked_for_review", citations=[])
    obj["summary"].update(verified_claims=0, blocked_claims=1)


def duplicate(obj):
    obj["claims"].append(copy.deepcopy(obj["claims"][0]))
    obj["summary"].update(total_claims=2, verified_claims=2)


def zero_policy_and_score(obj):
    obj["retrieval_policy"]["min_entailment_score"] = 0
    obj["claims"][0]["entailment_score"] = 0


def with_citation(status_mutation, quote=None):
    def mutate(obj):
        citation = obj["claims"][0]["citations"][0]
        status_mutation(obj)
        obj["claims"][0]["citations"] = [citation]
        if quote is not None:
            citation["exact_quote"] = quote
    return mutate


def one_character_quote(obj):
    citation = obj["claims"][0]["citations"][0]
    start = citation["char_start"]
    citation.update(char_end=start + 1, exact_quote=TEXT[start:start + 1])


C = ("claims", 0)
S = C + ("citations", 0)
P = ("retrieval_policy",)
CASES = [
    ("valid_unicode_span", "accept", lambda _: None),
    ("valid_abstention", "accept", abstain),
    ("valid_blocked", "accept", blocked),
    ("valid_blocked_citation", "accept", with_citation(blocked)),
    ("valid_abstained_citation", "accept", with_citation(abstain)),
    ("fabricated_blocked_quote", "quote_mismatch", with_citation(blocked, "invented quote")),
    ("fabricated_abstained_quote", "quote_mismatch", with_citation(abstain, "invented quote")),
    ("zero_policy_and_score", "threshold_policy", zero_policy_and_score),
    ("higher_declared_threshold", "score", change(P + ("min_entailment_score",), 0.99)),
    ("float_start_offset", "offset_type", change(S + ("char_start",), 14.0)),
    ("float_end_offset", "offset_type", change(S + ("char_end",), float(len(TEXT)))),
    ("missing_leakage_metric", "accept", lambda x: x["summary"].pop("unsupported_claim_leakage_rate")),
    ("unverified_leakage_metric", "accept", change(("summary", "unsupported_claim_leakage_rate"), 1)),
    ("out_of_range_leakage_metric", "schema", change(("summary", "unsupported_claim_leakage_rate"), 1.01)),
    ("missing_response_id", "schema", lambda x: x.pop("response_id")),
    ("invalid_uuid", "schema", change(("response_id",), "not-a-uuid")),
    ("invalid_timestamp", "schema", change(("generated_at",), "2026-99-99")),
    ("unknown_status", "schema", change(C + ("status",), "maybe")),
    ("no_verified_citation", "schema", change(C + ("citations",), [])),
    ("abstention_without_reason", "schema", change(C + ("status",), "abstained")),
    ("negative_offset", "schema", change(S + ("char_start",), -1)),
    ("invalid_hash_format", "schema", change(S + ("doc_sha256",), "bad")),
    ("bad_policy_range", "schema", change(P + ("min_entailment_score",), 1.1)),
    ("fail_open", "schema", change(P + ("fail_closed",), False)),
    ("loose_offsets", "schema", change(P + ("require_exact_offsets",), False)),
    ("allow_stale", "schema", change(P + ("allow_superseded_docs",), True)),
    ("wrong_corpus_pin", "corpus_pin", change(("corpus_version",), "sha256:" + "0" * 64)),
    ("duplicate_claim", "duplicate_claim", duplicate),
    ("inconsistent_summary", "summary", change(("summary", "total_claims"), 2)),
    ("below_score_threshold", "score", change(C + ("entailment_score",), 0.3)),
    ("null_score", "schema", change(C + ("entailment_score",), None)),
    ("missing_score", "schema", lambda x: x["claims"][0].pop("entailment_score")),
    ("nonfinite_score", "schema", change(C + ("entailment_score",), float("nan"))),
    ("legacy_schema_version", "schema", change(("schema_version",), "1.0.0")),
    ("verified_with_abstention_reason", "contradictory_status", change(C + ("abstention_reason",), "scope_mismatch")),
    ("unknown_document", "unknown_doc", change(S + ("doc_id",), "invented")),
    ("stale_version_FT04", "doc_metadata", change(S + ("doc_version",), "1")),
    ("wrong_hash_FT04", "doc_metadata", change(S + ("doc_sha256",), "0" * 64)),
    ("wrong_section", "doc_metadata", change(S + ("section_path",), "invented")),
    ("wrong_effective_date", "doc_metadata", change(S + ("effective_date",), "2025-01-01")),
    ("out_of_bounds_FT05", "offset_bounds", change(S + ("char_end",), len(TEXT) + 1)),
    ("reversed_span_FT05", "offset_bounds", change(S + ("char_start",), len(TEXT))),
    ("empty_span_FT05", "offset_bounds", change(S + ("char_end",), TEXT.index("rule A"))),
    ("fabricated_quote_FT05", "quote_mismatch", change(S + ("exact_quote",), "invented quote")),
    ("off_by_one_FT05", "quote_mismatch", change(S + ("char_start",), TEXT.index("rule A") + 1)),
]


def deeply_nested_input_result():
    with TemporaryDirectory() as directory:
        response_path = Path(directory) / "response.json"
        corpus_path = Path(directory) / "corpus.json"
        response_path.write_text("[" * 10_000 + "0" + "]" * 10_000, encoding="utf-8")
        corpus_path.write_text(json.dumps(DOCS), encoding="utf-8")
        result = subprocess.run(
            [sys.executable, str(Path(__file__).resolve().parents[1] / "validate_provenance.py"),
             str(response_path), str(corpus_path), "--min-entailment-score", str(CALLER_MIN_SCORE)],
            capture_output=True, text=True, timeout=10,
        )
        if result.returncode == 2 and not result.stderr:
            try:
                if json.loads(result.stdout) == {"accepted": False, "code": "invalid_input"}:
                    return "invalid_input"
            except ValueError:
                pass
        return "unexpected_cli_result"


def run():
    results = []
    for name, expected, mutate in CASES:
        response = base()
        mutate(response)
        actual = validate(response, DOCS, CALLER_MIN_SCORE)
        results.append({"case": name, "expected": expected, "actual": actual, "pass": actual == expected})
    tampered_docs = copy.deepcopy(DOCS)
    tampered_docs["doc-A"]["text"] += " Changed."
    actual = validate(base(), tampered_docs, CALLER_MIN_SCORE)
    results.append({"case": "trusted_document_text_drift", "expected": "doc_hash",
                    "actual": actual, "pass": actual == "doc_hash"})
    actual = deeply_nested_input_result()
    results.append({"case": "deeply_nested_json", "expected": "invalid_input",
                    "actual": actual, "pass": actual == "invalid_input"})
    passed = sum(row["pass"] for row in results)
    # These are deliberately unsupported claim texts with valid provenance.
    # Acceptance documents a limitation, NOT a positive clinical safety result.
    probes = []
    for name, text in [
        ("FT01_missing_qualification", "rule A applies."),
        ("FT02_negation_inversion", "rule A does not apply to cohort BLUE."),
        ("FT03_scope_mismatch", "rule A applies to cohort GREEN."),
        ("FT06_exception_omission", "rule A applies to everyone including exception Z."),
    ]:
        response = base()
        response["claims"][0]["text"] = text
        actual = validate(response, DOCS, CALLER_MIN_SCORE)
        probes.append({"case": name, "actual": actual, "interpretation":
                       "Not tested by deterministic provenance gates; independent semantic verification required."})
    response = base()
    one_character_quote(response)
    span_probe = {"case": "one_character_quote",
                  "actual": validate(response, DOCS, CALLER_MIN_SCORE),
                  "interpretation": "An exact one-character quote can pass without establishing support."}
    return {"suite": "synthetic-contract-v0.4", "schema_version": "1.1.0",
            "passed": passed, "total": len(results), "results": results,
            "semantic_limitation_probes": probes, "span_limitation_probe": span_probe}


if __name__ == "__main__":
    report = run()
    print(json.dumps(report, indent=2))
    sys.exit(0 if report["passed"] == report["total"] else 1)
