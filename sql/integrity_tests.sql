-- =====================================================================
-- SE 342 Midterm Project - Technical Service and Repair Tracking System
-- File : integrity_tests.sql   (optional, run AFTER seed.sql)
-- Purpose: evidence for NFR-01 and the business rules. EVERY statement
--          below is invalid on purpose and MUST be rejected with an ERROR.
-- Run with --force so the client continues after each expected error:
--          mysql -u root --force < integrity_tests.sql
-- Everything runs inside a transaction that is rolled back at the end,
-- so the demo data stays unchanged.
-- =====================================================================

USE tsr_db;
START TRANSACTION;

-- T01 FR-06  Repair on a PENDING quote (request #5)          -> ERROR
INSERT INTO repair (request_id, started_at) VALUES (5, '2026-12-08 10:00:00');

-- T02 FR-06  Repair on a DECLINED quote (request #11)        -> ERROR
INSERT INTO repair (request_id, started_at) VALUES (11, '2026-12-08 10:00:00');

-- T03 FR-01  New request created directly as QUOTED          -> ERROR
INSERT INTO service_request (device_id, fault_description, status)
VALUES (1, 'Test', 'QUOTED');

-- T04 NFR-01 Request for a device that does not exist (FK)    -> ERROR
INSERT INTO service_request (device_id, fault_description) VALUES (999, 'Test');

-- T05 A-06   Skip the workflow: QUOTED -> RETURNED (#5)      -> ERROR
UPDATE service_request SET status = 'RETURNED', returned_at = '2026-12-08 10:00:00'
WHERE request_id = 5;

-- T06 FR-05  Close as declined while quote is PENDING (#6)    -> ERROR
UPDATE service_request SET status = 'CLOSED_DECLINED' WHERE request_id = 6;

-- T07 FR-03  Quote for a request that is not assigned (#1)    -> ERROR
INSERT INTO quote (request_id, inspection_notes, labor_cost) VALUES (1, 'Test', 100);

-- T08 NFR-01 Negative labor cost (CHECK) on ASSIGNED #3       -> ERROR
INSERT INTO quote (request_id, inspection_notes, labor_cost) VALUES (3, 'Test', -50);

-- T09 FR-04  Change a final decision DECLINED -> ACCEPTED (#7)-> ERROR
UPDATE quote SET decision = 'ACCEPTED' WHERE quote_id = 7;

-- T10 FR-02  Assign to an inactive technician (#4 Zeynep)     -> ERROR
UPDATE service_request SET status = 'ASSIGNED', coordinator_id = 1,
       technician_id = 4, assigned_at = '2026-12-08 10:00:00'
WHERE request_id = 1;

-- T11 FR-02  ASSIGNED without a technician (CHECK)            -> ERROR
UPDATE service_request SET status = 'ASSIGNED' WHERE request_id = 2;

-- T12 NFR-01 Duplicate device serial number (UNIQUE)          -> ERROR
INSERT INTO device (customer_id, device_type, brand, model, serial_number)
VALUES (1, 'Laptop', 'Lenovo', 'ThinkPad E14', 'LNV-E14-0001');

-- After the tests the data must be exactly as seed.sql left it:
SELECT status, COUNT(*) AS requests
FROM service_request GROUP BY status ORDER BY status;

ROLLBACK;
