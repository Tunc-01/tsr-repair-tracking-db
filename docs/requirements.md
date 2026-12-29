# Requirements Specification — Technical Service and Repair Tracking System (TSR)

SE 342 Software Validation and Testing · Midterm Project, extended for the Final Examination (29 December 2026) · Tunç İrkörücü

## 1. Scope

**In scope:** opening a service request for a faulty device, assigning it to a technician, inspection and quoting, recording the customer's decision on the quote, starting and completing the repair, returning the device, and listing open requests and pending quotes. For the midterm the system is delivered as requirements, Jira plan, UML diagrams, ERD and a working MySQL 8.4 database.

**Out of scope:** web or mobile user interface, user login and roles, payments and invoicing, SMS / e-mail notifications, spare-part inventory, warranty handling and re-quoting. Application development and dynamic testing are reserved for the final.

**Change for the final (29 December 2026):** the web user interface for FR-01 to FR-08 and the rule-based alerts module (FR-09 to FR-11) are now in scope and implemented. Alerts are shown inside the application only; SMS / e-mail notifications, login and roles stay out of scope.

## 2. Assumptions

| ID | Assumption |
|---|---|
| A-01 | A service request covers exactly one device; a customer may own several devices. |
| A-02 | A request is assigned to one technician. The technician can be changed only while the request is SUBMITTED or ASSIGNED. |
| A-03 | A request has at most one quote and at most one repair. Re-quoting is out of scope. |
| A-04 | The customer communicates the decision to the service coordinator (in person or by phone), who records it in the system on the customer's behalf. |
| A-05 | Amounts are in Turkish lira (TRY) with two decimals. Total amount = labor cost + parts cost. |
| A-06 | Status flow: SUBMITTED → ASSIGNED → QUOTED → IN_REPAIR → REPAIR_COMPLETED → RETURNED, or QUOTED → CLOSED_DECLINED. No other transition is allowed. |
| A-07 | **Open statuses:** SUBMITTED, ASSIGNED, QUOTED, IN_REPAIR, REPAIR_COMPLETED. **Closed statuses:** RETURNED, CLOSED_DECLINED. |
| A-08 | A technician can be marked inactive (e.g. left the company); inactive technicians cannot receive new requests. |

## 3. Functional requirements

| ID | Requirement | Verified by |
|---|---|---|
| FR-01 | The system shall allow a customer to open a service request by providing the device (type, brand, model, serial number) and a fault description. The request shall receive a unique ID, the creation date and status SUBMITTED. | seed.sql (12 requests), integrity test T03 |
| FR-02 | The system shall allow the service coordinator to assign a SUBMITTED request to exactly one active technician. The assignment date shall be recorded and the status shall change to ASSIGNED. | seed.sql, integrity tests T10, T11 |
| FR-03 | The system shall allow the assigned technician to record inspection notes and create a quote with labor cost, parts cost and total amount for an ASSIGNED request. The quote decision shall be PENDING and the request status shall change to QUOTED. | seed.sql, integrity tests T07, T08 |
| FR-04 | The system shall record the customer's decision on a quote as ACCEPTED or DECLINED together with the decision date. A recorded decision cannot be changed. | seed.sql, integrity test T09 |
| FR-05 | When a quote is DECLINED, the system shall set the request status to CLOSED_DECLINED, and no repair can be created for that request. | seed.sql (#11, #12), integrity tests T02, T06 |
| FR-06 | The system shall not allow a repair to start unless the quote decision is ACCEPTED and the start date is not earlier than the decision date. Starting the repair shall set the request status to IN_REPAIR. | integrity test T01, seed.sql (#8–#10) |
| FR-07 | The system shall allow the technician to mark a repair as completed with a completion date (status REPAIR_COMPLETED) and the coordinator to record the return of the device with a return date (status RETURNED). | seed.sql (#9, #10), integrity test T05 |
| FR-08 | The system shall list (a) the open requests assigned to a selected technician and (b) all quotes whose decision is PENDING. | queries.sql, Query 1 and Query 2 |
| FR-09 *(final)* | The system shall show an in-app alert for every quote whose decision is still PENDING when at least the configured number of days (rule QUOTE_PENDING, default 3) has passed since the quote was created. The alert disappears as soon as the decision is recorded. | TC-08, TC-09, TC-10, TC-14 |
| FR-10 *(final)* | The system shall show an in-app alert for every request in status IN_REPAIR whose repair has been running for at least the configured number of days (rule REPAIR_OVERDUE, default 7) without being completed. The alert disappears when the repair is completed. | TC-11, TC-14, TC-20 |
| FR-11 *(final)* | The coordinator shall be able to change the threshold of each alert rule to a whole number of days from 1 to 365. Other values are rejected and the stored value stays unchanged. Alerts are re-evaluated with the new value immediately. | TC-12, TC-13, TC-19 |

Acceptance criteria of FR-09 to FR-11 are recorded in Jira stories TSR-25, TSR-26 and TSR-27 (epic TSR-24).

## 4. Non-functional requirements

| ID | Category | Requirement (measurable) | Verified by |
|---|---|---|---|
| NFR-01 | Data integrity | 100% of operations that violate a key, a status rule or a value constraint (unknown customer / device / technician, undefined status, invalid status transition, negative cost, duplicate serial number) shall be rejected by the database. | integrity_tests.sql — 12 of 12 invalid operations rejected |
| NFR-02 | Performance | Each FR-08 query shall return its result in under 1 second on a dataset of 10,000 service requests. | perf_test.sql (EXPLAIN ANALYZE) |
| NFR-03 | Portability | schema.sql followed by seed.sql shall run on an empty MySQL 8.4 server with 0 errors. | Run log in README |

## 5. Traceability matrix

| Req. | Jira story / task | Use case | Sequence steps | Database objects | SQL evidence |
|---|---|---|---|---|---|
| FR-01 | TSR-5, TSR-15 | UC-01 Open Service Request | 1–4 | service_request, device, customer · trg_request_bi_initial_status | seed.sql, T03 |
| FR-02 | TSR-6, TSR-15 | UC-02 Assign Request to Technician | 5–8 | ck_request_assignment · trg_request_bu_transition | seed.sql, T10, T11 |
| FR-03 | TSR-7, TSR-13 | UC-03 Inspect Device & Prepare Quote | 13–16 | quote (total_amount generated) · trg_quote_bi_check_request, trg_quote_ai_set_quoted | seed.sql, T07, T08 |
| FR-04 | TSR-8, TSR-16 | UC-04 Accept / Decline Quote | 19–23, 29–30 | ck_quote_decided_at · trg_quote_bu_final_decision | seed.sql, T09 |
| FR-05 | TSR-8, TSR-16 | «extend» Close Request Without Repair | 29–32 | trg_quote_au_declined | seed.sql, T02, T06 |
| FR-06 | TSR-9, TSR-16 | UC-05 Start Repair «include» Verify Quote Is Accepted | 25–28 | trg_repair_bi_requires_accepted_quote, trg_repair_ai_set_in_repair | T01 |
| FR-07 | TSR-9, TSR-16 | UC-06 Complete Repair, UC-07 Return Device | — (after the decision) | ck_request_return · trg_repair_au_completed | seed.sql, T05 |
| FR-08 | TSR-10, TSR-18, TSR-19 | UC-08 View Open Requests, UC-09 View Quotes Awaiting Decision | 9–12, 17–18 | ix_request_technician_status, ix_quote_decision | queries.sql |
| NFR-01 | TSR-14, TSR-15, TSR-23 | — | — | all PK / FK / UNIQUE / CHECK constraints and triggers | integrity_tests.sql |
| NFR-02 | TSR-10, TSR-23 | — | — | indexes ix_request_technician_status, ix_quote_decision | perf_test.sql |
| NFR-03 | TSR-15, TSR-17, TSR-23 | — | — | schema.sql, seed.sql | run log |
| FR-09 | TSR-25, TSR-29, TSR-30 | UC-10 View Active Alerts | — | alert_rule (QUOTE_PENDING) · view v_active_alert | TC-08, TC-09, TC-10, TC-14 |
| FR-10 | TSR-26, TSR-29, TSR-30 | UC-10 View Active Alerts | — | alert_rule (REPAIR_OVERDUE) · view v_active_alert | TC-11, TC-14, TC-20 |
| FR-11 | TSR-27, TSR-31 | UC-11 Configure Alert Thresholds | — | ck_alert_threshold (1–365) · app/app.py alert_settings | TC-12, TC-13, TC-19 |

FR-09 to FR-11 were added in the final examination (rule-based alerts module, Option 3). Updated design: diagrams/erd_v2_alerts.png and diagrams/alerts_use_case.png.

## 6. Dynamic test coverage (final)

| Req. | Application page / route | Test cases |
|---|---|---|
| FR-01 | New request `/requests/new` | TC-01, TC-07, TC-15, TC-17 |
| FR-02 | Request detail `/requests/<id>/assign` | TC-02, TC-07 |
| FR-03 | `/requests/<id>/quote` | TC-03, TC-07 |
| FR-04 | `/requests/<id>/decision` | TC-05, TC-07, TC-10, TC-16 |
| FR-05 | `/requests/<id>/decision` (declined) | TC-05 |
| FR-06 | `/requests/<id>/repair/start` | TC-04, TC-07 |
| FR-07 | `/requests/<id>/repair/complete`, `/requests/<id>/return` | TC-07, TC-11, TC-16, TC-18 |
| FR-08 | `/reports/technician`, `/reports/pending-quotes` | TC-05, TC-06 |
| FR-09 | Dashboard `/`, `/alerts` | TC-08, TC-09, TC-10, TC-13, TC-14 |
| FR-10 | Dashboard `/`, `/alerts` | TC-11, TC-14, TC-20 |
| FR-11 | `/settings/alerts` | TC-12, TC-13, TC-19 |
| NFR-01 | database | TC-03, evidence/db_regression_integrity.txt |
| NFR-02 | database | evidence/db_regression_performance.txt |
