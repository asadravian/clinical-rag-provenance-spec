"""Reference validator for deterministic clinical RAG provenance checks."""
import argparse
from collections import Counter
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path
import re

from jsonschema import Draft202012Validator, FormatChecker
from jsonschema.validators import extend

ROOT = Path(__file__).resolve().parent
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


def finite_number(checker, value):
    return Draft202012Validator.TYPE_CHECKER.is_type(value, "number") and (
        not isinstance(value, float) or math.isfinite(value)
    )


FiniteValidator = extend(
    Draft202012Validator,
    type_checker=Draft202012Validator.TYPE_CHECKER.redefine("number", finite_number),
)
VALIDATOR = FiniteValidator(SCHEMA, format_checker=CHECKER)


METADATA_FIELDS = ("doc_version", "effective_date", "section_path", "doc_sha256")


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def corpus_pin(documents):
    """Compute a pin from the registry's document metadata."""
    if not isinstance(documents, dict) or not documents:
        raise ValueError("The trusted corpus must be a non-empty document mapping.")
    manifest = {}
    for doc_id, doc in documents.items():
        if not isinstance(doc_id, str) or not doc_id or not isinstance(doc, dict):
            raise ValueError("Each trusted document must have a non-empty string ID and a record.")
        if not isinstance(doc.get("text"), str) or any(
            not isinstance(doc.get(field), str) or not doc[field] for field in METADATA_FIELDS
        ):
            raise ValueError("Each trusted document needs text and all four metadata fields.")
        manifest[doc_id] = {field: doc[field] for field in METADATA_FIELDS}
    canonical = json.dumps(manifest, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    return "sha256:" + sha(canonical)


def validate(response, documents):
    """Return a deterministic provenance result code for a candidate response.

    Supply an authoritative registry of active documents via a trusted channel.
    The caller is responsible for independent semantic checks and enforcement.
    """
    if not VALIDATOR.is_valid(response):
        return "schema"
    policy = response["retrieval_policy"]
    if not policy["require_exact_offsets"] or policy["allow_superseded_docs"]:
        return "policy"
    if response["corpus_version"] != corpus_pin(documents):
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
        if claim["entailment_score"] < policy["min_entailment_score"]:
            return "score"
        if claim.get("abstention_reason") is not None:
            return "contradictory_status"
        for citation in claim["citations"]:
            doc = documents.get(citation["doc_id"])
            if doc is None:
                return "unknown_doc"
            if any(citation[k] != doc[k] for k in METADATA_FIELDS):
                return "doc_metadata"
            if sha(doc["text"]) != citation["doc_sha256"]:
                return "doc_hash"
            start, end = citation["char_start"], citation["char_end"]
            if not (0 <= start < end <= len(doc["text"])):
                return "offset_bounds"
            if doc["text"][start:end] != citation["exact_quote"]:
                return "quote_mismatch"
    return "accept"


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("JSON contains a duplicate property.")
        obj[key] = value
    return obj


def reject_constant(_value):
    raise ValueError("JSON contains a non-finite numeric literal.")


def read_json(path):
    with path.open(encoding="utf-8") as stream:
        return json.load(stream, object_pairs_hook=unique_object, parse_constant=reject_constant)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("response", type=Path, help="Candidate response JSON")
    parser.add_argument("corpus", type=Path, help="Trusted active document registry JSON")
    args = parser.parse_args()
    try:
        result = validate(read_json(args.response), read_json(args.corpus))
    except (OSError, ValueError):
        print(json.dumps({"accepted": False, "code": "invalid_input"}))
        return 2
    accepted = result == "accept"
    print(json.dumps({"accepted": accepted, "code": result}))
    return 0 if accepted else 1


if __name__ == "__main__":
    raise SystemExit(main())
