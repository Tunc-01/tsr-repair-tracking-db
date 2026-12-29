"""Executes TC-01 to TC-20 in a real browser (Chromium via Playwright) against the running application.

For every test the database is rebuilt from schema.sql + seed.sql, the precondition is set, the steps
are performed on the pages, the actual result is read from the page and the database, compared with
the expected result, and a screenshot named after the Test ID is saved in evidence/ui/.

Usage: python3 scripts/ui_test_run.py      (needs: pip install playwright && playwright install chromium)
"""
import json, os, subprocess, sys, time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB, PORT = "tsr_ui", "5051"
os.environ["TSR_DB"] = DB
sys.path.insert(0, str(ROOT))
import pymysql  # noqa: E402
from app import db as app_db  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

BASE = f"http://127.0.0.1:{PORT}"
SHOTS = ROOT / "evidence" / "ui"
SHOTS.mkdir(parents=True, exist_ok=True)
CALM = ["UPDATE quote SET created_at = NOW() WHERE decision = 'PENDING'",
        "UPDATE repair SET started_at = NOW() WHERE completed_at IS NULL"]
QUOTE = "UPDATE quote SET created_at = NOW() - {} WHERE quote_id = {}"
REPAIR = "UPDATE repair SET started_at = NOW() - {} WHERE request_id = 8"


def rebuild():
    for name in ("schema.sql", "seed.sql"):
        text = (ROOT / "sql" / name).read_text(encoding="utf-8").replace("tsr_db", DB)
        subprocess.run(["mysql", "-u", os.environ.get("TSR_DB_USER", "root")], input=text, text=True, check=True)


def sql(statement):
    c = app_db.connect()
    try:
        with c.cursor() as cur:
            cur.execute(statement)
            rows = cur.fetchall()
        c.commit()
        return rows
    finally:
        c.close()


class Run:
    def __init__(self, page):
        self.p, self.results, self.tid, self.n = page, [], None, 0

    def start(self, tid, pre=()):
        rebuild()
        for s in pre:
            sql(s)
        self.tid, self.n, self.checks, self.shots = tid, 0, [], []

    def go(self, path):
        self.p.goto(BASE + path)

    def direct(self, path, **fields):
        """Send a form the page does not offer (the UI hides invalid actions)."""
        self.p.evaluate("""([path, fields]) => { const f = document.createElement('form'); f.method = 'post'; f.action = path;
            for (const [k, v] of Object.entries(fields)) { const i = document.createElement('input'); i.name = k; i.value = v; f.appendChild(i); }
            document.body.appendChild(f); f.submit(); }""", [path, fields])
        self.p.wait_for_selector(".flash")

    def shot(self, label):
        self.n += 1
        name = f"{self.tid}_{self.n}_{label}.png"
        self.p.screenshot(path=str(SHOTS / name))
        self.shots.append(name)

    def flash(self):
        return " | ".join(x.strip() for x in self.p.locator(".flash").all_inner_texts())

    def alerts(self):
        loc = self.p.locator("#alert-count")
        return int(loc.inner_text()) if loc.count() else 0

    def count(self):
        return int(self.p.locator("#row-count").inner_text())

    def check(self, what, actual, ok):
        self.checks.append((what, str(actual), bool(ok)))

    def end(self):
        verdict = "PASS" if all(c[2] for c in self.checks) else "FAIL"
        self.results.append({"id": self.tid, "verdict": verdict, "checks": self.checks, "shots": self.shots})


def status(rid):
    return sql(f"SELECT status FROM service_request WHERE request_id = {rid}")[0]["status"]


def requests_total():
    return sql("SELECT COUNT(*) AS n FROM service_request")[0]["n"]


def threshold():
    return sql("SELECT threshold_days AS t FROM alert_rule WHERE rule_code = 'QUOTE_PENDING'")[0]["t"]


def save_threshold(t, value):
    t.go("/settings/alerts")
    t.p.fill("#threshold-QUOTE_PENDING", value)
    t.p.click("#form-QUOTE_PENDING button")


def run_all(t):
    p = t.p
    # ------------------------------------------------ existing functions
    t.start("TC-01"); before = requests_total(); t.go("/requests/new")
    p.select_option("#customer_id", "1"); p.select_option("#device_id", "1"); p.fill("#fault_description", "Fan is very noisy")
    p.click("button[type=submit]"); t.shot("request_opened")
    t.check("message", t.flash(), "opened with status SUBMITTED" in t.flash())
    t.check("requests in database", f"{before} -> {requests_total()}", requests_total() == before + 1)
    t.check("status of request 13", status(13), status(13) == "SUBMITTED"); t.end()

    t.start("TC-02"); t.go("/requests/1"); t.direct("/requests/1/assign", coordinator_id="1", technician_id="4"); t.shot("inactive_technician_rejected")
    t.check("message", t.flash(), "Rejected: FR-02: a request can only be assigned to an active technician" in t.flash())
    t.check("status of request 1", status(1), status(1) == "SUBMITTED"); t.end()

    t.start("TC-03")
    for value, label in (("-0.01", "minus_001_rejected"), ("0.00", "zero_accepted")):
        t.go("/requests/3"); p.fill("#inspection_notes", "Power board check"); p.fill("#labor_cost", value); p.fill("#parts_cost", "0")
        p.click("main form button"); t.shot(label)
        want = ("Rejected:", "ASSIGNED") if value == "-0.01" else ("status is now QUOTED", "QUOTED")
        t.check(f"labor cost {value}", f"{t.flash()} / status {status(3)}", want[0] in t.flash() and status(3) == want[1])
    t.end()

    t.start("TC-04"); t.go("/requests/5"); t.direct("/requests/5/repair/start", repair_notes=""); t.shot("repair_before_acceptance_rejected")
    t.check("message", t.flash(), "Rejected: FR-06: repair cannot start before the quote is accepted" in t.flash())
    n = sql("SELECT COUNT(*) AS n FROM repair WHERE request_id = 5")[0]["n"]
    t.check("repair rows / status of request 5", f"{n} / {status(5)}", n == 0 and status(5) == "QUOTED"); t.end()

    t.start("TC-05"); t.go("/requests/5"); p.click("text=Customer declines"); t.shot("request_closed_declined")
    t.check("status of request 5", status(5), status(5) == "CLOSED_DECLINED")
    t.go("/reports/technician?technician_id=1"); t.shot("technician_report"); body = p.inner_text("main")
    t.check("technician report", f"count {t.count()}, #5 listed: {'#5' in body}", t.count() == 2 and "#5" not in body)
    t.go("/reports/pending-quotes"); t.shot("pending_quotes"); t.check("pending quotes", f"count {t.count()}", t.count() == 2); t.end()

    t.start("TC-06"); t.go("/reports/technician?technician_id=1"); t.shot("technician_report"); body = p.inner_text("main")
    t.check("technician report", f"count {t.count()}", t.count() == 3 and all(x in body for x in ("#8", "#5", "#3")) and "#10" not in body and "#12" not in body)
    t.go("/reports/pending-quotes"); t.shot("pending_quotes"); t.check("pending quotes", f"count {t.count()}", t.count() == 3); t.end()

    t.start("TC-07"); t.go("/requests/new"); p.select_option("#customer_id", "2"); p.select_option("#device_id", "4")
    p.fill("#fault_description", "Door does not lock"); p.click("button[type=submit]"); seen = [status(13)]
    p.select_option("#coordinator_id", "1"); p.select_option("#technician_id", "3"); p.click("text=Assign >> nth=-1"); seen.append(status(13))
    p.fill("#inspection_notes", "Lock switch broken"); p.fill("#labor_cost", "300"); p.fill("#parts_cost", "250"); p.click("main form button"); seen.append(status(13))
    p.click("text=Customer accepts"); p.fill("#repair_notes", "Replacing switch"); p.click("main form button"); seen.append(status(13)); t.shot("in_repair")
    p.click("text=Mark repair completed"); seen.append(status(13)); p.click("text=Device returned to customer"); seen.append(status(13)); t.shot("returned")
    total = sql("SELECT total_amount AS a FROM quote WHERE request_id = 13")[0]["a"]
    t.check("status sequence", " > ".join(seen), seen == ["SUBMITTED", "ASSIGNED", "QUOTED", "IN_REPAIR", "REPAIR_COMPLETED", "RETURNED"])
    t.check("total amount", total, str(total) == "550.00"); t.end()

    # -------------------------------------------------------- new module
    t.start("TC-08", CALM + [QUOTE.format("INTERVAL 4 DAY", 1)]); t.go("/"); t.shot("dashboard_alert"); body = p.inner_text("main")
    t.check("alerts on dashboard", t.alerts(), t.alerts() == 1 and "Quote #1 for request #5" in body); t.end()

    t.start("TC-09", CALM + [QUOTE.format("INTERVAL 3 DAY + INTERVAL 1 MINUTE", 1)]); t.go("/"); t.shot("3_days_minus_1_minute_no_alert")
    t.check("3 days - 1 minute", f"{t.alerts()} alerts", t.alerts() == 0)
    sql(QUOTE.format("INTERVAL 3 DAY - INTERVAL 1 MINUTE", 1)); t.go("/"); t.shot("3_days_plus_1_minute_alert")
    t.check("3 days + 1 minute", f"{t.alerts()} alert", t.alerts() == 1); t.end()

    t.start("TC-10", CALM + [QUOTE.format("INTERVAL 4 DAY", 1), QUOTE.format("INTERVAL 4 DAY", 2)]); t.go("/alerts"); t.shot("before_decision_2_alerts"); a = t.alerts()
    t.go("/requests/5"); p.click("text=Customer accepts"); t.go("/alerts"); t.shot("after_decision_1_alert"); body = p.inner_text("main")
    t.check("alerts before and after the decision", f"{a} -> {t.alerts()}", a == 2 and t.alerts() == 1 and "Quote #1 " not in body and "Quote #2 " in body); t.end()

    t.start("TC-11", CALM + [REPAIR.format("INTERVAL 6 DAY")]); t.go("/alerts"); a = t.alerts(); t.shot("6_days_no_alert")
    sql(REPAIR.format("INTERVAL 8 DAY")); t.go("/alerts"); b = t.alerts(); t.shot("8_days_alert")
    t.go("/requests/8"); p.click("text=Mark repair completed"); t.go("/alerts"); c = t.alerts(); t.shot("completed_no_alert")
    t.check("alerts at 6 days, 8 days, after completion", f"{a}, {b}, {c}", (a, b, c) == (0, 1, 0))
    t.check("status of request 8", status(8), status(8) == "REPAIR_COMPLETED"); t.end()

    t.start("TC-12")
    for v in ("0", "366", "abc", "\u00b3", ""):
        save_threshold(t, v)
        if v in ("0", "366"):
            t.shot(f"{v}_rejected")
        t.check(f"input '{v}'", f"{t.flash()[:28]}... stored {threshold()}", "Rejected: FR-11" in t.flash() and threshold() == 3)
    for v in ("1", "365"):
        save_threshold(t, v); t.shot(f"{v}_accepted"); t.check(f"input '{v}'", t.flash(), f"set to {v} days" in t.flash() and threshold() == int(v))
    t.end()

    t.start("TC-13", CALM + [QUOTE.format("INTERVAL 4 DAY", 1)]); t.go("/alerts"); a = t.alerts(); t.shot("threshold_3_alert")
    save_threshold(t, "10"); t.go("/alerts"); b = t.alerts(); t.shot("threshold_10_no_alert")
    save_threshold(t, "3"); t.go("/alerts"); c = t.alerts(); t.shot("threshold_3_again_alert")
    t.check("alerts with threshold 3, 10, 3", f"{a}, {b}, {c}", (a, b, c) == (1, 0, 1)); t.end()

    t.start("TC-14", CALM); t.go("/alerts"); t.shot("no_active_alerts"); body = p.inner_text("main")
    t.check("Alerts page", f"count {t.alerts()}, 'No active alerts.' shown: {'No active alerts.' in body}", t.alerts() == 0 and "No active alerts." in body)
    t.go("/"); t.shot("dashboard_without_banner"); n = p.locator("#alert-banner").count(); t.check("banner on dashboard", n, n == 0); t.end()

    # ------------------------------------------------- retests of defects
    t.start("TC-15"); before = requests_total(); t.go("/requests/new"); p.select_option("#device_id", "new"); p.fill("#device_type", "Laptop"); p.fill("#model", "X1")
    p.fill("#fault_description", "Does not start"); p.click("button[type=submit]"); t.shot("empty_brand_and_serial_rejected")
    t.check("message", t.flash(), "Rejected: FR-01" in t.flash()); t.check("requests in database", f"{before} -> {requests_total()}", before == requests_total()); t.end()

    t.start("TC-16"); t.go("/requests/1"); t.direct("/requests/1/decision", decision="ACCEPTED"); t.shot("decision_without_quote_rejected")
    t.check("decision without quote", t.flash(), "Rejected:" in t.flash() and "Quote accepted" not in t.flash())
    t.go("/requests/1"); t.direct("/requests/1/repair/complete", repair_notes=""); t.shot("complete_without_repair_rejected")
    t.check("completion without repair", t.flash(), "Rejected:" in t.flash() and "Repair completed" not in t.flash()); t.end()

    t.start("TC-17"); before = requests_total(); t.go("/requests/new"); p.select_option("#customer_id", "1"); p.select_option("#device_id", "3")
    p.fill("#fault_description", "Does not start"); p.click("button[type=submit]"); t.shot("other_customers_device_rejected")
    t.check("message", t.flash(), "Rejected: FR-01" in t.flash()); t.check("requests in database", f"{before} -> {requests_total()}", before == requests_total()); t.end()

    t.start("TC-18"); q = "SELECT returned_at AS r FROM service_request WHERE request_id = 10"; a = sql(q)[0]["r"]
    t.go("/requests/10"); t.direct("/requests/10/return"); t.shot("second_return_rejected"); b = sql(q)[0]["r"]
    t.check("message", t.flash(), "Rejected:" in t.flash()); t.check("return date before / after", f"{a} / {b}", a == b); t.end()

    t.start("TC-19"); save_threshold(t, "9" * 5000); t.shot("5000_digits_rejected")
    t.check("message / stored threshold", f"{t.flash()[:60]}... / {threshold()}", "Rejected: FR-11" in t.flash() and threshold() == 3); t.end()

    t.start("TC-20", CALM + [REPAIR.format("INTERVAL 7 DAY + INTERVAL 1 MINUTE")]); t.go("/alerts"); a = t.alerts(); t.shot("7_days_minus_1_minute_no_alert")
    sql(REPAIR.format("INTERVAL 7 DAY - INTERVAL 1 MINUTE")); t.go("/alerts"); b = t.alerts(); t.shot("7_days_plus_1_minute_alert")
    t.check("alerts at 7 days - 1 minute, 7 days + 1 minute", f"{a}, {b}", (a, b) == (0, 1)); t.end()


def main():
    rebuild()
    server = subprocess.Popen([sys.executable, "app/app.py"], cwd=ROOT, env={**os.environ, "TSR_PORT": PORT},
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(2)
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            t = Run(browser.new_page(viewport={"width": 1200, "height": 640}))
            run_all(t)
            version = browser.version
            browser.close()
    finally:
        server.terminate()
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    ok = sum(r["verdict"] == "PASS" for r in t.results)
    out = [f"TSR test cases executed in the browser (Chromium {version})", f"Date: {datetime.now():%Y-%m-%d %H:%M:%S}",
           f"Git commit: {commit}", f"MySQL: {sql('SELECT VERSION() AS v')[0]['v']}", "-" * 60]
    for r in t.results:
        out.append(f"{r['id']}  {r['verdict']}")
        out += [f"    {what}: {actual}  [{'ok' if good else 'NOT AS EXPECTED'}]" for what, actual, good in r["checks"]]
        out.append("    screenshots: " + ", ".join(r["shots"]))
    out += ["-" * 60, f"{ok} PASS, {len(t.results) - ok} FAIL, 0 BLOCKED"]
    (ROOT / "evidence" / "ui_test_run.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
    (ROOT / "evidence" / "ui_test_run.json").write_text(json.dumps(t.results, indent=1, ensure_ascii=False), encoding="utf-8")
    print("\n".join(out))


if __name__ == "__main__":
    main()
