"""Tests of the new module: rule-based alerts (FR-09, FR-10, FR-11)."""
from conftest import execute, page, sql


def calm_clock():
    """Precondition helper: make every pending quote and running repair fresh,
    so that only the data set up by a test can raise an alert."""
    execute("UPDATE quote SET created_at = NOW() WHERE decision = 'PENDING'")
    execute("UPDATE repair SET started_at = NOW() WHERE completed_at IS NULL")


def quote_age(quote_id, offset_sql):
    execute(f"UPDATE quote SET created_at = NOW() - {offset_sql} WHERE quote_id = %s", (quote_id,))


def alert_count(body):
    marker = 'id="alert-count">'
    if marker not in body:
        return 0
    return int(body.split(marker, 1)[1].split("<", 1)[0])


def test_TC08_pending_quote_alert_normal(client):
    """TC-08 | FR-09 | normal: a quote pending for 4 days (threshold 3) shows an alert on the dashboard."""
    calm_clock()
    quote_age(1, "INTERVAL 4 DAY")
    code, body = page(client, "/")
    assert code == 200
    assert 'id="alert-banner"' in body
    assert alert_count(body) == 1
    assert "Quote #1 for" in body and "request #5" in body


def test_TC09_pending_quote_alert_boundary(client):
    """TC-09 | FR-09 | boundary: 3 days minus 1 minute gives no alert, 3 days plus 1 minute gives an alert."""
    calm_clock()
    quote_age(1, "INTERVAL 3 DAY + INTERVAL 1 MINUTE")
    _, body = page(client, "/")
    assert 'id="alert-banner"' not in body and alert_count(body) == 0
    quote_age(1, "INTERVAL 3 DAY - INTERVAL 1 MINUTE")
    _, body = page(client, "/")
    assert alert_count(body) == 1 and "Quote #1 for" in body


def test_TC10_alert_disappears_after_decision(client):
    """TC-10 | FR-09, FR-04 | integration: recording the decision removes that quote's alert; others stay."""
    calm_clock()
    quote_age(1, "INTERVAL 4 DAY")
    quote_age(2, "INTERVAL 4 DAY")
    _, body = page(client, "/alerts")
    assert alert_count(body) == 2
    client.post("/requests/5/decision", data={"decision": "ACCEPTED"})
    _, body = page(client, "/alerts")
    assert alert_count(body) == 1
    assert "Quote #1 for" not in body and "Quote #2 for" in body


def test_TC11_repair_overdue_alert(client):
    """TC-11 | FR-10 | boundary + integration: 6 days no alert, 8 days alert, completing the repair removes it."""
    calm_clock()
    execute("UPDATE repair SET started_at = NOW() - INTERVAL 6 DAY WHERE request_id = 8")
    _, body = page(client, "/alerts")
    assert 'data-rule="REPAIR_OVERDUE"' not in body
    execute("UPDATE repair SET started_at = NOW() - INTERVAL 8 DAY WHERE request_id = 8")
    _, body = page(client, "/alerts")
    assert 'data-rule="REPAIR_OVERDUE"' in body and "request #8" in body
    client.post("/requests/8/repair/complete", data={"repair_notes": ""})
    _, body = page(client, "/alerts")
    assert 'data-rule="REPAIR_OVERDUE"' not in body
    assert sql("SELECT status FROM service_request WHERE request_id = 8")[0]["status"] == "REPAIR_COMPLETED"


def threshold(rule):
    return sql("SELECT threshold_days FROM alert_rule WHERE rule_code = %s", (rule,))[0]["threshold_days"]


def test_TC12_threshold_validation(client):
    """TC-12 | FR-11 | negative + boundary: 0, 366, 'abc', '³' and empty are rejected; 1 and 365 are accepted."""
    for bad in ("0", "366", "abc", "³", ""):
        r = client.post("/settings/alerts", data={"rule_code": "QUOTE_PENDING", "threshold_days": bad},
                        follow_redirects=True)
        assert r.status_code == 200, bad
        assert "Rejected: FR-11" in r.get_data(as_text=True), bad
        assert threshold("QUOTE_PENDING") == 3, bad
    for good in ("1", "365"):
        r = client.post("/settings/alerts", data={"rule_code": "QUOTE_PENDING", "threshold_days": good},
                        follow_redirects=True)
        assert f"Threshold of QUOTE_PENDING set to {good} days." in r.get_data(as_text=True)
        assert threshold("QUOTE_PENDING") == int(good)


def test_TC13_threshold_change_reevaluates_alerts(client):
    """TC-13 | FR-11, FR-09 | integration: raising the threshold to 10 removes a 4-day alert; 3 brings it back."""
    calm_clock()
    quote_age(1, "INTERVAL 4 DAY")
    assert alert_count(page(client, "/alerts")[1]) == 1
    client.post("/settings/alerts", data={"rule_code": "QUOTE_PENDING", "threshold_days": "10"})
    _, body = page(client, "/alerts")
    assert alert_count(body) == 0 and 'id="no-alerts"' in body
    client.post("/settings/alerts", data={"rule_code": "QUOTE_PENDING", "threshold_days": "3"})
    assert alert_count(page(client, "/alerts")[1]) == 1


def test_TC14_no_alert_empty_state(client):
    """TC-14 | FR-09, FR-10 | edge case: with no matching data the Alerts page shows 'No active alerts' and 0."""
    calm_clock()
    _, body = page(client, "/alerts")
    assert "No active alerts." in body and alert_count(body) == 0
    _, dash = page(client, "/")
    assert 'id="alert-banner"' not in dash
