"""Retests for the defects found by the static review (SR-01, SR-02)."""
from conftest import sql


def test_TC15_new_device_with_empty_fields_rejected(client):
    """TC-15 | FR-01 | negative (retest of SR-01 / TSR-35): empty brand and serial number are rejected."""
    devices = sql("SELECT COUNT(*) AS n FROM device")[0]["n"]
    requests = sql("SELECT COUNT(*) AS n FROM service_request")[0]["n"]
    r = client.post("/requests/new", data={"customer_id": "1", "device_id": "new", "device_type": "Laptop",
                                           "brand": "", "model": "X1", "serial_number": "",
                                           "fault_description": "Does not start"}, follow_redirects=True)
    body = r.get_data(as_text=True)
    assert "Rejected: FR-01" in body
    assert sql("SELECT COUNT(*) AS n FROM device")[0]["n"] == devices
    assert sql("SELECT COUNT(*) AS n FROM service_request")[0]["n"] == requests


def test_TC16_no_success_message_when_nothing_changed(client):
    """TC-16 | FR-04, FR-07 | negative (retest of SR-02 / TSR-36): a decision for a request without a quote
    and completing a repair that does not exist are reported as rejected, not as success."""
    r = client.post("/requests/1/decision", data={"decision": "ACCEPTED"}, follow_redirects=True)
    body = r.get_data(as_text=True)
    assert "Rejected:" in body and "Quote accepted" not in body
    r = client.post("/requests/1/repair/complete", data={"repair_notes": ""}, follow_redirects=True)
    body = r.get_data(as_text=True)
    assert "Rejected:" in body and "Repair completed" not in body
