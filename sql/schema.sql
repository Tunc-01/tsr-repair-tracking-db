-- =====================================================================
-- SE 342 Midterm Project - Technical Service and Repair Tracking System
-- File    : schema.sql
-- Engine  : MySQL 8.4 (InnoDB, CHECK constraints enforced)
-- Run     : 1) schema.sql  2) seed.sql  3) queries.sql
--           optional: integrity_tests.sql (NFR-01), perf_test.sql (NFR-02)
-- Creates the database from scratch, so it runs on an empty server.
-- =====================================================================

DROP DATABASE IF EXISTS tsr_db;
CREATE DATABASE tsr_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE tsr_db;

-- =====================================================================
-- 1. TABLES
-- =====================================================================

-- Customer who owns the faulty device (FR-01)
CREATE TABLE customer (
    customer_id  INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    full_name    VARCHAR(100) NOT NULL,
    phone        VARCHAR(20)  NOT NULL,
    email        VARCHAR(120) NULL,
    created_at   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_customer_phone UNIQUE (phone),
    CONSTRAINT uq_customer_email UNIQUE (email)
);

-- Staff member who assigns requests to technicians (FR-02)
CREATE TABLE coordinator (
    coordinator_id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    full_name      VARCHAR(100) NOT NULL,
    email          VARCHAR(120) NOT NULL,
    CONSTRAINT uq_coordinator_email UNIQUE (email)
);

-- Technician who inspects, quotes and repairs (FR-03, FR-06, FR-07)
CREATE TABLE technician (
    technician_id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    full_name     VARCHAR(100) NOT NULL,
    email         VARCHAR(120) NOT NULL,
    specialty     VARCHAR(60)  NULL,
    is_active     BOOLEAN      NOT NULL DEFAULT TRUE,
    CONSTRAINT uq_technician_email UNIQUE (email)
);

-- Device owned by a customer; a customer may own many devices (A-01)
CREATE TABLE device (
    device_id     INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    customer_id   INT UNSIGNED NOT NULL,
    device_type   VARCHAR(40)  NOT NULL,
    brand         VARCHAR(40)  NOT NULL,
    model         VARCHAR(60)  NOT NULL,
    serial_number VARCHAR(60)  NOT NULL,
    CONSTRAINT uq_device_serial UNIQUE (serial_number),
    CONSTRAINT fk_device_customer FOREIGN KEY (customer_id)
        REFERENCES customer (customer_id)
);

-- Service request: one faulty device, one technician at a time (A-01, A-02)
-- Status flow (A-06):
--   SUBMITTED -> ASSIGNED -> QUOTED -> IN_REPAIR -> REPAIR_COMPLETED -> RETURNED
--                                  \-> CLOSED_DECLINED
-- Open statuses (A-07): SUBMITTED, ASSIGNED, QUOTED, IN_REPAIR, REPAIR_COMPLETED
CREATE TABLE service_request (
    request_id        INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    device_id         INT UNSIGNED NOT NULL,
    coordinator_id    INT UNSIGNED NULL,
    technician_id     INT UNSIGNED NULL,
    fault_description VARCHAR(500) NOT NULL,
    status            VARCHAR(20)  NOT NULL DEFAULT 'SUBMITTED',
    created_at        DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    assigned_at       DATETIME     NULL,
    returned_at       DATETIME     NULL,
    CONSTRAINT fk_request_device FOREIGN KEY (device_id)
        REFERENCES device (device_id),
    CONSTRAINT fk_request_coordinator FOREIGN KEY (coordinator_id)
        REFERENCES coordinator (coordinator_id),
    CONSTRAINT fk_request_technician FOREIGN KEY (technician_id)
        REFERENCES technician (technician_id),
    -- NFR-01: only the seven defined statuses are allowed
    CONSTRAINT ck_request_status CHECK (status IN
        ('SUBMITTED','ASSIGNED','QUOTED','IN_REPAIR',
         'REPAIR_COMPLETED','RETURNED','CLOSED_DECLINED')),
    -- FR-02: an unassigned request has no technician; every later status has one
    CONSTRAINT ck_request_assignment CHECK (
        (status = 'SUBMITTED' AND technician_id IS NULL AND assigned_at IS NULL)
        OR (status <> 'SUBMITTED' AND technician_id IS NOT NULL
            AND coordinator_id IS NOT NULL AND assigned_at IS NOT NULL)),
    -- FR-07: a return date exists if and only if the device was returned
    CONSTRAINT ck_request_return CHECK (
        (status = 'RETURNED' AND returned_at IS NOT NULL)
        OR (status <> 'RETURNED' AND returned_at IS NULL)),
    CONSTRAINT ck_request_dates CHECK (
        (assigned_at IS NULL OR assigned_at >= created_at)
        AND (returned_at IS NULL OR returned_at >= assigned_at))
);

-- NFR-02: supports Query 1 (open requests of one technician)
CREATE INDEX ix_request_technician_status ON service_request (technician_id, status);

-- Quote: at most one quote per request (A-03); FR-03, FR-04
CREATE TABLE quote (
    quote_id         INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    request_id       INT UNSIGNED  NOT NULL,
    inspection_notes VARCHAR(500)  NOT NULL,
    labor_cost       DECIMAL(10,2) NOT NULL,
    parts_cost       DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    total_amount     DECIMAL(10,2) AS (labor_cost + parts_cost) STORED,
    decision         VARCHAR(10)   NOT NULL DEFAULT 'PENDING',
    created_at       DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    decided_at       DATETIME      NULL,
    CONSTRAINT uq_quote_request UNIQUE (request_id),
    CONSTRAINT fk_quote_request FOREIGN KEY (request_id)
        REFERENCES service_request (request_id),
    CONSTRAINT ck_quote_costs CHECK (labor_cost >= 0 AND parts_cost >= 0),
    CONSTRAINT ck_quote_decision CHECK (decision IN ('PENDING','ACCEPTED','DECLINED')),
    -- FR-04: a decision date exists if and only if a decision was made
    CONSTRAINT ck_quote_decided_at CHECK (
        (decision = 'PENDING' AND decided_at IS NULL)
        OR (decision <> 'PENDING' AND decided_at IS NOT NULL
            AND decided_at >= created_at))
);

-- NFR-02: supports Query 2 (quotes awaiting a decision)
CREATE INDEX ix_quote_decision ON quote (decision);

-- Repair: at most one repair per request; FR-06, FR-07
CREATE TABLE repair (
    repair_id     INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    request_id    INT UNSIGNED NOT NULL,
    started_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    completed_at  DATETIME     NULL,
    repair_notes  VARCHAR(500) NULL,
    CONSTRAINT uq_repair_request UNIQUE (request_id),
    CONSTRAINT fk_repair_request FOREIGN KEY (request_id)
        REFERENCES service_request (request_id),
    CONSTRAINT ck_repair_dates CHECK (
        completed_at IS NULL OR completed_at >= started_at)
);

-- =====================================================================
-- 2. TRIGGERS - business rules that a CHECK constraint cannot express
--    (they need data from another table or the previous row value)
-- =====================================================================
DELIMITER //

-- FR-01: every new request starts as SUBMITTED
CREATE TRIGGER trg_request_bi_initial_status
BEFORE INSERT ON service_request
FOR EACH ROW
BEGIN
    IF NEW.status <> 'SUBMITTED' THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'FR-01: a new service request must start as SUBMITTED';
    END IF;
END//

-- A-06: only the transitions of the status flow are allowed, and each
-- status needs its supporting record (quote / repair)
CREATE TRIGGER trg_request_bu_transition
BEFORE UPDATE ON service_request
FOR EACH ROW
BEGIN
    -- FR-02: the assigned technician must be active
    IF NEW.technician_id IS NOT NULL
       AND NOT (NEW.technician_id <=> OLD.technician_id)
       AND (SELECT is_active FROM technician
            WHERE technician_id = NEW.technician_id) = FALSE THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'FR-02: a request can only be assigned to an active technician';
    END IF;

    -- A-02: the technician can only change before the quote is prepared
    IF NOT (NEW.technician_id <=> OLD.technician_id)
       AND OLD.status NOT IN ('SUBMITTED','ASSIGNED') THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'A-02: technician cannot change after the request is quoted';
    END IF;

    IF NEW.status <> OLD.status THEN
        IF NOT (   (OLD.status = 'SUBMITTED'        AND NEW.status = 'ASSIGNED')
                OR (OLD.status = 'ASSIGNED'         AND NEW.status = 'QUOTED')
                OR (OLD.status = 'QUOTED'           AND NEW.status IN ('IN_REPAIR','CLOSED_DECLINED'))
                OR (OLD.status = 'IN_REPAIR'        AND NEW.status = 'REPAIR_COMPLETED')
                OR (OLD.status = 'REPAIR_COMPLETED' AND NEW.status = 'RETURNED')) THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'A-06: invalid service request status transition';
        END IF;

        IF NEW.status = 'QUOTED' AND NOT EXISTS
           (SELECT 1 FROM quote WHERE request_id = NEW.request_id) THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'FR-03: status QUOTED requires a quote';
        END IF;

        IF NEW.status = 'CLOSED_DECLINED' AND NOT EXISTS
           (SELECT 1 FROM quote WHERE request_id = NEW.request_id
                                  AND decision = 'DECLINED') THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'FR-05: status CLOSED_DECLINED requires a declined quote';
        END IF;

        IF NEW.status = 'IN_REPAIR' AND NOT EXISTS
           (SELECT 1 FROM repair WHERE request_id = NEW.request_id) THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'FR-06: status IN_REPAIR requires a started repair';
        END IF;

        IF NEW.status = 'REPAIR_COMPLETED' AND NOT EXISTS
           (SELECT 1 FROM repair WHERE request_id = NEW.request_id
                                   AND completed_at IS NOT NULL) THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'FR-07: status REPAIR_COMPLETED requires a completed repair';
        END IF;
    END IF;
END//

-- FR-03: a quote can only be created for an ASSIGNED request, as PENDING
CREATE TRIGGER trg_quote_bi_check_request
BEFORE INSERT ON quote
FOR EACH ROW
BEGIN
    IF (SELECT status FROM service_request
        WHERE request_id = NEW.request_id) <> 'ASSIGNED' THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'FR-03: a quote can only be created for an ASSIGNED request';
    END IF;
    IF NEW.decision <> 'PENDING' THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'FR-03: a new quote must be PENDING';
    END IF;
END//

-- FR-03: creating the quote moves the request to QUOTED
CREATE TRIGGER trg_quote_ai_set_quoted
AFTER INSERT ON quote
FOR EACH ROW
BEGIN
    UPDATE service_request SET status = 'QUOTED'
    WHERE request_id = NEW.request_id;
END//

-- FR-04: the customer's decision is final once recorded
CREATE TRIGGER trg_quote_bu_final_decision
BEFORE UPDATE ON quote
FOR EACH ROW
BEGIN
    IF OLD.decision <> 'PENDING' AND NEW.decision <> OLD.decision THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'FR-04: the quote decision is final and cannot be changed';
    END IF;
END//

-- FR-05: a declined quote closes the request without a repair
CREATE TRIGGER trg_quote_au_declined
AFTER UPDATE ON quote
FOR EACH ROW
BEGIN
    IF NEW.decision = 'DECLINED' AND OLD.decision = 'PENDING' THEN
        UPDATE service_request SET status = 'CLOSED_DECLINED'
        WHERE request_id = NEW.request_id;
    END IF;
END//

-- FR-06: "A repair cannot begin before the quote is accepted."
CREATE TRIGGER trg_repair_bi_requires_accepted_quote
BEFORE INSERT ON repair
FOR EACH ROW
BEGIN
    DECLARE v_decision   VARCHAR(10);
    DECLARE v_decided_at DATETIME;

    SET v_decision   = (SELECT decision   FROM quote WHERE request_id = NEW.request_id);
    SET v_decided_at = (SELECT decided_at FROM quote WHERE request_id = NEW.request_id);

    IF v_decision IS NULL OR v_decision <> 'ACCEPTED' THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'FR-06: repair cannot start before the quote is accepted';
    END IF;
    IF NEW.started_at < v_decided_at THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'FR-06: repair cannot start before the acceptance date';
    END IF;
END//

-- FR-06: starting the repair moves the request to IN_REPAIR
CREATE TRIGGER trg_repair_ai_set_in_repair
AFTER INSERT ON repair
FOR EACH ROW
BEGIN
    UPDATE service_request SET status = 'IN_REPAIR'
    WHERE request_id = NEW.request_id;
END//

-- FR-07: completing the repair moves the request to REPAIR_COMPLETED
CREATE TRIGGER trg_repair_au_completed
AFTER UPDATE ON repair
FOR EACH ROW
BEGIN
    IF OLD.completed_at IS NULL AND NEW.completed_at IS NOT NULL THEN
        UPDATE service_request SET status = 'REPAIR_COMPLETED'
        WHERE request_id = NEW.request_id;
    END IF;
END//

DELIMITER ;

-- =====================================================================
-- Final exam: rule-based alerts module (FR-09, FR-10, FR-11)
-- Thresholds are stored in alert_rule; v_active_alert evaluates the rules
-- on the existing quote and repair data every time it is read, so alerts
-- appear and disappear as soon as the data changes.
-- =====================================================================
CREATE TABLE alert_rule (
    rule_code      VARCHAR(30)  PRIMARY KEY,
    description    VARCHAR(200) NOT NULL,
    threshold_days INT          NOT NULL,
    updated_at     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT ck_alert_threshold CHECK (threshold_days BETWEEN 1 AND 365)
);

INSERT INTO alert_rule (rule_code, description, threshold_days) VALUES
('QUOTE_PENDING',  'Quote awaiting a customer decision for at least N days (FR-09)', 3),
('REPAIR_OVERDUE', 'Repair in progress for at least N days without completion (FR-10)', 7);

CREATE VIEW v_active_alert AS
SELECT  ar.rule_code, sr.request_id, q.quote_id,
        q.created_at AS since, ar.threshold_days,
        c.full_name AS customer, CONCAT(d.brand, ' ', d.model) AS device
FROM    quote q
JOIN    service_request sr ON sr.request_id = q.request_id
JOIN    device d           ON d.device_id   = sr.device_id
JOIN    customer c         ON c.customer_id = d.customer_id
JOIN    alert_rule ar      ON ar.rule_code  = 'QUOTE_PENDING'
WHERE   q.decision = 'PENDING'
  AND   q.created_at <= NOW() - INTERVAL ar.threshold_days DAY
UNION ALL
SELECT  ar.rule_code, sr.request_id, NULL AS quote_id,
        r.started_at AS since, ar.threshold_days,
        c.full_name AS customer, CONCAT(d.brand, ' ', d.model) AS device
FROM    repair r
JOIN    service_request sr ON sr.request_id = r.request_id
JOIN    device d           ON d.device_id   = sr.device_id
JOIN    customer c         ON c.customer_id = d.customer_id
JOIN    alert_rule ar      ON ar.rule_code  = 'REPAIR_OVERDUE'
WHERE   sr.status = 'IN_REPAIR'
  AND   r.completed_at IS NULL
  AND   r.started_at <= NOW() - INTERVAL ar.threshold_days DAY;
