# P07 · Enterprise AI FDE – Real-World Implementation: KYC Onboarding Copilot

The course outline covers the FDE flow (production use case → solution architecture → build →
integration and testing) without naming a domain I could read, so this implementation uses a BFSI
use case: KYC onboarding. LLM extracts fields from ID documents; deterministic rules validate;
fuzzy sanctions/PEP screening; transparent rule-based risk score; only clean LOW-risk cases are
auto-approved, everything else goes to an analyst queue, and sanctions hits only to compliance.
Integrates with the client's CRM through an adapter (mock CRM included). All sample data is synthetic.

```bash
pip install -e libs/aicommon[openai] && pip install -r requirements.txt
cp .env.example .env
docker compose -f docker-compose.yml up --build
curl -X POST localhost:8080/applications/APP-1001/kyc     # clean -> AUTO_APPROVE, pushed to CRM
curl -X POST localhost:8080/applications/APP-1002/kyc     # PEP match -> ESCALATE_COMPLIANCE
curl "localhost:8080/cases?status=ESCALATE_COMPLIANCE"
curl -X POST localhost:8080/cases/<id>/decision -H 'X-Analyst: compliance:raja' \
  -H 'Content-Type: application/json' -d '{"decision":"REJECT","reason":"Confirmed PEP, no EDD documents"}'
python -m eval.evaluate          # field accuracy, decision accuracy, missed sanctions hits
PYTHONPATH=. pytest -q tests
```

---
Part of a set of 13 GenAI end-to-end projects, written from Krish Naik Academy course outlines.
`libs/aicommon/` is the shared library (settings, LLM factory with `LLM_PROVIDER` = openai, vertex,
databricks or litellm, guardrails, hash-chained audit log, chunking, Qdrant helpers).

Run the offline tests (fake LLMs, in-memory stores): `make install && make test`
