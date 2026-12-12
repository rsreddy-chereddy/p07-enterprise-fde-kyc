"""Adapter to the client's existing CRM / onboarding system. The pipeline only talks to this interface,
so swapping Salesforce, a core-banking API or the mock below needs no pipeline change."""
from __future__ import annotations

import os

import httpx


class CRMClient:
    def __init__(self, base_url: str | None = None, token: str | None = None):
        self.base = base_url or os.getenv("CRM_BASE_URL", "http://localhost:9000")
        self.headers = {"Authorization": f"Bearer {token or os.getenv('CRM_API_TOKEN', '')}"}

    def get_application(self, app_id: str) -> dict:
        r = httpx.get(f"{self.base}/applications/{app_id}", headers=self.headers, timeout=15)
        r.raise_for_status()
        return r.json()

    def post_kyc_result(self, app_id: str, result: dict) -> dict:
        payload = {"decision": result["decision"], "risk_band": result["risk_band"],
                   "risk_score": result["risk_score"], "issues": result["issues"],
                   "screening_hits": result["screening_hits"]}
        r = httpx.post(f"{self.base}/applications/{app_id}/kyc", json=payload, headers=self.headers, timeout=15)
        r.raise_for_status()
        return r.json()
