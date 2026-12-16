# TSR: Technical Service and Repair Tracking Database

A MySQL 8 database for a technical service shop: customers bring faulty devices, a coordinator assigns each request to a technician, the technician prepares a quote, and the repair starts only after the customer accepts it.

The project was built end to end as an individual midterm project for **SE 342 Software Validation and Testing** (Maltepe University, Software Engineering, December 2026). It follows the full process: requirements → Jira plan → UML → ERD → database → testing → static review.

## Highlights

- **Business rules live in the database.** Nine triggers implement the request workflow as a state machine. For example, a repair cannot start until the quote is accepted, and a declined quote closes the request.
- **Integrity by design:** primary, foreign and unique keys, eight CHECK constraints and a generated column for the quote total.
- **Tested:** 12 invalid operations, each of which must be rejected. All 12 are rejected.
- **Measured:** both reporting queries run on 10,012 requests in **5.81 ms** and **14.5 ms** (EXPLAIN ANALYZE), well under the 1 s target.
- **Traceable:** every requirement maps to a use case, sequence steps, database objects, tests and Jira items.
- **Statically reviewed:** a checklist-based inspection of the first version found 3 defects, all fixed before delivery.

## Request workflow

```mermaid
stateDiagram-v2
    [*] --> SUBMITTED
    SUBMITTED --> ASSIGNED: coordinator assigns an active technician
    ASSIGNED --> QUOTED: technician creates a quote
    QUOTED --> IN_REPAIR: customer accepts
    QUOTED --> CLOSED_DECLINED: customer declines
    IN_REPAIR --> REPAIR_COMPLETED: repair finished
    REPAIR_COMPLETED --> RETURNED: device returned
    RETURNED --> [*]
    CLOSED_DECLINED --> [*]
```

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
| `diagrams/` | ERD, use case and sequence diagrams (PNG, with Mermaid or SVG sources) |
| `docs/requirements.md` | Scope, assumptions, functional and non-functional requirements, traceability matrix |
| `docs/jira_plan.md` | Scrum plan: 23 work items (4 epics, 6 stories, 13 tasks) in 3 sprints, linked to requirements |
| `docs/static_review.md` | Static review methods and the inspection record (3 findings with fixes) |

## How to run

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

## Results (MySQL 8.4.0)

- `schema.sql` and `seed.sql`: **0 errors** (NFR-03).
- Query 1 (technician 1): **3 open requests** (#8 IN_REPAIR, #5 QUOTED, #3 ASSIGNED); closed requests are excluded.
- Query 2: **3 quotes awaiting a decision** (2,050.00 / 3,700.00 / 1,650.00 TRY).
- `integrity_tests.sql`: **12 of 12** invalid operations rejected; data unchanged afterwards (NFR-01).
- `perf_test.sql` on 10,012 requests: Query 1 **5.81 ms**, Query 2 **14.5 ms**, target under 1,000 ms (NFR-02).

## Use of an LLM

An LLM (Claude) was used to draft requirements, diagrams and SQL. Every output was checked: the SQL was executed on MySQL 8.4.0 and its results were compared with the expected rows in `seed.sql`, and the integrity tests show that each business rule is actually enforced. The static review found three defects in the first versions, which were corrected (see `docs/static_review.md`).

## Author

Tunç İrkörücü, Software Engineering student at Maltepe University.
