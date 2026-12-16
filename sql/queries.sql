-- =====================================================================
-- SE 342 Midterm Project - Technical Service and Repair Tracking System
-- File : queries.sql   (run AFTER schema.sql and seed.sql)
-- Open statuses (README, assumption A-07):
--   SUBMITTED, ASSIGNED, QUOTED, IN_REPAIR, REPAIR_COMPLETED
-- Closed statuses: RETURNED, CLOSED_DECLINED
-- =====================================================================

USE tsr_db;

-- ---------------------------------------------------------------------
-- Query 1 (FR-08a): open service requests assigned to a selected technician
-- Change the value below to select another technician (1, 2 or 3).
-- ---------------------------------------------------------------------
SET @technician_id = 1;

SELECT  sr.request_id,
        t.full_name                    AS technician,
        c.full_name                    AS customer,
        CONCAT(d.brand, ' ', d.model)  AS device,
        sr.fault_description,
        sr.status,
        sr.assigned_at
FROM    service_request sr
JOIN    technician t ON t.technician_id = sr.technician_id
JOIN    device     d ON d.device_id     = sr.device_id
JOIN    customer   c ON c.customer_id   = d.customer_id
WHERE   sr.technician_id = @technician_id
  AND   sr.status IN ('SUBMITTED','ASSIGNED','QUOTED','IN_REPAIR','REPAIR_COMPLETED')
ORDER BY sr.assigned_at;

-- ---------------------------------------------------------------------
-- Query 2 (FR-08b): quotes awaiting a customer decision
-- ---------------------------------------------------------------------
SELECT  q.quote_id,
        sr.request_id,
        c.full_name                    AS customer,
        c.phone                        AS customer_phone,
        CONCAT(d.brand, ' ', d.model)  AS device,
        t.full_name                    AS technician,
        q.total_amount                 AS total_try,
        q.created_at                   AS quoted_at
FROM    quote q
JOIN    service_request sr ON sr.request_id   = q.request_id
JOIN    device          d  ON d.device_id     = sr.device_id
JOIN    customer        c  ON c.customer_id   = d.customer_id
JOIN    technician      t  ON t.technician_id = sr.technician_id
WHERE   q.decision = 'PENDING'
ORDER BY q.created_at;
