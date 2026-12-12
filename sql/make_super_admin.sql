-- Makes an existing account the Super Admin, in MySQL Workbench (D78: never a button on the site).
-- 1. The person joins on the site with their email first.
-- 2. Open the PKBS Prod connection (or PKBS Test), File > Open SQL Script > sql/make_super_admin.sql.
-- 3. Replace their@email.com in both places, then press the lightning button (Execute all).

UPDATE pk_users SET role = 3, email_verified = 1, admin_id = NULL WHERE email = 'their@email.com';

UPDATE pk_profiles SET status = 'approved', approved_at = UTC_TIMESTAMP()
 WHERE user_id = (SELECT id FROM (SELECT id FROM pk_users WHERE email = 'their@email.com') AS u);

-- Check: everyone who is Super Admin now
SELECT id, email, role FROM pk_users WHERE role = 3;
