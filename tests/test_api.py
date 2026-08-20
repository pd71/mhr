import os
import sys
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# Ensure test DB is used
os.environ["DATABASE_PATH"] = ":memory:"

from app.main import app
from app.db import init_db
from app.seed import seed_if_empty, ensure_nhcx_query_pat10482

client = TestClient(app)


import app.db as _db

@pytest.fixture(autouse=True)
def setup_db():
    # Reset the global singleton so each test gets a fresh :memory: database
    if _db._conn is not None:
        try:
            _db._conn.close()
        except Exception:
            pass
        _db._conn = None
    init_db()
    seed_if_empty()
    ensure_nhcx_query_pat10482()


def test_health():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_get_patient_details():
    res = client.get("/api/patients/PAT-10482")
    assert res.status_code == 200
    data = res.json()
    assert data["patient_id"] == "PAT-10482"
    assert data["name"] == "Ravi Kumar"
    assert data["policy"]["policy_number"] == "POL-ABCD-987654"


def test_get_patient_not_found():
    res = client.get("/api/patients/PAT-UNKNOWN")
    assert res.status_code == 404


def test_register_datasets():
    res = client.post("/api/patients/PAT-10482/registry")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "registered"
    assert "admissions" in data["datasets"]
    assert data["missing_join_keys"] == []


def test_state_advance_and_reset():
    res = client.post("/api/patients/PAT-10482/state/advance")
    assert res.status_code == 200
    data = res.json()
    assert data["patient_id"] == "PAT-10482"
    assert data["current_state"] == "INTAKE_VALIDATED"
    assert data["transition_id"].startswith("ST-PAT-10482-")

    res_reset = client.post("/api/patients/PAT-10482/state/reset")
    assert res_reset.status_code == 200
    assert res_reset.json()["reset"] is True


def test_audit_trails():
    res = client.post(
        "/api/audit-trails",
        json={"patient_id": "PAT-10482", "action": "VERIFIED_INTAKE", "source_ids": ["EMR-10482-001"]},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["audit_id"].startswith("AUD-PAT-10482-")

    res_list = client.get("/api/audit-trails/PAT-10482")
    assert res_list.status_code == 200
    assert len(res_list.json()["audits"]) >= 1


def test_policy_validate():
    res = client.post("/api/policies/validate", json={"policy_number": "POL-ABCD-987654", "patient_id": "PAT-10482"})
    assert res.status_code == 200
    data = res.json()
    assert data["valid"] is True
    assert data["result"] == "PASS"


def test_stay_threshold():
    res = client.get("/api/patients/PAT-10482/stay-threshold")
    assert res.status_code == 200
    data = res.json()
    assert data["patient_id"] == "PAT-10482"
    assert "utilization_percent" in data


def test_emr_log_query():
    res = client.get("/api/patients/PAT-10482/emr")
    assert res.status_code == 200
    data = res.json()
    assert len(data["notes"]) > 0


def test_clinical_section_mapper():
    res = client.post("/api/patients/PAT-10482/clinical-sections")
    assert res.status_code == 200
    data = res.json()
    assert len(data["sections"]) > 0
    assert data["error"] is None


def test_summary_draft_publish_and_get():
    res_pub = client.post(
        "/api/patients/PAT-10482/summaries",
        json={"sections": [{"section": "diagnosis", "statements": []}], "status": "DRAFT"},
    )
    assert res_pub.status_code == 200
    assert res_pub.json()["updated_at"] is not None

    res_get = client.get("/api/patients/PAT-10482/summaries")
    assert res_get.status_code == 200
    assert res_get.json()["status"] == "DRAFT"


def test_allergy_conflict_scanner():
    res = client.post("/api/patients/PAT-10482/allergy-scan")
    assert res.status_code == 200
    assert res.json()["result"] == "CLEAR"


def test_clinical_justification_extractor():
    res = client.get("/api/patients/PAT-10482/clinical-justification?topic=continuation_of_care")
    assert res.status_code == 200
    assert len(res.json()["evidence"]) >= 1


def test_ledger_reconciler():
    res = client.get("/api/patients/PAT-10482/ledger/reconciliation")
    assert res.status_code == 200
    data = res.json()
    assert data["gross_total"] > 0
    assert isinstance(data["unmatched_amount"], float)


def test_duplicate_charge_auditor():
    res = client.get("/api/patients/PAT-10482/ledger/duplicates")
    assert res.status_code == 200
    assert "duplicate_count" in res.json()


def test_floor_clerk_exceptions():
    res = client.get("/api/patients/PAT-10482/floor-clerk-exceptions")
    assert res.status_code == 200
    assert "queue" in res.json()


def test_insurer_checklist_query():
    res = client.get("/api/patients/PAT-10482/insurer-checklist")
    assert res.status_code == 200
    assert res.json()["checklist_version"] is not None


def test_checklist_requirement_verifier():
    res = client.post("/api/patients/PAT-10482/checklist-verification")
    assert res.status_code == 200
    assert len(res.json()["requirements"]) == 8


def test_fhir_payload_builder():
    res = client.post("/api/patients/PAT-10482/fhir-bundle")
    assert res.status_code == 200
    data = res.json()
    assert isinstance(data["resource_types"], list)
    assert data["validation"] == "PASS"


def test_claim_submission():
    res = client.post("/api/patients/PAT-10482/claims/submit")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "SUBMITTED"
    assert data["receipt"].startswith("NHCX-ACK-")


def test_query_gateway():
    res_list = client.get("/api/patients/PAT-10482/nhcx-queries")
    assert res_list.status_code == 200
    queries = res_list.json()["queries"]
    assert len(queries) >= 1

    query_id = queries[0]["query_id"]
    res_resp = client.post(
        f"/api/patients/PAT-10482/nhcx-queries/{query_id}/respond",
        json={"response_payload": {"explanation": "Reconciled ledger entry BL-10482-023."}},
    )
    assert res_resp.status_code == 200
    assert res_resp.json()["disposition"] == "RESOLVED"


def test_query_gateway_not_found():
    res = client.post("/api/patients/PAT-10482/nhcx-queries/NON-EXISTENT/respond")
    assert res.status_code == 404
