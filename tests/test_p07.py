from datetime import date

from langchain_core.language_models import FakeListChatModel

from app.pipeline import KYCPipeline, load_sanctions

SANC = load_sanctions("data/sanctions_sample.csv")
FORM = {"full_name": "Priya Sharma", "date_of_birth": "1990-04-12", "country": "IN",
        "occupation": "software engineer", "expected_monthly_turnover": 150000, "address": "Bengaluru"}


def _p(*responses):
    return KYCPipeline(FakeListChatModel(responses=list(responses)), SANC, today=date(2026, 11, 30))


def test_clean_application_auto_approved():
    r = _p('{"full_name":"PRIYA SHARMA","date_of_birth":"1990-04-12","id_number":"ABCPS1234K"}',
           '{"full_name":"Priya Sharma","address":"12 MG Road"}').run(FORM, {"pan": "...", "address_proof": "..."})
    assert r.decision == "AUTO_APPROVE" and r.risk_band == "LOW" and not r.issues


def test_name_mismatch_and_bad_pan_referred():
    r = _p('{"full_name":"P. Verma","date_of_birth":"1990-04-12","id_number":"12345"}').run(FORM, {"pan": "..."})
    assert r.decision == "REFER_ANALYST"
    assert any("PAN" in i for i in r.issues) and any("Name mismatch" in i for i in r.issues)


def test_sanctions_hit_escalated():
    form = {**FORM, "full_name": "Rahul Fictional Shetty", "occupation": "jeweller"}
    r = _p('{"full_name":"RAHUL FICTIONAL SHETTY","date_of_birth":"1975-01-01","id_number":"AAAPR9999Z"}') \
        .run(form, {"pan": "..."})
    assert r.decision == "ESCALATE_COMPLIANCE" and r.risk_band == "HIGH"
