# Jira Project Plan — TSR (Technical Service Repair Tracking)

SE 342 Midterm Project · Tunç İrkörücü · exported 9 December 2026

The work of the final (TSR-24 to TSR-40) is in `jira_final.md`.

Jira project TSR (private workspace) · Scrum, team-managed · all 23 items assigned to Tunç İrkörücü, status Done.

## Sprints

| Sprint | Dates (UTC+3) and state | Goal |
|---|---|---|
| TSR Sprint 1 – Requirements Analysis | 9 Dec 2026, 10:15–11:00 · closed | Define FR-01..FR-08, NFR-01..NFR-03, scope and assumptions |
| TSR Sprint 2 – Design & Database | 9 Dec 2026, 11:00–11:30 · closed | UML diagrams, ERD, schema.sql, seed.sql and queries.sql with outputs |
| TSR Sprint 3 – Static Testing & Delivery | 9 Dec 2026, 11:30–23:59 · active until submission | Static review with 2 findings, README and 5-slide presentation; submission by 9 Dec 23:59 |

## Work items (Epic → Story / Task)

| Key | Type | Summary | Epic | Sprint | Priority | Due | Requirement labels |
|---|---|---|---|---|---|---|---|
| TSR-1 | Epic | Requirements Analysis | — | — | High | — | analysis |
| TSR-2 | Epic | System Design (UML & ERD) | — | — | High | — | design |
| TSR-3 | Epic | Database Implementation | — | — | Highest | — | database |
| TSR-4 | Epic | Static Testing & Delivery | — | — | Medium | — | testing, delivery |
| TSR-5 | Story | [FR-01] Customer opens a service request for a faulty device | TSR-1 | Sprint 1 | High | 2026-12-09 | FR-01 |
| TSR-6 | Story | [FR-02] Coordinator assigns a request to a technician | TSR-1 | Sprint 1 | High | 2026-12-09 | FR-02 |
| TSR-7 | Story | [FR-03] Technician inspects the device and prepares a quote | TSR-1 | Sprint 1 | High | 2026-12-09 | FR-03 |
| TSR-8 | Story | [FR-04][FR-05] Customer accepts or declines the quote | TSR-1 | Sprint 1 | High | 2026-12-09 | FR-04, FR-05 |
| TSR-9 | Story | [FR-06][FR-07] Repair starts only after acceptance; device is returned | TSR-1 | Sprint 1 | Highest | 2026-12-09 | FR-06, FR-07 |
| TSR-10 | Story | [FR-08] View open requests per technician and quotes awaiting decision | TSR-1 | Sprint 1 | Medium | 2026-12-09 | FR-08, NFR-02 |
| TSR-11 | Task | Write requirements document (FRs, NFRs, scope, assumptions) | TSR-1 | Sprint 1 | Highest | 2026-12-09 | FR-01 – FR-08, NFR-01 – NFR-03 |
| TSR-12 | Task | Draw Use Case diagram (actors and interactions) | TSR-2 | Sprint 2 | High | 2026-12-09 | FR-01 – FR-08 |
| TSR-13 | Task | Draw Sequence diagram: request opening → quote decision (accept / decline) | TSR-2 | Sprint 2 | Highest | 2026-12-09 | FR-01 – FR-06 |
| TSR-14 | Task | Design ERD with primary keys, foreign keys and constraints | TSR-2 | Sprint 2 | Highest | 2026-12-09 | FR-01, FR-03, FR-06, NFR-01 |
| TSR-15 | Task | Write schema.sql (tables, PK/FK, CHECK constraints, indexes) | TSR-3 | Sprint 2 | Highest | 2026-12-09 | NFR-01, NFR-02, NFR-03 |
| TSR-16 | Task | Implement business-rule triggers (status transitions, no repair before acceptance) | TSR-3 | Sprint 2 | Highest | 2026-12-09 | FR-01 – FR-07 |
| TSR-17 | Task | Write seed.sql with sample data covering every status | TSR-3 | Sprint 2 | High | 2026-12-09 | NFR-03 |
| TSR-18 | Task | Query 1: open service requests assigned to a selected technician | TSR-3 | Sprint 2 | High | 2026-12-09 | FR-08, NFR-02 |
| TSR-19 | Task | Query 2: quotes awaiting a customer decision | TSR-3 | Sprint 2 | High | 2026-12-09 | FR-08, NFR-02 |
| TSR-23 | Task | Verify NFRs: integrity tests (NFR-01) and 10,000-request performance test (NFR-02) | TSR-3 | Sprint 2 | High | 2026-12-09 | NFR-01, NFR-02, NFR-03 |
| TSR-20 | Task | Static review: define the 4 methods and apply one (2 findings) | TSR-4 | Sprint 3 | High | 2026-12-09 | static-testing |
| TSR-21 | Task | Prepare presentation (max 5 slides, 6 minutes) | TSR-4 | Sprint 3 | Medium | 2026-12-09 | delivery |
| TSR-22 | Task | Write README (Jira link, DB engine, SQL run order, open statuses) | TSR-4 | Sprint 3 | Medium | 2026-12-09 | NFR-03, delivery |

## Story ↔ task links (Jira “relates to”)

| Story / item | Linked task | Reason |
|---|---|---|
| TSR-5 (FR-01) | TSR-15 schema.sql | request table and initial status |
| TSR-6 (FR-02) | TSR-15 schema.sql | assignment constraint |
| TSR-7 (FR-03) | TSR-13 Sequence diagram | quote step in the sequence |
| TSR-8 (FR-04, FR-05) | TSR-16 triggers | final decision, decline closes request |
| TSR-9 (FR-06, FR-07) | TSR-16 triggers | no repair before acceptance |
| TSR-10 (FR-08) | TSR-18 Query 1, TSR-19 Query 2 | the two required queries |
| TSR-11 requirements | TSR-12 Use Case, TSR-20 static review | modelled and reviewed |
| TSR-15 schema.sql | TSR-14 ERD | implementation of the ERD |
