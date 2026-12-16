-- =====================================================================
-- SE 342 Midterm Project - Technical Service and Repair Tracking System
-- File : perf_test.sql   (optional, run AFTER seed.sql)
-- Purpose: verify NFR-02 - each FR-08 query returns in under 1 second on
--          10,000 service requests. Test data is generated inside a
--          transaction and rolled back, so the demo data stays unchanged.
-- Read the "actual time=...ms" values in the EXPLAIN ANALYZE output.
-- =====================================================================

USE tsr_db;
SET SESSION cte_max_recursion_depth = 20000;
START TRANSACTION;

-- 1) 10,000 new requests (SUBMITTED)
INSERT INTO service_request (device_id, fault_description, created_at)
WITH RECURSIVE seq (n) AS (
    SELECT 1 UNION ALL SELECT n + 1 FROM seq WHERE n < 10000
)
SELECT 1 + (n % 12), 'PERF TEST', '2026-12-01 09:00:00' FROM seq;

-- 2) Assign them to technicians 1-3 (FR-02)
UPDATE service_request
SET    status = 'ASSIGNED', coordinator_id = 1,
       technician_id = 1 + (request_id % 3), assigned_at = '2026-12-01 12:00:00'
WHERE  fault_description = 'PERF TEST';

-- 3) Quote half of them -> 5,000 PENDING quotes (FR-03)
SET @first_id = (SELECT MIN(request_id) FROM service_request
                 WHERE fault_description = 'PERF TEST');

INSERT INTO quote (request_id, inspection_notes, labor_cost, parts_cost, created_at)
WITH RECURSIVE seq (n) AS (
    SELECT 0 UNION ALL SELECT n + 1 FROM seq WHERE n < 4999
)
SELECT @first_id + 2 * n, 'PERF TEST', 100.00, 50.00, '2026-12-02 10:00:00' FROM seq;

SELECT COUNT(*) AS total_requests FROM service_request;
SELECT COUNT(*) AS pending_quotes FROM quote WHERE decision = 'PENDING';

-- 4) Measure Query 1 (FR-08a)
SET @technician_id = 1;
EXPLAIN ANALYZE
SELECT  sr.request_id, t.full_name, c.full_name, sr.status
FROM    service_request sr
JOIN    technician t ON t.technician_id = sr.technician_id
JOIN    device     d ON d.device_id     = sr.device_id
JOIN    customer   c ON c.customer_id   = d.customer_id
WHERE   sr.technician_id = @technician_id
  AND   sr.status IN ('SUBMITTED','ASSIGNED','QUOTED','IN_REPAIR','REPAIR_COMPLETED')
ORDER BY sr.assigned_at;

-- 5) Measure Query 2 (FR-08b)
EXPLAIN ANALYZE
SELECT  q.quote_id, sr.request_id, c.full_name, q.total_amount
FROM    quote q
JOIN    service_request sr ON sr.request_id   = q.request_id
JOIN    device          d  ON d.device_id     = sr.device_id
JOIN    customer        c  ON c.customer_id   = d.customer_id
JOIN    technician      t  ON t.technician_id = sr.technician_id
WHERE   q.decision = 'PENDING'
ORDER BY q.created_at;

ROLLBACK;
