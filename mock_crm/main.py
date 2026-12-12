"""Stand-in for the client's CRM so the integration can be demoed end to end (synthetic data only)."""
from fastapi import FastAPI

app = FastAPI(title="Mock CRM")
RESULTS: dict[str, dict] = {}
APPS = {
    "APP-1001": {
        "form": {"full_name": "Priya Sharma", "date_of_birth": "1990-04-12", "country": "IN",
                 "occupation": "software engineer", "expected_monthly_turnover": 150000,
                 "address": "12 MG Road, Bengaluru"},
        "documents": {
            "pan": "INCOME TAX DEPARTMENT  Name: PRIYA SHARMA  Father: RAKESH SHARMA  DOB: 12/04/1990  PAN: ABCPS1234K",
            "address_proof": "Electricity bill  Customer: Priya Sharma  Address: 12 MG Road, Bengaluru 560001"},
    },
    "APP-1002": {
        "form": {"full_name": "Rahul Fictional Shetty", "date_of_birth": "1975-01-01", "country": "IN",
                 "occupation": "jeweller", "expected_monthly_turnover": 5000000, "address": "Mumbai"},
        "documents": {"pan": "Name: RAHUL FICTIONAL SHETTY DOB: 01/01/1975 PAN: AAAPR9999Z"},
    },
}


@app.get("/applications/{app_id}")
def get_app(app_id: str):
    return APPS[app_id]


@app.post("/applications/{app_id}/kyc")
def post_kyc(app_id: str, payload: dict):
    RESULTS[app_id] = payload
    return {"ok": True, "app_id": app_id}
