# TSR: Technical Service and Repair Tracking

A MySQL 8 database and Flask web application for a technical service shop: customers bring faulty devices, a coordinator assigns each request to a technician, the technician prepares a quote, and the repair starts only after the customer accepts it.

Built as an individual project for **SE 342 Software Validation and Testing** (Maltepe University, Software Engineering):

- **Midterm (December 2026):** requirements, Jira plan, UML, ERD and the MySQL database with business-rule triggers (described below).
- **Final (29 December 2026):** a working web application implementing all midterm requirements FR-01 to FR-08, a new **rule-based alerts module** (FR-09 to FR-11), static review, 20 test cases (automated and executed in the browser) and defect tracking in Jira. See [Final: web application](#final-web-application).

## Links

| | |
|---|---|
| GitHub repository | https://github.com/Tunc-01/tsr-repair-tracking-db |
| Jira project TSR (all issues) | https://tuncirkorucu01.atlassian.net/jira/software/projects/TSR/list |
| Jira board | https://tuncirkorucu01.atlassian.net/jira/software/projects/TSR/boards/34 |
| Jira export, readable without an account | `docs/jira_final.md` (final), `docs/jira_plan.md` (midterm) |

## Final: web application

### Run it

Requires a local MySQL server 8.0.16+ and Python 3.8+. The application and its tests were run on MySQL 8.0.46; the midterm schema was also verified on 8.4.0.

**macOS / Linux**

```bash
bash run_app.sh                                              # MySQL user root without password
TSR_DB_USER=myuser TSR_DB_PASSWORD='...' bash run_app.sh     # another account
```

The script installs `flask` and `pymysql` if missing, creates a fresh demo database `tsr_app` from `sql/schema.sql` and `sql/seed.sql`, and serves the app at **http://127.0.0.1:5050**.

**Windows (or step by step)** – the setup scripts create the database `tsr_db`:

```bat
pip install -r requirements.txt
mysql -u root -p < sql/schema.sql
mysql -u root -p < sql/seed.sql
set TSR_DB=tsr_db
set TSR_DB_PASSWORD=your_mysql_password
python app/app.py
```

Then open http://127.0.0.1:5050. `sql/schema.sql` drops and recreates the database it creates.

Settings (environment variables): `TSR_DB`, `TSR_DB_USER`, `TSR_DB_PASSWORD`, `TSR_DB_SOCKET`, `TSR_DB_HOST`, `TSR_DB_PORT`, `TSR_PORT`. No password or key is stored in the code.

### Pages

| Page | Requirement |
|---|---|
| Dashboard: requests by status, active alert banner | FR-08, FR-09, FR-10 |
| Requests list and request detail with the next allowed step | FR-01 to FR-07 |
| New request (existing or new device) | FR-01 |
| Technician report (open requests of a technician) | FR-08(a) |
| Pending quotes | FR-08(b) |
| Alerts (active alerts, empty state with count 0) | FR-09, FR-10 |
| Alert settings (thresholds 1 to 365 days) | FR-11 |

### New module: rule-based alerts (Option 3)

| Rule | Condition | Default |
|---|---|---|
| `QUOTE_PENDING` (FR-09) | a quote has been PENDING for at least N days | 3 days |
| `REPAIR_OVERDUE` (FR-10) | a repair has been IN_REPAIR for at least N days without completion | 7 days |

Thresholds are stored in the table `alert_rule` (CHECK 1–365); the view `v_active_alert` evaluates both rules on the current quote and repair data, so an alert appears or disappears as soon as the data or a threshold changes (FR-11).

### Tests

```bash
pip install -r requirements.txt
python3 -m pytest               # 20 test cases, TC-01 to TC-20
bash scripts/run_tests.sh NAME  # same, with a log in evidence/test_run_NAME.txt
python3 scripts/ui_test_run.py  # same 20 cases in a real browser, screenshots in evidence/ui (needs Playwright)
```

Each test rebuilds its database (`tsr_test`, in the browser run `tsr_ui`) from `sql/schema.sql` and `sql/seed.sql` first, so every run starts from the same data.

| Run | Log in `evidence/` | Result |
|---|---|---|
| Before the module (TC-01 to TC-07) | `test_run_v1_baseline_before_module.txt` | 7 PASS |
| After the module, before the review fixes | `test_run_v2_module_before_review_fixes.txt` | 13 PASS, 3 FAIL |
| After the review fixes | `test_run_v2_final_after_fixes.txt`, `test_run_v2_submission_check.txt` | 16 PASS |
| New tests from the exploratory session, before the fixes | `test_run_v3_exploratory_before_fixes.txt` | 17 PASS, 3 FAIL |
| **Final code** | `test_run_v3_final_after_fixes.txt` | **20 PASS** |
| **Final code, in the browser** | `ui_test_run.txt`, `ui/TC-*.png` | **20 PASS** |
| Midterm database checks on the final schema | `db_regression_integrity.txt`, `db_regression_performance.txt` | 12 of 12 invalid operations rejected; queries < 1 s |

The six defects found on the way (TSR-35 to TSR-40) are fixed and retested. The static review is in `docs/static_review_final.md`.

## Highlights

- **Business rules live in the database.** Nine triggers implement the request workflow as a state machine. For example, a repair cannot start until the quote is accepted, and a declined quote closes the request.
- **Integrity by design:** primary, foreign and unique keys, eight CHECK constraints and a generated column for the quote total.
- **Tested:** 12 invalid operations, each of which must be rejected. All 12 are rejected.
- **Measured:** both reporting queries run on 10,012 requests in **5.81 ms** and **14.5 ms** (EXPLAIN ANALYZE), well under the 1 s target.
- **Traceable:** every requirement maps to a use case, sequence steps, database objects, tests and Jira items.
- **Statically reviewed:** a checklist-based inspection of the first version found 3 defects, all fixed before delivery.

## Request workflow

<img src="diagrams/status_flow.png" alt="Status flow: SUBMITTED to ASSIGNED to QUOTED; then IN_REPAIR, REPAIR_COMPLETED and RETURNED if the customer accepts, or CLOSED_DECLINED if the customer declines" width="380">

Any other transition (for example QUOTED → RETURNED) is rejected by the trigger `trg_request_bu_transition`.

| Status | Meaning | Open? |
|---|---|---|
| SUBMITTED | Request opened by the customer, not assigned yet | Open |
| ASSIGNED | Assigned to a technician, waiting for inspection | Open |
| QUOTED | Quote prepared, waiting for the customer's decision | Open |
| IN_REPAIR | Quote accepted, repair in progress | Open |
| REPAIR_COMPLETED | Repair finished, device not yet returned | Open |
| RETURNED | Device returned to the customer | Closed |
| CLOSED_DECLINED | Customer declined the quote; closed without repair | Closed |

## Design

### Entity–relationship diagram

![ERD with seven tables: customer, device, coordinator, technician, service_request, quote and repair](diagrams/erd.png)

### Use case diagram

![Use case diagram with three actors and nine use cases](diagrams/use_case_diagram.png)

### Sequence diagram (accept and decline paths)

![Sequence diagram from opening a request to the customer's decision](diagrams/sequence_diagram.png)

## Repository structure

| Path | Content |
|---|---|
| `sql/schema.sql` | Creates the database `tsr_db`: tables, keys, constraints, indexes and 9 business-rule triggers |
| `sql/seed.sql` | Sample data loaded by walking through the real workflow (12 requests covering all 7 statuses) |
| `sql/queries.sql` | Query 1: open requests of a selected technician · Query 2: quotes awaiting a customer decision |
| `sql/integrity_tests.sql` | 12 invalid operations that must be rejected (NFR-01) |
| `sql/perf_test.sql` | Performance test on 10,000 extra requests with EXPLAIN ANALYZE, rolled back afterwards (NFR-02) |
| `outputs/` | Captured outputs of the queries and tests |
| `diagrams/` | ERD, use case, sequence and status flow diagrams (PNG, with Mermaid or SVG sources) |
| `docs/requirements.md` | Scope, assumptions, functional and non-functional requirements, traceability matrix |
| `docs/jira_plan.md` | Scrum plan: 23 work items (4 epics, 6 stories, 13 tasks) in 3 sprints, linked to requirements |
| `docs/static_review.md` | Static review methods and the inspection record (3 findings with fixes) |
| `docs/presentation.pdf` | The 5-slide midterm presentation (PDF) |
| `app/` | Flask web application (`app.py`, `db.py`, templates, styles) |
| `tests/` | Automated test cases TC-01 to TC-20 (pytest) |
| `evidence/` | Test logs of every run, screenshots per Test ID (`ui/`), screenshots of defects before their fix |
| `docs/static_review_final.md` | Static review of the final code (checklist, findings SR-01 to SR-03) |
| `docs/final_report.pdf` | Final examination report |
| `docs/jira_final.md` | Export of the Jira work of the final (TSR-24 to TSR-40) with acceptance criteria and retest comments |
| `run_app.sh`, `scripts/run_tests.sh`, `scripts/ui_test_run.py` | Start the app; run the tests with a log; run the tests in the browser |
| `video/` | Demonstration video: running application, alerts module, TC-08, TC-10, TC-12, TC-13, TC-17 (2 min 34 s, captions) |

## How to run the midterm SQL scripts

Requires MySQL 8.0.16 or later (CHECK constraints and triggers). Developed and tested on MySQL 8.4.0.

Run from the `sql/` folder. `schema.sql` drops and re-creates the database `tsr_db`, so it runs on an empty server.

```bash
mysql -u root < schema.sql                       # 1. database, tables, constraints, triggers
mysql -u root < seed.sql                         # 2. sample data
mysql -u root -t < queries.sql                   # 3. the two reporting queries
mysql -u root -t --force < integrity_tests.sql   # 4. every statement must fail (NFR-01)
mysql -u root -t < perf_test.sql                 # 5. performance test, rolled back (NFR-02)
```

To run Query 1 for another technician, change `SET @technician_id = 1;` in `queries.sql`.

## Midterm database results (MySQL 8.4.0)

- `schema.sql` and `seed.sql`: **0 errors** (NFR-03).
- Query 1 (technician 1): **3 open requests** (#8 IN_REPAIR, #5 QUOTED, #3 ASSIGNED); closed requests are excluded.
- Query 2: **3 quotes awaiting a decision** (2,050.00 / 3,700.00 / 1,650.00 TRY).
- `integrity_tests.sql`: **12 of 12** invalid operations rejected; data unchanged afterwards (NFR-01).
- `perf_test.sql` on 10,012 requests: Query 1 **5.81 ms**, Query 2 **14.5 ms**, target under 1,000 ms (NFR-02).

## Use of an LLM

An LLM (Claude) was used to draft requirements, diagrams and SQL. Every output was checked: the SQL was executed on MySQL 8.4.0 and its results were compared with the expected rows in `seed.sql`, and the integrity tests show that each business rule is actually enforced. The static review found three defects in the first versions, which were corrected (see `docs/static_review.md`).

## Author

Tunç İrkörücü, Software Engineering student at Maltepe University.
