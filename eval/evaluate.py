"""Offline evaluation against labelled applications: extraction field accuracy and decision accuracy.
The FDE acceptance criteria agreed with the client: field accuracy >= 95%, zero missed sanctions hits.

python -m eval.evaluate   (uses the real LLM configured in .env)
"""
import json
from pathlib import Path

from aicommon import get_chat_model
from app.pipeline import KYCPipeline, load_sanctions


def main():
    cases = json.loads(Path(__file__).with_name("labelled_cases.json").read_text())
    p = KYCPipeline(get_chat_model(), load_sanctions("data/sanctions_sample.csv"))
    field_ok = field_total = dec_ok = missed_hits = 0
    for c in cases:
        r = p.run(c["form"], c["documents"])
        for doc, fields in c["expected_fields"].items():
            for k, v in fields.items():
                field_total += 1
                field_ok += str(r.applicant["extracted"].get(doc, {}).get(k, "")).upper() == str(v).upper()
        dec_ok += r.decision == c["expected_decision"]
        missed_hits += c["expected_decision"] == "ESCALATE_COMPLIANCE" and r.decision != "ESCALATE_COMPLIANCE"
    print(json.dumps({"field_accuracy": field_ok / max(field_total, 1), "decision_accuracy": dec_ok / len(cases),
                      "missed_sanctions_hits": missed_hits}, indent=2))


if __name__ == "__main__":
    main()
