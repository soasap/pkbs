-- Removes made-up test people (@example.com) that were loaded into the LIVE database pkbs by mistake (13 Dec 2026).
-- Run in MySQL Workbench on the "PKBS Prod" connection. Real accounts (like the Super Admin) are not touched.
-- Safe to run more than once.
USE pkbs;
SET SQL_SAFE_UPDATES = 0;                                       -- Workbench safe mode off for this script only

DELETE FROM pk_users WHERE email LIKE '%@example.com';          -- profiles, photos, interests... go with them
DELETE FROM pk_departed WHERE note = 'test data';
DELETE FROM pk_audit WHERE actor_id IS NULL AND target_id IS NULL;
DELETE FROM pk_reports WHERE reporter_id IS NULL AND target_id IS NULL;
UPDATE pk_site_switch SET live = FALSE, visit_fee = NULL WHERE id = 1;   -- back to Coming Soon
SET SQL_SAFE_UPDATES = 1;                                       -- safe mode back on

-- Check: only real accounts should be left, and the Super Admin must be there.
SELECT COUNT(*) AS accounts_left FROM pk_users;
SELECT id, email, role FROM pk_users WHERE role = 3;
SELECT live FROM pk_site_switch WHERE id = 1;
