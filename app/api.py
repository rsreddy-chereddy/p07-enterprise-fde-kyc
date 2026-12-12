"""KYC copilot API + analyst review queue.

POST /applications/{app_id}/kyc      pull application from CRM, run pipeline, store case, push result back
POST /kyc/run                        run on uploaded documents (no CRM) - for the POC demo
GET  /cases?status=REFER_ANALYST     analyst queue
POST /cases/{case_id}/decision       analyst decision (approve / reject) with reason -> CRM + audit
"""
from __future__ import annotations

import json
import os
import uuid
from functools import lru_cache

from fastapi import FastAPI, File, Form, Header, HTTPException, UploadFile
from pydantic import BaseModel

from aicommon import AuditLogger, get_chat_model, get_settings

from .crm import CRMClient
from .pipeline import KYCPipeline, load_sanctions

app = FastAPI(title="KYC Onboarding Copilot")
CASES: dict[str, dict] = {}       # swap for Postgres in production (same shape as p06's store)


@lru_cache
def pipeline() -> KYCPipeline:
    return KYCPipeline(get_chat_model(), load_sanctions(os.getenv("SANCTIONS_CSV", "data/sanctions_sample.csv")))


@lru_cache
def audit() -> AuditLogger:
    return AuditLogger(get_settings().audit_log_path)


def _save(app_id: str, result: dict) -> str:
    cid = uuid.uuid4().hex[:10]
    CASES[cid] = {"case_id": cid, "app_id": app_id, "status": result["decision"], **result}
    audit().log("kyc-pipeline", "kyc_run", app_id, result["decision"],
                {"risk": result["risk_score"], "issues": result["issues"]})
    return cid


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/applications/{app_id}/kyc")
def run_from_crm(app_id: str):
    crm = CRMClient()
    appl = crm.get_application(app_id)
    result = pipeline().run(appl["form"], appl["documents"]).to_dict()
    cid = _save(app_id, result)
    if result["decision"] == "AUTO_APPROVE":
        crm.post_kyc_result(app_id, result)
    return {"case_id": cid, **result}


@app.post("/kyc/run")
async def run_upload(form: str = Form(...), pan: UploadFile = File(...),
                     address_proof: UploadFile | None = File(None)):
    docs = {"pan": (await pan.read()).decode(errors="ignore")}
    if address_proof:
        docs["address_proof"] = (await address_proof.read()).decode(errors="ignore")
    result = pipeline().run(json.loads(form), docs).to_dict()
    return {"case_id": _save("upload", result), **result}


@app.get("/cases")
def cases(status: str | None = None):
    return [c for c in CASES.values() if not status or c["status"] == status]


class Decision(BaseModel):
    decision: str       # APPROVE | REJECT
    reason: str


@app.post("/cases/{cid}/decision")
def decide(cid: str, d: Decision, x_analyst: str = Header(...)):
    case = CASES.get(cid) or {}
    if not case:
        raise HTTPException(404)
    if d.decision not in {"APPROVE", "REJECT"} or len(d.reason) < 5:
        raise HTTPException(400, "decision must be APPROVE/REJECT with a reason")
    if case["screening_hits"] and d.decision == "APPROVE" and not x_analyst.startswith("compliance:"):
        raise HTTPException(403, "sanctions hits can only be cleared by compliance")
    case.update(status=f"ANALYST_{d.decision}", analyst=x_analyst, reason=d.reason)
    audit().log(x_analyst, "kyc_decision", case["app_id"], d.decision, {"reason": d.reason, "case": cid})
    if case["app_id"] != "upload":
        CRMClient().post_kyc_result(case["app_id"], {**case, "decision": f"ANALYST_{d.decision}"})
    return case
