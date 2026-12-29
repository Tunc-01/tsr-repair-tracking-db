# Jira export: final examination work (TSR-24 and later)

Project: https://tuncirkorucu01.atlassian.net/jira/software/projects/TSR/list

Read from Jira on 29 December 2026. Times are UTC+3. The midterm items TSR-1 to TSR-23 are listed in `jira_plan.md` and were not changed.

| Key | Type | Summary | Status | Created | Updated |
|---|---|---|---|---|---|
| TSR-24 | Epic | Final: working application and rule-based alerts module | In progress | 14:00 | 16:57 |
| TSR-25 | Story | FR-09: Alert for quotes awaiting a customer decision too long | Done | 14:00 | 14:04 |
| TSR-26 | Story | FR-10: Alert for repairs in progress longer than the limit | Done | 14:00 | 14:04 |
| TSR-27 | Story | FR-11: Coordinator can change alert thresholds (1 to 365 days) | Done | 14:00 | 14:04 |
| TSR-28 | Task | Implement midterm FR-01 to FR-08 as a Flask web application | Done | 14:01 | 14:01 |
| TSR-29 | Task | Add alert_rule table and v_active_alert view to the schema | Done | 14:01 | 14:04 |
| TSR-30 | Task | Show alerts on the dashboard and the Alerts page | Done | 14:01 | 14:04 |
| TSR-31 | Task | Alert threshold settings page with validation | Done | 14:01 | 14:04 |
| TSR-32 | Task | Static review of the LLM-generated code and changed design | Done | 14:01 | 14:04 |
| TSR-33 | Task | Design and execute test cases TC-01 to TC-20 with regression run | Done | 14:01 | 16:56 |
| TSR-34 | Task | Final report, README, GitHub update and video demonstration | In progress | 14:01 | 16:56 |
| TSR-35 | Bug | SR-01: New device accepted with empty type, brand, model or serial number | Done | 14:02 | 14:04 |
| TSR-36 | Bug | SR-02: Success message shown when an update changed no record | Done | 14:02 | 14:04 |
| TSR-37 | Bug | SR-03: Threshold input with non-ASCII digits (e.g. "³") would crash the settings page | Done | 14:02 | 14:04 |
| TSR-38 | Bug | ET-01: Request with another customer's device is opened silently for the device owner | Done | 16:54 | 16:56 |
| TSR-39 | Bug | ET-02: Submitting "return device" a second time overwrites the original return date | Done | 16:54 | 16:56 |
| TSR-40 | Bug | ET-03: Alert threshold with thousands of digits causes a server error (HTTP 500) | Done | 16:54 | 16:56 |

## Requirements and acceptance criteria

### TSR-25 · FR-09

The system shall show an in-app alert for every quote whose decision is still PENDING when at least the configured number of days (rule QUOTE_PENDING, default 3) has passed since the quote was created. The alert disappears as soon as the decision is recorded.

1. Threshold 3 and a quote PENDING for 4 days: the dashboard shows an alert that names the quote and its request.
2. Boundary: 3 days minus 1 minute raises no alert; 3 days plus 1 minute raises an alert.
3. When the decision is recorded, the alert is gone on the next page load and the count decreases by 1.
4. When no rule matches, the Alerts page shows “No active alerts” and the count 0.

Tests: TC-08, TC-09, TC-10, TC-14

### TSR-26 · FR-10

The system shall show an in-app alert for every request in status IN_REPAIR whose repair has been running for at least the configured number of days (rule REPAIR_OVERDUE, default 7) without being completed. The alert disappears when the repair is completed.

1. Threshold 7: a repair started 8 days ago and not completed raises an alert.
2. A repair started 6 days ago raises no alert.
3. When the repair is marked completed, the alert is gone on the next page load.

Tests: TC-11, TC-14, TC-20

### TSR-27 · FR-11

The coordinator shall be able to change the threshold of each alert rule to a whole number of days from 1 to 365. Other values are rejected and the stored value stays unchanged. Alerts are re-evaluated with the new value immediately.

1. Boundary: 1 and 365 are accepted and stored.
2. 0, 366 and “abc” are rejected with a message; the stored threshold does not change.
3. Raising QUOTE_PENDING from 3 to 10 days removes the alert of a quote pending for 4 days.

Tests: TC-12, TC-13, TC-19

## Comments (test runs and retests)

### TSR-33 · 2026-12-29 14:08

Test design and execution finished.

* 16 test cases TC-01..TC-16 (tests/test_existing.py, tests/test_alerts.py, tests/test_review_fixes.py).
* Baseline before the module (commit d89404b): 7/7 PASS (evidence/test_run_v1_baseline_before_module.txt).
* After the module, before fixes (commit 5db2188): 13 PASS, 3 FAIL -> defects TSR-35, TSR-36, TSR-37.
* After fixes (commit 18025ec): 16/16 PASS, regression TC-01..TC-07 unchanged (evidence/test_run_v2_final_after_fixes.txt).
* UI screenshots of the test steps: evidence/screenshots/ (commit 09f787c).

### TSR-33 · 2026-12-29 16:56

Second test round after an exploratory session.

* New test cases TC-17 to TC-20 (tests/test_exploratory.py), committed in 6f4c838 before any fix.
* Run before the fixes (6f4c838): 17 PASS, 3 FAIL, defects TSR-38, TSR-39, TSR-40.
* Run on the final code (2464dec): 20 PASS, 0 FAIL, 0 BLOCKED; TC-01 to TC-07 passed in every run.
* The same 20 cases executed in the browser: 20 PASS, screenshots per Test ID in evidence/ui, log evidence/ui_test_run.txt.
* Midterm integrity checks repeated on the final schema: 12 of 12 invalid operations rejected, output identical to the midterm schema.

### TSR-35 · 2026-12-29 14:04

**Retest (before/after).** Before fix (commit 5db2188): TC-15 FAILED — the request was opened for a device with empty brand and serial number (log evidence/test_run_v2_module_before_review_fixes.txt). Fixed in commit 18025ec (validation of the four device fields). After fix: TC-15 PASSED (evidence/test_run_v2_final_after_fixes.txt).

### TSR-36 · 2026-12-29 14:04

**Retest (before/after).** Before fix (commit 5db2188): TC-16 FAILED — "Quote accepted for request #1." was shown although request 1 has no quote (evidence/test_run_v2_module_before_review_fixes.txt). Fixed in commit 18025ec (run_write rejects UPDATEs that change no row; a decision is recorded only on a PENDING quote). After fix: TC-16 PASSED (evidence/test_run_v2_final_after_fixes.txt).

### TSR-37 · 2026-12-29 14:04

**Retest (before/after).** Before fix (commit 5db2188): TC-12 FAILED with ValueError: invalid literal for int() with base 10: '³' at app/app.py:289 (evidence/test_run_v2_module_before_review_fixes.txt). Fixed in commit 18025ec (only ASCII digits accepted). After fix: TC-12 PASSED (evidence/test_run_v2_final_after_fixes.txt).

### TSR-38 · 2026-12-29 16:56

**Retest (before/after).** Before fix (commit 6f4c838): TC-17 FAILED, request #13 was opened for Burak Celik although Ayse Kara was selected (evidence/test_run_v3_exploratory_before_fixes.txt). Fixed in commit 2464dec: the device owner is compared with the selected customer before the INSERT. After fix: TC-17 PASSED (evidence/test_run_v3_final_after_fixes.txt and browser run evidence/ui_test_run.txt, screenshot evidence/ui/TC-17_1_other_customers_device_rejected.png).

### TSR-39 · 2026-12-29 16:56

**Retest (before/after).** Before fix (commit 6f4c838): TC-18 FAILED, returned_at of request #10 changed from 2026-11-21 17:00:00 to the time of the test (evidence/test_run_v3_exploratory_before_fixes.txt). Fixed in commit 2464dec: the UPDATE only applies while returned_at IS NULL. After fix: TC-18 PASSED, the date stays 2026-11-21 17:00:00 (evidence/test_run_v3_final_after_fixes.txt, evidence/ui/TC-18_1_second_return_rejected.png).

### TSR-40 · 2026-12-29 16:56

**Retest (before/after).** Before fix (commit 6f4c838): TC-19 FAILED with ValueError / HTTP 500 (evidence/test_run_v3_exploratory_before_fixes.txt). Fixed in commit 2464dec: only 1 to 3 ASCII digits are converted, then the range 1 to 365 is checked. After fix: TC-19 PASSED, TC-12 still PASSED (evidence/test_run_v3_final_after_fixes.txt, evidence/ui/TC-19_1_5000_digits_rejected.png).
