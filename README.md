# P07 · Enterprise AI FDE – Real-World Implementation: KYC Onboarding Copilot

> A KYC onboarding copilot for banks: LLM document extraction, deterministic validation, sanctions and PEP screening, and a transparent risk score, integrated with a CRM.

![Python](https://img.shields.io/badge/python-3.11-blue)
![Tests](https://img.shields.io/badge/tests-offline%20%E2%9C%93-brightgreen)
![Status](https://img.shields.io/badge/status-portfolio%20project-informational)

## Overview

This is a forward-deployed-engineer style project with a BFSI use case: KYC onboarding. The LLM only extracts fields from ID documents; deterministic rules validate them, fuzzy matching screens names against sanctions and PEP lists, and a transparent rule-based score sets the risk level. Only clean low-risk cases are approved automatically. Everything else goes to an analyst queue, and sanctions hits go to compliance only. Results are pushed to the client's CRM through an adapter, with a mock CRM included. All sample data is synthetic.

## Architecture

```mermaid
flowchart LR
    APP["Application + ID docs"] --> EX["LLM extraction"] --> VA["Rule validation"] --> SC["Sanctions / PEP<br/>fuzzy screening"] --> RS["Rule-based risk score"]
    RS --> DEC{"Decision"}
    DEC -- "clean, LOW" --> AUTO["Auto-approve"] --> CRM["CRM adapter"]
    DEC -- "needs review" --> AQ["Analyst queue"]
    DEC -- "sanctions hit" --> CQ["Compliance queue"]
    AQ & CQ --> CRM
```

## Highlights

- LLM limited to extraction; validation, screening and scoring are deterministic and explainable
- Fuzzy sanctions and PEP screening, with hits routed only to compliance
- Analyst decision endpoint with role-tagged reviewers and audit trail
- CRM adapter pattern with a mock CRM service for integration testing
- Evaluation on labelled cases: field accuracy, decision accuracy and missed sanctions hits

## Tech stack

| Area | Tools |
|---|---|
| Extraction | OpenAI via LangChain |
| Rules | Python rules engine, fuzzy matching |
| Data | SQLAlchemy |
| Serving | FastAPI, Docker Compose |
| Evaluation | Labelled-case evaluator |

## Repository layout

| Path | Purpose |
|---|---|
| `app/pipeline.py` | Extraction → validation → screening → risk → decision |
| `app/crm.py` | CRM adapter |
| `app/api.py` | Applications, cases and analyst decisions |
| `mock_crm/` | Mock CRM service |
| `eval/` | Labelled cases and evaluator |
| `data/` | Synthetic applications and sanctions list |
| `libs/aicommon/` | Shared library (see below) |
| `tests/` | Offline tests |

## Quick start

Requires Python 3.11+. Copy `.env.example` to `.env` and fill in the provider keys you use.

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

## Tests

The test suite runs fully offline with fake LLMs and in-memory stores, so no API keys or cloud resources are needed.

```bash
make install && make test
```

## Shared library

`libs/aicommon/` is a small shared package used across the series: typed settings, an LLM factory (`LLM_PROVIDER` = `openai`, `vertex`, `databricks` or `litellm`), guardrails, a hash-chained audit log, chunking helpers and Qdrant utilities.

## About

Part of a 13-project series of end-to-end GenAI systems built by [@rsreddy-chereddy](https://github.com/rsreddy-chereddy), following Krish Naik Academy course outlines. All sample data is synthetic.
