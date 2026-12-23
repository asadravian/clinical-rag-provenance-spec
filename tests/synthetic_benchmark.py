"""Synthetic contract benchmark; no medical facts, models or patient data."""
import copy
import hashlib
import json
import re
from datetime import datetime
import sys
from collections import Counter
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads((ROOT / "provenance_schema.json").read_text(encoding="utf-8"))
Draft202012Validator.check_schema(SCHEMA)
CHECKER = FormatChecker()


@CHECKER.checks("date-time")
def check_timestamp(value):
    # Deliberately require an explicit RFC3339-style offset; Python does not
    # support leap seconds, which this strict fixture profile rejects.
    if not isinstance(value, str):
        return True
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}[Tt][0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]+)?(?:[Zz]|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])", value):
        return False
    try:
        datetime.fromisoformat(value.upper().replace("Z", "+00:00"))
    except ValueError:
        return False
    return True


VALIDATOR = Draft202012Validator(SCHEMA, format_checker=CHECKER)


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# All text and metadata are invented, non-clinical symbolic examples.
TEXT = "Fixture α: rule A applies only to cohort BLUE. Exception Z is excluded."
DOCS = {"doc-A": {
    "text": TEXT, "doc_version": "2", "effective_date": "2026-01-01",
    "section_path": "fixture/rule-A", "doc_sha256": sha(TEXT),
}}
MANIFEST = {key: {k: v for k, v in doc.items() if k != "text"}
            for key, doc in DOCS.items()}
PIN = "sha256:" + sha(json.dumps(MANIFEST, sort_keys=True, separators=(",", ":")))


def base():
    start = TEXT.index("rule A")
    end = TEXT.index(". Exception") + 1
    return {
        "schema_version": "1.0.0",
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


def validate(response):
    """Return first-layer schema errors or illustrative strict fixture-gate errors.

    The fixture registry is trusted input. The score is supplied, not computed.
    This does not establish semantic entailment or clinical correctness.
    """
    if list(VALIDATOR.iter_errors(response)):
        return "schema"
    policy = response["retrieval_policy"]
    if not policy["fail_closed"] or not policy["require_exact_offsets"] or policy["allow_superseded_docs"]:
        return "policy"
    if response["corpus_version"] != PIN:
        return "corpus_pin"
    claims = response["claims"]
    if len({c["claim_id"] for c in claims}) != len(claims):
        return "duplicate_claim"
    counts = Counter(c["status"] for c in claims)
    summary = response["summary"]
    expected = {"total_claims": len(claims), "verified_claims": counts["verified"],
                "abstained_claims": counts["abstained"], "blocked_claims": counts["blocked_for_review"]}
    if any(summary[k] != v for k, v in expected.items()):
        return "summary"
    for claim in claims:
        if claim["status"] != "verified":
            continue
        score = claim.get("entailment_score")
        if score is None or score < policy["min_entailment_score"]:
            return "score"
        if claim.get("abstention_reason") is not None:
            return "contradictory_status"
        for citation in claim["citations"]:
            doc = DOCS.get(citation["doc_id"])
            if doc is None:
                return "unknown_doc"
            if any(citation[k] != doc[k] for k in MANIFEST["doc-A"]):
                return "doc_metadata"
            if sha(doc["text"]) != citation["doc_sha256"]:
                return "doc_hash"
            start, end = citation["char_start"], citation["char_end"]
            if not (0 <= start < end <= len(doc["text"])):
                return "offset_bounds"
            if doc["text"][start:end] != citation["exact_quote"]:
                return "quote_mismatch"
    return "accept"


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


C = ("claims", 0)
S = C + ("citations", 0)
P = ("retrieval_policy",)
CASES = [
    ("valid_unicode_span", "accept", lambda _: None),
    ("valid_abstention", "accept", abstain),
    ("valid_blocked", "accept", blocked),
    ("missing_response_id", "schema", lambda x: x.pop("response_id")),
    ("invalid_uuid", "schema", change(("response_id",), "not-a-uuid")),
    ("invalid_timestamp", "schema", change(("generated_at",), "2026-99-99")),
    ("unknown_status", "schema", change(C + ("status",), "maybe")),
    ("no_verified_citation", "schema", change(C + ("citations",), [])),
    ("abstention_without_reason", "schema", change(C + ("status",), "abstained")),
    ("negative_offset", "schema", change(S + ("char_start",), -1)),
    ("invalid_hash_format", "schema", change(S + ("doc_sha256",), "bad")),
    ("bad_policy_range", "schema", change(P + ("min_entailment_score",), 1.1)),
    ("fail_open", "policy", change(P + ("fail_closed",), False)),
    ("loose_offsets", "policy", change(P + ("require_exact_offsets",), False)),
    ("allow_stale", "policy", change(P + ("allow_superseded_docs",), True)),
    ("wrong_corpus_pin", "corpus_pin", change(("corpus_version",), "sha256:" + "0" * 64)),
    ("duplicate_claim", "duplicate_claim", duplicate),
    ("inconsistent_summary", "summary", change(("summary", "total_claims"), 2)),
    ("below_score_threshold", "score", change(C + ("entailment_score",), 0.3)),
    ("missing_score", "score", change(C + ("entailment_score",), None)),
    ("verified_with_abstention_reason", "contradictory_status", change(C + ("abstention_reason",), "scope_mismatch")),
    ("unknown_document", "unknown_doc", change(S + ("doc_id",), "invented")),
    ("stale_version_FT04", "doc_metadata", change(S + ("doc_version",), "1")),
    ("wrong_hash_FT04", "doc_metadata", change(S + ("doc_sha256",), "0" * 64)),
    ("wrong_section", "doc_metadata", change(S + ("section_path",), "invented")),
    ("wrong_effective_date", "doc_metadata", change(S + ("effective_date",), "2025-01-01")),
    ("out_of_bounds_FT05", "offset_bounds", change(S + ("char_end",), len(TEXT) + 1)),
    ("reversed_span_FT05", "offset_bounds", change(S + ("char_start",), len(TEXT))),
    ("fabricated_quote_FT05", "quote_mismatch", change(S + ("exact_quote",), "invented quote")),
    ("off_by_one_FT05", "quote_mismatch", change(S + ("char_start",), TEXT.index("rule A") + 1)),
]


def run():
    results = []
    for name, expected, mutate in CASES:
        response = base()
        mutate(response)
        actual = validate(response)
        results.append({"case": name, "expected": expected, "actual": actual, "pass": actual == expected})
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
        actual = validate(response)
        probes.append({"case": name, "actual": actual, "interpretation":
                       "Not tested by deterministic provenance gates; independent semantic verification required."})
    return {"suite": "synthetic-contract-v0.1", "schema_version": "1.0.0",
            "passed": passed, "total": len(results), "results": results,
            "semantic_limitation_probes": probes}


if __name__ == "__main__":
    report = run()
    print(json.dumps(report, indent=2))
    sys.exit(0 if report["passed"] == report["total"] else 1)
