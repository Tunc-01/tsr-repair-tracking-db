"""TSR - Technical Service and Repair Tracking System (web application).

Implements the midterm functional requirements FR-01 to FR-08 on top of the
MySQL schema in sql/schema.sql. Business rules are enforced by the database
(CHECK constraints and triggers); the application shows their messages.
"""
import os
import re
import secrets
from decimal import Decimal, InvalidOperation

import pymysql
from flask import Flask, flash, g, redirect, render_template, request, url_for

try:  # running as a package (tests) or as a script (python app/app.py)
    from . import db
except ImportError:  # pragma: no cover
    import db

OPEN_STATUSES = ("SUBMITTED", "ASSIGNED", "QUOTED", "IN_REPAIR", "REPAIR_COMPLETED")
ALL_STATUSES = OPEN_STATUSES + ("RETURNED", "CLOSED_DECLINED")


def create_app():
    app = Flask(__name__)
    # signs the message cookie; random per start unless set, so no secret is stored in the code
    app.config["SECRET_KEY"] = os.environ.get("TSR_SECRET_KEY") or secrets.token_hex(16)
    app.config["EXTRA_NAV"] = [("Alerts", "alerts"), ("Alert settings", "alert_settings")]

    # ------------------------------------------------------------------ db
    def conn():
        if "conn" not in g:
            g.conn = db.connect()
        return g.conn

    @app.teardown_appcontext
    def close_conn(_exc):
        c = g.pop("conn", None)
        if c is not None:
            c.close()

    def query(sql, args=None, one=False):
        with conn().cursor() as cur:
            cur.execute(sql, args)
            rows = cur.fetchall()
        conn().commit()  # end the read transaction so later reads see new data
        return (rows[0] if rows else None) if one else rows

    def run_write(statements, success_message):
        """Run one or more writes in a single transaction.

        statements: list of (sql, args). On any database error the
        transaction is rolled back and the database's message is flashed.
        Returns True on success.
        """
        c = conn()
        try:
            with c.cursor() as cur:
                for sql, args in statements:
                    affected = cur.execute(sql, args)
                    if sql.lstrip().upper().startswith("UPDATE") and affected == 0:
                        # SR-02: nothing matched, so do not report success
                        c.rollback()
                        flash("Rejected: no matching record in the required state; nothing was changed.",
                              "error")
                        return False
            c.commit()
            flash(success_message, "success")
            return True
        except pymysql.MySQLError as exc:
            c.rollback()
            flash("Rejected: " + db.error_message(exc), "error")
            return False

    # ------------------------------------------------------------- helpers
    def parse_money(value, field):
        try:
            amount = Decimal((value or "").strip())
        except InvalidOperation:
            flash(f"Rejected: {field} must be a number.", "error")
            return None
        if not amount.is_finite():
            flash(f"Rejected: {field} must be a number.", "error")
            return None
        return amount

    def get_request(request_id):
        return query(
            """SELECT sr.*, c.full_name AS customer, c.phone,
                      d.device_type, d.brand, d.model, d.serial_number,
                      t.full_name AS technician, co.full_name AS coordinator
               FROM service_request sr
               JOIN device d ON d.device_id = sr.device_id
               JOIN customer c ON c.customer_id = d.customer_id
               LEFT JOIN technician t ON t.technician_id = sr.technician_id
               LEFT JOIN coordinator co ON co.coordinator_id = sr.coordinator_id
               WHERE sr.request_id = %s""",
            (request_id,), one=True)

    @app.context_processor
    def inject_common():
        return {"app_extra_nav": app.config.get("EXTRA_NAV", [])}

    # --------------------------------------------------------------- pages
    @app.route("/")
    def dashboard():
        counts = {s: 0 for s in ALL_STATUSES}
        for row in query("SELECT status, COUNT(*) AS n FROM service_request GROUP BY status"):
            counts[row["status"]] = row["n"]
        return render_template("dashboard.html", counts=counts,
                               open_statuses=OPEN_STATUSES, alerts=active_alerts())

    @app.route("/requests")
    def request_list():
        rows = query(
            """SELECT sr.request_id, sr.status, sr.created_at, sr.fault_description,
                      c.full_name AS customer, CONCAT(d.brand, ' ', d.model) AS device,
                      t.full_name AS technician
               FROM service_request sr
               JOIN device d ON d.device_id = sr.device_id
               JOIN customer c ON c.customer_id = d.customer_id
               LEFT JOIN technician t ON t.technician_id = sr.technician_id
               ORDER BY sr.request_id DESC""")
        return render_template("requests.html", rows=rows)

    # FR-01: open a service request
    @app.route("/requests/new", methods=["GET", "POST"])
    def request_new():
        customers = query("SELECT customer_id, full_name, phone FROM customer ORDER BY full_name")
        devices = query(
            """SELECT d.device_id, d.customer_id, d.brand, d.model, d.serial_number, c.full_name AS customer
               FROM device d JOIN customer c ON c.customer_id = d.customer_id
               ORDER BY c.full_name, d.brand""")
        if request.method == "POST":
            fault = (request.form.get("fault_description") or "").strip()
            device_id = request.form.get("device_id") or ""
            if not fault:
                flash("Rejected: FR-01: a fault description is required.", "error")
                return render_template("request_new.html", customers=customers,
                                       devices=devices, form=request.form), 400
            if device_id == "new":
                missing = [label for field, label in (("device_type", "type"), ("brand", "brand"),
                                                      ("model", "model"), ("serial_number", "serial number"))
                           if not (request.form.get(field) or "").strip()]
                if missing:  # SR-01: FR-01 requires all four device values
                    flash("Rejected: FR-01: a new device needs " + ", ".join(missing) + ".", "error")
                    return render_template("request_new.html", customers=customers,
                                           devices=devices, form=request.form), 400
            owner = next((str(d["customer_id"]) for d in devices if str(d["device_id"]) == device_id), None)
            if owner is not None and owner != request.form.get("customer_id"):  # ET-01
                flash("Rejected: FR-01: the selected device does not belong to the selected customer.", "error")
                return render_template("request_new.html", customers=customers,
                                       devices=devices, form=request.form), 400
            c = conn()
            try:
                with c.cursor() as cur:
                    if device_id == "new":
                        cur.execute(
                            """INSERT INTO device (customer_id, device_type, brand, model, serial_number)
                               VALUES (%s, %s, %s, %s, %s)""",
                            (request.form.get("customer_id"),
                             (request.form.get("device_type") or "").strip(),
                             (request.form.get("brand") or "").strip(),
                             (request.form.get("model") or "").strip(),
                             (request.form.get("serial_number") or "").strip()))
                        device_id = cur.lastrowid
                    cur.execute(
                        "INSERT INTO service_request (device_id, fault_description) VALUES (%s, %s)",
                        (device_id, fault))
                    new_id = cur.lastrowid
                c.commit()
            except pymysql.MySQLError as exc:
                c.rollback()
                flash("Rejected: " + db.error_message(exc), "error")
                return render_template("request_new.html", customers=customers,
                                       devices=devices, form=request.form), 400
            flash(f"Service request #{new_id} opened with status SUBMITTED.", "success")
            return redirect(url_for("request_detail", request_id=new_id))
        return render_template("request_new.html", customers=customers,
                               devices=devices, form={})

    @app.route("/requests/<int:request_id>")
    def request_detail(request_id):
        sr = get_request(request_id)
        if sr is None:
            return render_template("not_found.html", what=f"Service request #{request_id}"), 404
        quote = query("SELECT * FROM quote WHERE request_id = %s", (request_id,), one=True)
        repair = query("SELECT * FROM repair WHERE request_id = %s", (request_id,), one=True)
        coordinators = query("SELECT coordinator_id, full_name FROM coordinator ORDER BY full_name")
        technicians = query(
            "SELECT technician_id, full_name, specialty FROM technician WHERE is_active = TRUE ORDER BY full_name")
        return render_template("request_detail.html", sr=sr, quote=quote, repair=repair,
                               coordinators=coordinators, technicians=technicians)

    # FR-02: assign to an active technician
    @app.route("/requests/<int:request_id>/assign", methods=["POST"])
    def request_assign(request_id):
        run_write([(
            """UPDATE service_request
               SET status = 'ASSIGNED', coordinator_id = %s, technician_id = %s, assigned_at = NOW()
               WHERE request_id = %s""",
            (request.form.get("coordinator_id"), request.form.get("technician_id"), request_id))],
            f"Request #{request_id} assigned.")
        return redirect(url_for("request_detail", request_id=request_id))

    # FR-03: inspection notes and quote
    @app.route("/requests/<int:request_id>/quote", methods=["POST"])
    def request_quote(request_id):
        notes = (request.form.get("inspection_notes") or "").strip()
        labor = parse_money(request.form.get("labor_cost"), "Labor cost")
        parts = parse_money(request.form.get("parts_cost") or "0", "Parts cost")
        if not notes:
            flash("Rejected: FR-03: inspection notes are required.", "error")
        elif labor is not None and parts is not None:
            run_write([(
                """INSERT INTO quote (request_id, inspection_notes, labor_cost, parts_cost)
                   VALUES (%s, %s, %s, %s)""", (request_id, notes, labor, parts))],
                f"Quote created for request #{request_id}; status is now QUOTED.")
        return redirect(url_for("request_detail", request_id=request_id))

    # FR-04 / FR-05: customer decision
    @app.route("/requests/<int:request_id>/decision", methods=["POST"])
    def request_decision(request_id):
        decision = request.form.get("decision")
        if decision not in ("ACCEPTED", "DECLINED"):
            flash("Rejected: FR-04: the decision must be ACCEPTED or DECLINED.", "error")
        else:
            run_write([(
                "UPDATE quote SET decision = %s, decided_at = NOW() WHERE request_id = %s AND decision = 'PENDING'",
                (decision, request_id))], f"Quote {decision.lower()} for request #{request_id}.")
        return redirect(url_for("request_detail", request_id=request_id))

    # FR-06: start repair (only after acceptance)
    @app.route("/requests/<int:request_id>/repair/start", methods=["POST"])
    def repair_start(request_id):
        run_write([(
            "INSERT INTO repair (request_id, repair_notes) VALUES (%s, %s)",
            (request_id, (request.form.get("repair_notes") or "").strip() or None))],
            f"Repair started for request #{request_id}; status is now IN_REPAIR.")
        return redirect(url_for("request_detail", request_id=request_id))

    # FR-07: complete repair
    @app.route("/requests/<int:request_id>/repair/complete", methods=["POST"])
    def repair_complete(request_id):
        run_write([(
            """UPDATE repair SET completed_at = NOW(),
                      repair_notes = COALESCE(NULLIF(%s, ''), repair_notes)
               WHERE request_id = %s AND completed_at IS NULL""",
            ((request.form.get("repair_notes") or "").strip(), request_id))],
            f"Repair completed for request #{request_id}.")
        return redirect(url_for("request_detail", request_id=request_id))

    # FR-07: return the device
    @app.route("/requests/<int:request_id>/return", methods=["POST"])
    def request_return(request_id):
        run_write([(
            # ET-02: a recorded return date is never overwritten
            """UPDATE service_request SET status = 'RETURNED', returned_at = NOW()
               WHERE request_id = %s AND returned_at IS NULL""",
            (request_id,))], f"Device of request #{request_id} returned to the customer.")
        return redirect(url_for("request_detail", request_id=request_id))

    # FR-08(a): open requests of a selected technician (midterm Query 1)
    @app.route("/reports/technician")
    def report_technician():
        technicians = query("SELECT technician_id, full_name FROM technician ORDER BY technician_id")
        technician_id = request.args.get("technician_id", type=int) or 1
        rows = query(
            """SELECT sr.request_id, t.full_name AS technician, c.full_name AS customer,
                      CONCAT(d.brand, ' ', d.model) AS device, sr.fault_description,
                      sr.status, sr.assigned_at
               FROM service_request sr
               JOIN technician t ON t.technician_id = sr.technician_id
               JOIN device d ON d.device_id = sr.device_id
               JOIN customer c ON c.customer_id = d.customer_id
               WHERE sr.technician_id = %s
                 AND sr.status IN ('SUBMITTED','ASSIGNED','QUOTED','IN_REPAIR','REPAIR_COMPLETED')
               ORDER BY sr.assigned_at""", (technician_id,))
        return render_template("report_technician.html", rows=rows,
                               technicians=technicians, technician_id=technician_id)

    # FR-08(b): quotes awaiting a customer decision (midterm Query 2)
    @app.route("/reports/pending-quotes")
    def report_pending_quotes():
        rows = query(
            """SELECT q.quote_id, sr.request_id, c.full_name AS customer, c.phone AS customer_phone,
                      CONCAT(d.brand, ' ', d.model) AS device, t.full_name AS technician,
                      q.total_amount AS total_try, q.created_at AS quoted_at
               FROM quote q
               JOIN service_request sr ON sr.request_id = q.request_id
               JOIN device d ON d.device_id = sr.device_id
               JOIN customer c ON c.customer_id = d.customer_id
               JOIN technician t ON t.technician_id = sr.technician_id
               WHERE q.decision = 'PENDING'
               ORDER BY q.created_at""")
        return render_template("report_pending.html", rows=rows)

    # ------------------------------------------------ new module: alerts
    def active_alerts():
        """FR-09 / FR-10: evaluate the alert rules on the current data."""
        return query("SELECT * FROM v_active_alert ORDER BY since")

    @app.route("/alerts")
    def alerts():
        return render_template("alerts.html", alerts=active_alerts(),
                               rules=query("SELECT * FROM alert_rule ORDER BY rule_code"))

    # FR-11: change a threshold (whole days, 1-365)
    @app.route("/settings/alerts", methods=["GET", "POST"])
    def alert_settings():
        if request.method == "POST":
            rule_code = request.form.get("rule_code", "")
            raw = (request.form.get("threshold_days") or "").strip()
            if not re.fullmatch(r"[0-9]{1,3}", raw) or not 1 <= int(raw) <= 365:  # SR-03, ET-03
                flash(f"Rejected: FR-11: the threshold must be a whole number of days from 1 to 365 (got '{raw[:20]}').",
                      "error")
            else:
                c = conn()
                try:
                    with c.cursor() as cur:
                        changed = cur.execute(
                            "UPDATE alert_rule SET threshold_days = %s WHERE rule_code = %s",
                            (int(raw), rule_code))
                    c.commit()
                    if changed or query("SELECT 1 FROM alert_rule WHERE rule_code = %s", (rule_code,)):
                        flash(f"Threshold of {rule_code} set to {int(raw)} days.", "success")
                    else:
                        flash(f"Rejected: unknown alert rule '{rule_code}'.", "error")
                except pymysql.MySQLError as exc:
                    c.rollback()
                    flash("Rejected: " + db.error_message(exc), "error")
            return redirect(url_for("alert_settings"))
        return render_template("alert_settings.html",
                               rules=query("SELECT * FROM alert_rule ORDER BY rule_code"))

    return app


app = create_app()

if __name__ == "__main__":  # pragma: no cover
    app.run(host="127.0.0.1", port=int(os.environ.get("TSR_PORT", "5050")), debug=False)
