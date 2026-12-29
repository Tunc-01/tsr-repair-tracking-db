"""Tests written after an exploratory session on the final application.

TC-17, TC-18 and TC-19 describe the required behaviour for three situations in
which the application misbehaved during that session. TC-20 completes the
boundary coverage of FR-10. The expected results come from the requirements.
"""
from conftest import execute, page, sql


def test_TC17_device_of_another_customer_rejected(client):
    """TC-17 | FR-01 | negative: a request for customer 1 with a device owned by customer 2 is rejected."""
    before = sql("SELECT COUNT(*) AS n FROM service_request")[0]["n"]
    r = client.post("/requests/new", data={"customer_id": "1", "device_id": "3",
                                           "fault_description": "Does not start"}, follow_redirects=True)
    body = r.get_data(as_text=True)
    assert "Rejected: FR-01" in body and "opened with status SUBMITTED" not in body
    assert sql("SELECT COUNT(*) AS n FROM service_request")[0]["n"] == before


def test_TC18_second_return_keeps_return_date(client):
    """TC-18 | FR-07 | negative: returning a device twice is rejected and the first return date is kept."""
    first = sql("SELECT status, returned_at FROM service_request WHERE request_id = 10")[0]
    assert first["status"] == "RETURNED"
    r = client.post("/requests/10/return", follow_redirects=True)
    body = r.get_data(as_text=True)
    after = sql("SELECT status, returned_at FROM service_request WHERE request_id = 10")[0]
    assert after == first
    assert "Rejected:" in body and "returned to the customer" not in body


def test_TC19_oversized_threshold_rejected(client):
    """TC-19 | FR-11 | negative (extreme input): a 5000-digit threshold is rejected without a server error."""
    r = client.post("/settings/alerts", data={"rule_code": "QUOTE_PENDING", "threshold_days": "9" * 5000},
                    follow_redirects=True)
    assert r.status_code == 200
    assert "Rejected: FR-11" in r.get_data(as_text=True)
    assert sql("SELECT threshold_days FROM alert_rule WHERE rule_code = 'QUOTE_PENDING'")[0]["threshold_days"] == 3


def test_TC20_repair_overdue_boundary(client):
    """TC-20 | FR-10 | boundary: a repair running 7 days minus 1 minute gives no alert, 7 days plus 1 minute does."""
    execute("UPDATE repair SET started_at = NOW() - INTERVAL 7 DAY + INTERVAL 1 MINUTE WHERE request_id = 8")
    _, body = page(client, "/alerts")
    assert 'data-rule="REPAIR_OVERDUE"' not in body
    execute("UPDATE repair SET started_at = NOW() - INTERVAL 7 DAY - INTERVAL 1 MINUTE WHERE request_id = 8")
    _, body = page(client, "/alerts")
    assert 'data-rule="REPAIR_OVERDUE"' in body and "request #8" in body
