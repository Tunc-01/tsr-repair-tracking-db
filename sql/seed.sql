-- =====================================================================
-- SE 342 Midterm Project - Technical Service and Repair Tracking System
-- File : seed.sql   (run AFTER schema.sql)
-- The sample data is loaded by walking through the real workflow, so every
-- trigger and constraint is exercised. Statuses are never typed in directly
-- after SUBMITTED; they change through assignment, quotes and repairs.
--
-- Final state after this script:
--   #1, #2   SUBMITTED         (not assigned yet)
--   #3, #4   ASSIGNED          (waiting for inspection)
--   #5-#7    QUOTED            (quote PENDING  -> Query 2)
--   #8       IN_REPAIR         (quote ACCEPTED, repair started)
--   #9       REPAIR_COMPLETED  (quote ACCEPTED, repair finished)
--   #10      RETURNED          (device returned to the customer)
--   #11, #12 CLOSED_DECLINED   (quote DECLINED, no repair)
-- =====================================================================

USE tsr_db;

-- ---------------------------------------------------------------------
-- Master data
-- ---------------------------------------------------------------------
INSERT INTO customer (customer_id, full_name, phone, email, created_at) VALUES
(1, 'Ayse Kara',    '+905321110001', 'ayse.kara@mail.com',    '2026-11-01 10:00:00'),
(2, 'Burak Celik',  '+905321110002', 'burak.celik@mail.com',  '2026-11-02 11:30:00'),
(3, 'Can Ozturk',   '+905321110003', 'can.ozturk@mail.com',   '2026-11-03 09:15:00'),
(4, 'Deniz Aydin',  '+905321110004', 'deniz.aydin@mail.com',  '2026-11-05 14:20:00'),
(5, 'Ece Yildiz',   '+905321110005', NULL,                    '2026-11-06 16:45:00'),
(6, 'Fatih Arslan', '+905321110006', 'fatih.arslan@mail.com', '2026-11-08 08:50:00');

INSERT INTO coordinator (coordinator_id, full_name, email) VALUES
(1, 'Selin Koc',   'selin.koc@tsr.com'),
(2, 'Murat Polat', 'murat.polat@tsr.com');

INSERT INTO technician (technician_id, full_name, email, specialty, is_active) VALUES
(1, 'Ahmet Yilmaz', 'ahmet.yilmaz@tsr.com', 'Laptops',         TRUE),
(2, 'Elif Kaya',    'elif.kaya@tsr.com',    'Smartphones',     TRUE),
(3, 'Mehmet Demir', 'mehmet.demir@tsr.com', 'Home appliances', TRUE),
(4, 'Zeynep Sahin', 'zeynep.sahin@tsr.com', 'Tablets',         FALSE);  -- inactive

INSERT INTO device (device_id, customer_id, device_type, brand, model, serial_number) VALUES
(1,  1, 'Laptop',          'Lenovo',  'ThinkPad E14',   'LNV-E14-0001'),
(2,  1, 'Smartphone',      'Samsung', 'Galaxy S23',     'SMS-S23-0002'),
(3,  2, 'Laptop',          'HP',      'Pavilion 15',    'HP-P15-0003'),
(4,  2, 'Washing machine', 'Arcelik', '9100 M',         'ARC-9100-0004'),
(5,  3, 'Smartphone',      'Apple',   'iPhone 14',      'APL-I14-0005'),
(6,  3, 'Laptop',          'Asus',    'VivoBook 16',    'ASU-V16-0006'),
(7,  4, 'Refrigerator',    'Bosch',   'KGN56',          'BSH-KGN-0007'),
(8,  4, 'Laptop',          'Dell',    'Inspiron 3520',  'DEL-I35-0008'),
(9,  5, 'Smartphone',      'Xiaomi',  'Redmi Note 12',  'XIA-RN12-0009'),
(10, 5, 'Laptop',          'Apple',   'MacBook Air M2', 'APL-MBA-0010'),
(11, 6, 'Dishwasher',      'Beko',    'DIN 28',         'BEK-D28-0011'),
(12, 6, 'Laptop',          'Acer',    'Aspire 5',       'ACR-A5-0012');

-- ---------------------------------------------------------------------
-- FR-01: customers open service requests (status = SUBMITTED by default)
-- ---------------------------------------------------------------------
INSERT INTO service_request (request_id, device_id, fault_description, created_at) VALUES
(1,  2,  'Screen flickers and turns black randomly',    '2026-12-07 09:00:00'),
(2,  11, 'Does not drain water at the end of the cycle', '2026-12-07 15:30:00'),
(3,  1,  'Laptop does not power on',                     '2026-12-04 10:00:00'),
(4,  5,  'Battery drains in two hours',                  '2026-12-05 11:00:00'),
(5,  3,  'Keyboard keys not responding',                 '2026-11-28 09:30:00'),
(6,  9,  'Cracked screen after a drop',                  '2026-11-30 14:00:00'),
(7,  7,  'Fridge is not cooling',                        '2026-12-01 08:45:00'),
(8,  6,  'Overheats and shuts down under load',          '2026-11-22 10:00:00'),
(9,  10, 'Charging port damaged',                        '2026-11-20 13:00:00'),
(10, 8,  'Hard disk failure, OS does not boot',          '2026-11-15 09:00:00'),
(11, 4,  'Drum makes loud noise while spinning',         '2026-11-18 16:00:00'),
(12, 12, 'Wi-Fi card not detected',                      '2026-11-25 10:15:00');

-- ---------------------------------------------------------------------
-- FR-02: the coordinator assigns requests #3-#12 to technicians
-- ---------------------------------------------------------------------
UPDATE service_request SET status = 'ASSIGNED', coordinator_id = 1, technician_id = 1, assigned_at = '2026-12-04 12:00:00' WHERE request_id = 3;
UPDATE service_request SET status = 'ASSIGNED', coordinator_id = 2, technician_id = 2, assigned_at = '2026-12-05 13:30:00' WHERE request_id = 4;
UPDATE service_request SET status = 'ASSIGNED', coordinator_id = 1, technician_id = 1, assigned_at = '2026-11-28 11:00:00' WHERE request_id = 5;
UPDATE service_request SET status = 'ASSIGNED', coordinator_id = 2, technician_id = 2, assigned_at = '2026-11-30 15:00:00' WHERE request_id = 6;
UPDATE service_request SET status = 'ASSIGNED', coordinator_id = 1, technician_id = 3, assigned_at = '2026-12-01 10:00:00' WHERE request_id = 7;
UPDATE service_request SET status = 'ASSIGNED', coordinator_id = 2, technician_id = 1, assigned_at = '2026-11-22 11:00:00' WHERE request_id = 8;
UPDATE service_request SET status = 'ASSIGNED', coordinator_id = 1, technician_id = 2, assigned_at = '2026-11-20 14:00:00' WHERE request_id = 9;
UPDATE service_request SET status = 'ASSIGNED', coordinator_id = 1, technician_id = 1, assigned_at = '2026-11-15 10:30:00' WHERE request_id = 10;
UPDATE service_request SET status = 'ASSIGNED', coordinator_id = 2, technician_id = 3, assigned_at = '2026-11-18 17:00:00' WHERE request_id = 11;
UPDATE service_request SET status = 'ASSIGNED', coordinator_id = 1, technician_id = 1, assigned_at = '2026-11-25 11:00:00' WHERE request_id = 12;

-- ---------------------------------------------------------------------
-- FR-03: technicians inspect the devices and prepare quotes
--        (trigger moves each request to QUOTED; total_amount is generated)
-- ---------------------------------------------------------------------
INSERT INTO quote (quote_id, request_id, inspection_notes, labor_cost, parts_cost, created_at) VALUES
(1, 5,  'Keyboard ribbon cable broken, keyboard replacement needed',  600.00, 1450.00, '2026-11-29 10:00:00'),
(2, 6,  'Display assembly must be replaced',                          500.00, 3200.00, '2026-12-01 09:30:00'),
(3, 7,  'Gas leak in cooling circuit, recharge and seal',             900.00,  750.00, '2026-12-02 15:00:00'),
(4, 8,  'Thermal paste dried, fan bearing worn',                      400.00,  350.00, '2026-11-23 10:00:00'),
(5, 9,  'USB-C charging port replacement',                            700.00,  900.00, '2026-11-21 11:00:00'),
(6, 10, 'HDD failed, replace with SSD and reinstall OS',              500.00, 1800.00, '2026-11-16 12:00:00'),
(7, 11, 'Drum bearing replacement required',                         1200.00, 1600.00, '2026-11-19 10:00:00'),
(8, 12, 'Wi-Fi module replacement required',                          300.00,  650.00, '2026-11-26 09:00:00');

-- ---------------------------------------------------------------------
-- FR-04 / FR-05: customers decide (quotes 1-3 stay PENDING)
--        DECLINED -> trigger closes the request as CLOSED_DECLINED
-- ---------------------------------------------------------------------
UPDATE quote SET decision = 'ACCEPTED', decided_at = '2026-11-23 18:00:00' WHERE quote_id = 4;
UPDATE quote SET decision = 'ACCEPTED', decided_at = '2026-11-21 16:00:00' WHERE quote_id = 5;
UPDATE quote SET decision = 'ACCEPTED', decided_at = '2026-11-16 19:00:00' WHERE quote_id = 6;
UPDATE quote SET decision = 'DECLINED', decided_at = '2026-11-20 09:00:00' WHERE quote_id = 7;
UPDATE quote SET decision = 'DECLINED', decided_at = '2026-11-26 20:00:00' WHERE quote_id = 8;

-- ---------------------------------------------------------------------
-- FR-06: repairs start only for ACCEPTED quotes (trigger -> IN_REPAIR)
-- ---------------------------------------------------------------------
INSERT INTO repair (repair_id, request_id, started_at, repair_notes) VALUES
(1, 8,  '2026-11-24 09:00:00', 'Fan replacement in progress'),
(2, 9,  '2026-11-22 09:00:00', 'Charging port replacement'),
(3, 10, '2026-11-17 09:00:00', 'SSD installation and OS reinstall');

-- ---------------------------------------------------------------------
-- FR-07: repairs are completed (trigger -> REPAIR_COMPLETED) ...
-- ---------------------------------------------------------------------
UPDATE repair SET completed_at = '2026-11-23 15:00:00', repair_notes = 'Charging port replaced and tested'            WHERE repair_id = 2;
UPDATE repair SET completed_at = '2026-11-19 16:00:00', repair_notes = 'SSD installed, OS reinstalled, data restored' WHERE repair_id = 3;

-- ... and the coordinator returns device #10 to its customer
UPDATE service_request SET status = 'RETURNED', returned_at = '2026-11-21 17:00:00' WHERE request_id = 10;
