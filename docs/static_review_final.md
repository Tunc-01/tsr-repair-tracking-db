# Static Review Record — Final Examination (TSR application and alerts module)

**Method:** checklist-based inspection (the inspection type covered in class), performed by reading the code and the changed design **without executing them**.
**Reviewed version:** commit `5db2188` — `app/app.py`, `app/templates/*`, `sql/schema.sql` (alert_rule table and v_active_alert view), requirements FR-09 to FR-11 (Jira TSR-25, TSR-26, TSR-27).
**Origin of the code:** generated with LLM assistance (Claude). **Who inspected it:** the checklist was also applied with LLM assistance; every finding was then checked independently by a test that failed on the reviewed version and passed after the fix. Jira task: TSR-32.

## Checklist and results

| Check | Question | Where it was checked | Result |
|---|---|---|---|
| CR-1 SQL injection | Is every SQL statement built with bound parameters, never with string concatenation of user input? | every `cur.execute(...)` in `app/app.py` (lines 40, 56, 135, 144, 296) | **Pass.** All statements use `%s` parameters. |
| CR-2 Feedback after writes | Does every write report success only if a row was really changed, and roll back on error? | `run_write` (app.py 45–63), `request_decision` (200–208), `repair_complete` (221–228) | **Finding SR-02.** |
| CR-3 Input validation | Are required user inputs validated before they reach the database? | `request_new` (app.py 118–153), new-device fields | **Finding SR-01.** |
| CR-4 Requirement conformance of the alert rules | Do the view conditions match "at least N days" in FR-09 and FR-10 and use one clock? | `sql/schema.sql` lines 337 and 349 | **Pass.** `created_at <= NOW() - INTERVAL N DAY` is inclusive ("at least"); both sides use the database clock. |
| CR-5 Re-evaluation | Are alerts recomputed when the data changes (FR-09 AC3, FR-10 AC3)? | `active_alerts` (app.py 274–276) | **Pass.** The view is queried on every page load; nothing is cached. |
| CR-6 Threshold validation | Does the application accept exactly the whole numbers 1–365 (FR-11) without crashing? | `alert_settings` (app.py 285–308), `ck_alert_threshold` (schema.sql 320) | **Finding SR-03.** |

## Findings

| ID | Jira defect | Severity | Location | Finding | Fix |
|---|---|---|---|---|---|
| SR-01 | TSR-35 | Major | app.py 134–142 (FR-01, TSR-28) | A new device is inserted without checking that type, brand, model and serial number are filled in. The columns are `NOT NULL`, but an empty string passes, so a request can be opened for a device with an empty serial number. FR-01 requires these four values. | Reject the form when any new-device field is empty (message "FR-01: ..."). Covered by test TC-15. |
| SR-02 | TSR-36 | Minor | app.py 56–58, 206, 223 (FR-04, FR-07, TSR-28) | `run_write` reports success even when the UPDATE changed no row, e.g. a decision posted for a request without a quote, or "complete repair" posted twice. The user is told the step succeeded although nothing happened. | Count the changed rows; report "Rejected: ... no matching record in the required state" when it is 0. Covered by test TC-16. |
| SR-03 | TSR-37 | Minor | app.py 289 (FR-11, TSR-27) | `str.isdigit()` is also true for characters such as "³" or "١", which `int()` cannot convert, so such input would raise an exception (HTTP 500) instead of a validation message. | Accept only ASCII digits (`raw.isascii() and raw.isdigit()`). Covered by test TC-12 (input "³"). |

All three findings were fixed in the next commit and verified by the tests named above (see the test execution log).
