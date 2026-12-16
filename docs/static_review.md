# Static Review Record — Technical Service and Repair Tracking System (TSR)

SE 342 Software Testing and Validation · Midterm Project · Tunç İrkörücü · 9 December 2026

Static testing examines work products **without executing** them. The four review types covered in class (ISTQB) are listed below, from least to most formal, with how each one would be used on this project.

## 1. The four static review methods

| Method | Document reviewed in this project | Who | How |
|---|---|---|---|
| **Informal review** | First draft of the requirements (FR / NFR list) | A classmate or colleague (one reviewer); no defined roles | No formal process or documentation. The reviewer reads the draft and gives verbal or short written comments ("pair review"). Cheap and quick, finds obvious problems early. |
| **Walkthrough** | Sequence diagram and Use Case diagram | Led by the **author**; participants are stakeholders (e.g. instructor, classmates, a service coordinator); a scribe takes notes | The author steps through the scenario (open request → assign → quote → accept / decline) and explains each message. Participants ask questions and check the flow against the real process. Goal: shared understanding and finding gaps in the scenario. Preparation by reviewers is optional. |
| **Technical review** | ERD and schema.sql (keys, constraints, triggers) | Technical peers / experts (e.g. a classmate experienced in databases, teaching assistant); led by a trained moderator, not the author | Reviewers prepare individually, then meet to discuss technical decisions (normalisation, keys, CHECK vs. trigger), reach consensus and log defects. Goal: technical correctness and evaluating alternatives. |
| **Inspection** | Requirements specification together with the ERD / schema and the Jira stories (consistency check) | Defined roles: **moderator**, **author**, **inspectors** (reviewers), **scribe**; roles can be combined in small teams | The most formal type: planning with entry and exit criteria, kick-off, individual checking against a **checklist**, logging meeting, rework by the author, follow-up by the moderator, and metrics (defects found, time spent). Goal: finding as many defects as possible and improving the process. |

## 2. Applied method: Inspection

**Work products inspected:** Requirements specification v1 (FR-01 – FR-08, NFR-01 – NFR-03, assumptions), ERD v1 / schema.sql v1, Jira stories TSR-5 – TSR-10.
**Roles:** Author: Tunç İrkörücü. As this is an individual project, the moderator and inspector roles were also performed by the author; an LLM (Claude) was used as a second inspector, and every finding it suggested was checked by hand against the documents before it was logged.
**Entry criteria:** all three work products have a first complete version; every requirement has an ID.
**Exit criteria:** every major finding is fixed and the fix is verified; the requirements, ERD and Jira are consistent.

**Checklist used**

1. Is every FR phrased so that it can be tested (clear actor, condition, observable result)?
2. Is every NFR measurable **and** verifiable with the delivered artifacts?
3. Is every business rule in the scenario (e.g. "a repair cannot begin before the quote is accepted") enforced in the design?
4. Is every FR traceable to a use case, a sequence step and a database object?
5. Are the status values and their meaning identical in all documents?
6. Can every acceptance criterion in Jira be checked with what is in scope for the midterm?

## 3. Findings

| ID | Document and location | Finding | Potential impact | Severity | Proposed fix | Status |
|---|---|---|---|---|---|---|
| **F-01** | ERD v1 / schema.sql v1 — table `service_request`, column `status` (checked against FR-05, FR-06 and A-06) | `status` was a free column that could be set to any of the seven values regardless of the quote and repair data. Example: a request could be set to CLOSED_DECLINED while its quote was still PENDING, to QUOTED without any quote, or jump from QUOTED directly to RETURNED. Only the repair insert was protected. | Inconsistent data: Query 1 and Query 2 would report wrong open requests and pending quotes; a device could be "returned" without ever being repaired. Violates FR-05, FR-06 and NFR-01. | Major | Add a BEFORE UPDATE trigger that only allows the transitions of A-06 and requires the supporting record (quote, declined quote, repair, completed repair). Let the quote and repair triggers set QUOTED, CLOSED_DECLINED, IN_REPAIR and REPAIR_COMPLETED automatically. | **Fixed in schema v2** (`trg_request_bu_transition` and 5 related triggers). Verified by integrity tests T05 and T06. |
| **F-02** | Requirements v1 — NFR-02 ("each FR-08 query returns in under 1 s on 10,000 requests") | The NFR is measurable on paper, but the delivered artifacts gave no way to verify it: seed.sql loads only 12 requests and there was no measurement procedure. | The requirement cannot be shown as met at the demo, so it is effectively untestable; a performance problem (e.g. a missing index) would stay hidden. | Major | Add `perf_test.sql`, which generates 10,000 requests and 5,000 pending quotes inside a rolled-back transaction and measures both queries with EXPLAIN ANALYZE; add the supporting indexes to the ERD. Add a "Verified by" column to every requirement. | **Fixed** (perf_test.sql, indexes `ix_request_technician_status`, `ix_quote_decision`). |
| F-03 | Jira TSR-7 (story for FR-03), acceptance criterion 1 | "Only the assigned technician can quote" cannot be checked in the midterm: user login is out of scope, so the database does not know who performs an action. | Untestable acceptance criterion; the story could never be closed as "done". | Minor | Rephrase the criterion to what the midterm can verify ("a quote can only be created for an ASSIGNED request") and move the user check to the final. | **Fixed** in Jira TSR-7. |

**Inspection metrics:** 3 work products, 3 findings (2 major, 1 minor), all 3 fixed and verified.

## 4. Follow-up

The moderator check confirmed that the fixes for F-01 and F-02 are traceable in the requirements (traceability matrix, "Verified by" column), in the ERD and in Jira (TSR-16, TSR-23, TSR-7). Exit criteria met.
