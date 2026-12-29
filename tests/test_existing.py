"""Tests of the existing (midterm) functions FR-01 to FR-08.

These tests were run before the alerts module was added (baseline) and
again afterwards with the same initial data (regression).
"""
from conftest import page, sql


def status_of(request_id):
    return sql("SELECT status FROM service_request WHERE request_id = %s", (request_id,))[0]["status"]


def test_TC01_open_request_normal(client):
    """TC-01 | FR-01 | normal: opening a request for an existing device creates it as SUBMITTED."""
    before = sql("SELECT COUNT(*) AS n FROM service_request")[0]["n"]
    r = client.post("/requests/new", data={"customer_id": "1", "device_id": "1",
                                           "fault_description": "Fan is very noisy"},
                    follow_redirects=True)
    body = r.get_data(as_text=True)
    assert r.status_code == 200
    assert "opened with status SUBMITTED" in body
    rows = sql("SELECT request_id, status, device_id FROM service_request ORDER BY request_id DESC LIMIT 1")
    assert rows[0]["status"] == "SUBMITTED" and rows[0]["device_id"] == 1
    assert sql("SELECT COUNT(*) AS n FROM service_request")[0]["n"] == before + 1


def test_TC02_assign_inactive_technician_rejected(client):
    """TC-02 | FR-02 | negative: assigning a request to an inactive technician is rejected."""
    r = client.post("/requests/1/assign", data={"coordinator_id": "1", "technician_id": "4"},
                    follow_redirects=True)
    body = r.get_data(as_text=True)
    assert "Rejected: FR-02: a request can only be assigned to an active technician" in body
    row = sql("SELECT status, technician_id FROM service_request WHERE request_id = 1")[0]
    assert row["status"] == "SUBMITTED" and row["technician_id"] is None


def test_TC03_quote_cost_boundary(client):
    """TC-03 | FR-03, NFR-01 | boundary: labor cost -0.01 is rejected, 0.00 is accepted."""
    r = client.post("/requests/3/quote", data={"inspection_notes": "Power board check",
                                               "labor_cost": "-0.01", "parts_cost": "0"},
                    follow_redirects=True)
    assert "Rejected:" in r.get_data(as_text=True)
    assert sql("SELECT COUNT(*) AS n FROM quote WHERE request_id = 3")[0]["n"] == 0
    assert status_of(3) == "ASSIGNED"
    r = client.post("/requests/3/quote", data={"inspection_notes": "Power board check",
                                               "labor_cost": "0.00", "parts_cost": "0"},
                    follow_redirects=True)
    assert "status is now QUOTED" in r.get_data(as_text=True)
    assert status_of(3) == "QUOTED"


def test_TC04_repair_before_acceptance_rejected(client):
    """TC-04 | FR-06 | negative: a repair cannot start while the quote is PENDING."""
    r = client.post("/requests/5/repair/start", data={"repair_notes": ""}, follow_redirects=True)
    assert "Rejected: FR-06: repair cannot start before the quote is accepted" in r.get_data(as_text=True)
    assert sql("SELECT COUNT(*) AS n FROM repair WHERE request_id = 5")[0]["n"] == 0
    assert status_of(5) == "QUOTED"


def test_TC05_decline_closes_request_and_updates_reports(client):
    """TC-05 | FR-04, FR-05, FR-08 | integration: a declined quote closes the request and removes it from both reports."""
    client.post("/requests/5/decision", data={"decision": "DECLINED"})
    assert status_of(5) == "CLOSED_DECLINED"
    _, tech = page(client, "/reports/technician?technician_id=1")
    _, pending = page(client, "/reports/pending-quotes")
    assert "#5</td>" not in tech
    assert "#1</td>" not in pending          # quote 1 belongs to request 5
    assert '<span class="count" id="row-count">2</span>' in tech
    assert '<span class="count" id="row-count">2</span>' in pending


def test_TC06_reports_return_expected_rows(client):
    """TC-06 | FR-08 | normal: Query 1 (technician 1) and Query 2 return the seed rows."""
    code, tech = page(client, "/reports/technician?technician_id=1")
    assert code == 200
    assert '<span class="count" id="row-count">3</span>' in tech
    for rid in ("#8</td>", "#5</td>", "#3</td>"):
        assert rid in tech
    assert "#10</td>" not in tech and "#12</td>" not in tech   # closed requests excluded
    code, pending = page(client, "/reports/pending-quotes")
    assert '<span class="count" id="row-count">3</span>' in pending
    for qid in ("#1</td>", "#2</td>", "#3</td>"):
        assert qid in pending


def test_TC07_full_workflow_integration(client):
    """TC-07 | FR-01..FR-07 | integration: open, assign, quote, accept, repair, complete and return."""
    client.post("/requests/new", data={"customer_id": "2", "device_id": "4",
                                       "fault_description": "Door does not lock"})
    rid = sql("SELECT MAX(request_id) AS id FROM service_request")[0]["id"]
    steps = [
        (f"/requests/{rid}/assign", {"coordinator_id": "1", "technician_id": "3"}, "ASSIGNED"),
        (f"/requests/{rid}/quote", {"inspection_notes": "Lock switch broken",
                                    "labor_cost": "300", "parts_cost": "250"}, "QUOTED"),
        (f"/requests/{rid}/decision", {"decision": "ACCEPTED"}, "QUOTED"),
        (f"/requests/{rid}/repair/start", {"repair_notes": "Replacing switch"}, "IN_REPAIR"),
        (f"/requests/{rid}/repair/complete", {"repair_notes": ""}, "REPAIR_COMPLETED"),
        (f"/requests/{rid}/return", {}, "RETURNED"),
    ]
    for url, data, expected in steps:
        r = client.post(url, data=data, follow_redirects=True)
        assert "Rejected" not in r.get_data(as_text=True), url
        assert status_of(rid) == expected, url
    q = sql("SELECT total_amount, decision FROM quote WHERE request_id = %s", (rid,))[0]
    assert str(q["total_amount"]) == "550.00" and q["decision"] == "ACCEPTED"
    assert sql("SELECT returned_at FROM service_request WHERE request_id = %s", (rid,))[0]["returned_at"] is not None
