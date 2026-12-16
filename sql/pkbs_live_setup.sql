-- PKBS LIVE (production) database setup for MySQL Workbench.
-- Made by scripts/make_workbench_sql.py from app/db.py. Do not edit by hand; run the script again instead.
-- Safe to run again: creates only what is missing. Deletes nothing. No test members.
-- Open the pelli connection, open this file, press the lightning button (Execute all).

CREATE DATABASE IF NOT EXISTS pkbs DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE pkbs;

-- ---------- tables ----------
CREATE TABLE IF NOT EXISTS pk_users (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  email VARCHAR(255) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  role SMALLINT NOT NULL DEFAULT 1 CHECK (role IN (1, 2, 3)),
  email_verified SMALLINT NOT NULL DEFAULT 0 CHECK (email_verified IN (0, 1)),
  is_active SMALLINT NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
  session_version INTEGER NOT NULL DEFAULT 1,
  plan VARCHAR(20) NOT NULL DEFAULT 'free' CHECK (plan IN ('free', 'premium')),
  plan_until DATETIME NULL,
  stripe_customer VARCHAR(64) NULL,
  created_at DATETIME NOT NULL,
  last_login_at DATETIME NULL,
  admin_id BIGINT NULL,
  can_geo SMALLINT NOT NULL DEFAULT 0 CHECK (can_geo IN (0, 1)),
  returned_from BIGINT NULL,
  family_hash VARCHAR(255) NULL,
  daily_email SMALLINT NOT NULL DEFAULT 1 CHECK (daily_email IN (0, 1)),
  boost_until DATETIME NULL,
  FOREIGN KEY (admin_id) REFERENCES pk_users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS pk_profiles (
  user_id BIGINT NOT NULL PRIMARY KEY,
  status VARCHAR(12) NOT NULL DEFAULT 'draft' CHECK (status IN ('draft', 'pending', 'approved', 'rejected')),
  reject_reason VARCHAR(300) NULL,
  hidden SMALLINT NOT NULL DEFAULT 0 CHECK (hidden IN (0, 1)),
  created_for VARCHAR(20) NULL,
  first_name VARCHAR(50) NULL,
  last_name VARCHAR(50) NULL,
  gender VARCHAR(10) NOT NULL CHECK (gender IN ('Woman', 'Man')),
  looking_for VARCHAR(10) NOT NULL CHECK (looking_for IN ('Woman', 'Man')),
  birth_date DATE NOT NULL,
  height_cm SMALLINT NULL CHECK (height_cm IS NULL OR height_cm BETWEEN 120 AND 230),
  marital_status VARCHAR(20) NULL,
  has_children VARCHAR(30) NULL,
  mother_tongue VARCHAR(30) NULL,
  religion VARCHAR(30) NULL,
  community VARCHAR(80) NULL,
  community_no_bar SMALLINT NOT NULL DEFAULT 0,
  city VARCHAR(80) NULL,
  state VARCHAR(30) NULL,
  country VARCHAR(40) NOT NULL DEFAULT 'United States',
  residency VARCHAR(30) NULL,
  grew_up_in VARCHAR(40) NULL,
  education VARCHAR(40) NULL,
  education_field VARCHAR(80) NULL,
  profession VARCHAR(80) NULL,
  employer VARCHAR(80) NULL,
  income VARCHAR(30) NULL,
  diet VARCHAR(20) NULL,
  smoke VARCHAR(12) NULL,
  drink VARCHAR(12) NULL,
  family_type VARCHAR(20) NULL,
  family_values VARCHAR(20) NULL,
  father_occupation VARCHAR(80) NULL,
  mother_occupation VARCHAR(80) NULL,
  siblings VARCHAR(120) NULL,
  about TEXT NULL,
  star VARCHAR(30) NULL,
  rasi VARCHAR(30) NULL,
  manglik VARCHAR(12) NULL,
  birth_time VARCHAR(10) NULL,
  birth_place VARCHAR(80) NULL,
  phone VARCHAR(30) NULL,
  phone_verified SMALLINT NOT NULL DEFAULT 0,
  id_verified SMALLINT NOT NULL DEFAULT 0,
  photo_visibility VARCHAR(12) NOT NULL DEFAULT 'members' CHECK (photo_visibility IN ('members', 'accepted', 'hidden')),
  pref_age_min SMALLINT NULL,
  pref_age_max SMALLINT NULL,
  pref_height_min SMALLINT NULL,
  pref_height_max SMALLINT NULL,
  pref_marital VARCHAR(120) NULL,
  pref_religions VARCHAR(200) NULL,
  pref_tongues VARCHAR(300) NULL,
  pref_states VARCHAR(600) NULL,
  pref_education VARCHAR(40) NULL,
  pref_diet VARCHAR(20) NULL,
  sub_caste VARCHAR(80) NULL,
  gothram VARCHAR(60) NULL,
  physical_status VARCHAR(30) NULL,
  weight VARCHAR(20) NULL,
  body_type VARCHAR(20) NULL,
  blood_group VARCHAR(5) NULL,
  citizenship VARCHAR(40) NULL,
  native_state VARCHAR(40) NULL,
  native_place VARCHAR(80) NULL,
  zip_code VARCHAR(10) NULL,
  college VARCHAR(120) NULL,
  employed_in VARCHAR(40) NULL,
  work_city VARCHAR(80) NULL,
  family_status VARCHAR(30) NULL,
  family_location VARCHAR(80) NULL,
  family_country VARCHAR(40) NULL,
  family_state VARCHAR(60) NULL,
  family_city VARCHAR(80) NULL,
  father_caste VARCHAR(80) NULL,
  mother_caste VARCHAR(80) NULL,
  brothers_detail VARCHAR(200) NULL,
  sisters_detail VARCHAR(200) NULL,
  brothers VARCHAR(3) NULL,
  brothers_married VARCHAR(3) NULL,
  sisters VARCHAR(3) NULL,
  sisters_married VARCHAR(3) NULL,
  about_family VARCHAR(1000) NULL,
  hobbies VARCHAR(600) NULL,
  languages_known VARCHAR(300) NULL,
  horoscope_match VARCHAR(20) NULL,
  contact_person VARCHAR(60) NULL,
  contact_relation VARCHAR(20) NULL,
  alt_phone VARCHAR(30) NULL,
  call_time VARCHAR(40) NULL,
  pref_community VARCHAR(200) NULL,
  pref_residency VARCHAR(200) NULL,
  pref_profession VARCHAR(200) NULL,
  pref_income VARCHAR(30) NULL,
  pref_smoke VARCHAR(20) NULL,
  pref_drink VARCHAR(20) NULL,
  pref_manglik VARCHAR(20) NULL,
  pref_physical VARCHAR(20) NULL,
  pref_about VARCHAR(1000) NULL,
  visited_at DATETIME NULL,
  visited_by BIGINT NULL,
  photo_verified_at DATETIME NULL,
  photo_verified_by BIGINT NULL,
  updated_at DATETIME NULL,
  approved_at DATETIME NULL,
  FOREIGN KEY (user_id) REFERENCES pk_users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS pk_photos (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  user_id BIGINT NOT NULL,
  data MEDIUMBLOB NOT NULL,
  thumb MEDIUMBLOB NOT NULL,
  status VARCHAR(12) NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'rejected')),
  is_main SMALLINT NOT NULL DEFAULT 0 CHECK (is_main IN (0, 1)),
  created_at DATETIME NOT NULL,
  FOREIGN KEY (user_id) REFERENCES pk_users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS pk_interests (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  from_id BIGINT NOT NULL,
  to_id BIGINT NOT NULL,
  status VARCHAR(10) NOT NULL DEFAULT 'sent' CHECK (status IN ('sent', 'accepted', 'declined')),
  note VARCHAR(300) NULL,
  created_at DATETIME NOT NULL,
  answered_at DATETIME NULL,
  UNIQUE (from_id, to_id),
  CHECK (from_id <> to_id),
  FOREIGN KEY (from_id) REFERENCES pk_users(id) ON DELETE CASCADE,
  FOREIGN KEY (to_id) REFERENCES pk_users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS pk_messages (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  from_id BIGINT NOT NULL,
  to_id BIGINT NOT NULL,
  body VARCHAR(2000) NOT NULL,
  created_at DATETIME NOT NULL,
  read_at DATETIME NULL,
  CHECK (from_id <> to_id),
  FOREIGN KEY (from_id) REFERENCES pk_users(id) ON DELETE CASCADE,
  FOREIGN KEY (to_id) REFERENCES pk_users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS pk_shortlist (
  user_id BIGINT NOT NULL,
  target_id BIGINT NOT NULL,
  created_at DATETIME NOT NULL,
  PRIMARY KEY (user_id, target_id),
  CHECK (user_id <> target_id),
  FOREIGN KEY (user_id) REFERENCES pk_users(id) ON DELETE CASCADE,
  FOREIGN KEY (target_id) REFERENCES pk_users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS pk_blocks (
  user_id BIGINT NOT NULL,
  target_id BIGINT NOT NULL,
  created_at DATETIME NOT NULL,
  PRIMARY KEY (user_id, target_id),
  CHECK (user_id <> target_id),
  FOREIGN KEY (user_id) REFERENCES pk_users(id) ON DELETE CASCADE,
  FOREIGN KEY (target_id) REFERENCES pk_users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS pk_views (
  viewer_id BIGINT NOT NULL,
  viewed_id BIGINT NOT NULL,
  viewed_at DATETIME NOT NULL,
  PRIMARY KEY (viewer_id, viewed_id),
  FOREIGN KEY (viewer_id) REFERENCES pk_users(id) ON DELETE CASCADE,
  FOREIGN KEY (viewed_id) REFERENCES pk_users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS pk_reports (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  reporter_id BIGINT NULL,
  target_id BIGINT NULL,
  reason VARCHAR(40) NOT NULL,
  details VARCHAR(1000) NULL,
  status VARCHAR(12) NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'action', 'dismissed')),
  created_at DATETIME NOT NULL,
  handled_by BIGINT NULL,
  handled_at DATETIME NULL,
  FOREIGN KEY (reporter_id) REFERENCES pk_users(id) ON DELETE SET NULL,
  FOREIGN KEY (target_id) REFERENCES pk_users(id) ON DELETE SET NULL,
  FOREIGN KEY (handled_by) REFERENCES pk_users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS pk_audit (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  actor_id BIGINT NULL,
  target_id BIGINT NULL,
  action VARCHAR(50) NOT NULL,
  details VARCHAR(500) NULL,
  created_at DATETIME NOT NULL,
  FOREIGN KEY (actor_id) REFERENCES pk_users(id) ON DELETE SET NULL,
  FOREIGN KEY (target_id) REFERENCES pk_users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS pk_login_events (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  user_id BIGINT NOT NULL,
  event_type VARCHAR(10) NOT NULL CHECK (event_type IN ('login', 'signup')),
  ip_hash VARCHAR(64) NULL,
  country VARCHAR(60) NULL,
  country_code VARCHAR(2) NULL,
  region VARCHAR(80) NULL,
  city VARCHAR(80) NULL,
  latitude DECIMAL(7, 2) NULL,
  longitude DECIMAL(7, 2) NULL,
  created_at DATETIME NOT NULL,
  FOREIGN KEY (user_id) REFERENCES pk_users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS pk_departed (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  email_hash VARCHAR(64) NOT NULL,
  former_ref VARCHAR(12) NULL,
  joined_at DATETIME NULL,
  left_at DATETIME NOT NULL,
  how VARCHAR(12) NOT NULL DEFAULT 'self' CHECK (how IN ('self', 'removed')),
  reason VARCHAR(40) NULL,
  note VARCHAR(300) NULL,
  gender VARCHAR(10) NULL,
  birth_year SMALLINT NULL,
  state VARCHAR(30) NULL,
  city VARCHAR(80) NULL,
  community VARCHAR(80) NULL,
  plan VARCHAR(20) NULL,
  was_suspended SMALLINT NOT NULL DEFAULT 0 CHECK (was_suspended IN (0, 1)),
  former_admin_id BIGINT NULL,
  FOREIGN KEY (former_admin_id) REFERENCES pk_users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS pk_calls (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  caller_id BIGINT NULL,
  member_id BIGINT NOT NULL,
  room VARCHAR(64) NOT NULL UNIQUE,
  kind VARCHAR(10) NOT NULL DEFAULT 'video' CHECK (kind IN ('video', 'voice')),
  created_at DATETIME NOT NULL,
  ended_at DATETIME NULL,
  FOREIGN KEY (caller_id) REFERENCES pk_users(id) ON DELETE SET NULL,
  FOREIGN KEY (member_id) REFERENCES pk_users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS pk_member_log (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  member_id BIGINT NOT NULL,
  author_id BIGINT NULL,
  kind VARCHAR(12) NOT NULL DEFAULT 'note' CHECK (kind IN ('note', 'visit', 'call', 'concern', 'escalate')),
  body VARCHAR(4000) NOT NULL,
  created_at DATETIME NOT NULL,
  resolved_at DATETIME NULL,
  resolved_by BIGINT NULL,
  FOREIGN KEY (member_id) REFERENCES pk_users(id) ON DELETE CASCADE,
  FOREIGN KEY (author_id) REFERENCES pk_users(id) ON DELETE SET NULL,
  FOREIGN KEY (resolved_by) REFERENCES pk_users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS pk_references (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  member_id BIGINT NOT NULL,
  name VARCHAR(80) NOT NULL,
  relation VARCHAR(40) NULL,
  phone VARCHAR(30) NULL,
  city VARCHAR(80) NULL,
  status VARCHAR(12) NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'confirmed', 'not_reached')),
  checked_by BIGINT NULL,
  checked_at DATETIME NULL,
  created_at DATETIME NOT NULL,
  FOREIGN KEY (member_id) REFERENCES pk_users(id) ON DELETE CASCADE,
  FOREIGN KEY (checked_by) REFERENCES pk_users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS pk_meetings (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  a_id BIGINT NOT NULL,
  b_id BIGINT NOT NULL,
  arranged_by BIGINT NULL,
  meet_at DATETIME NOT NULL,
  place VARCHAR(200) NOT NULL,
  status VARCHAR(10) NOT NULL DEFAULT 'planned' CHECK (status IN ('planned', 'done', 'cancelled')),
  note VARCHAR(500) NULL,
  created_at DATETIME NOT NULL,
  CHECK (a_id <> b_id),
  FOREIGN KEY (a_id) REFERENCES pk_users(id) ON DELETE CASCADE,
  FOREIGN KEY (b_id) REFERENCES pk_users(id) ON DELETE CASCADE,
  FOREIGN KEY (arranged_by) REFERENCES pk_users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS pk_vendors (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  kind VARCHAR(20) NOT NULL,                       -- D115: kinds listed in choices.VENDOR_KINDS
  name VARCHAR(120) NOT NULL,
  city VARCHAR(80) NULL,
  state VARCHAR(30) NULL,
  phone VARCHAR(30) NULL,
  website VARCHAR(200) NULL,
  note VARCHAR(300) NULL,
  added_by BIGINT NULL,
  created_at DATETIME NOT NULL,
  status VARCHAR(10) NOT NULL DEFAULT 'approved' CHECK (status IN ('pending', 'approved', 'rejected')),
  contact_name VARCHAR(80) NULL,
  email VARCHAR(255) NULL,
  about VARCHAR(1000) NULL,
  price_range VARCHAR(40) NULL,
  verified_at DATETIME NULL,
  verified_by BIGINT NULL,
  featured_until DATE NULL,
  FOREIGN KEY (added_by) REFERENCES pk_users(id) ON DELETE SET NULL,
  FOREIGN KEY (verified_by) REFERENCES pk_users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS pk_vendor_reviews (
  vendor_id BIGINT NOT NULL,
  user_id BIGINT NOT NULL,
  rating SMALLINT NOT NULL CHECK (rating BETWEEN 1 AND 5),
  review VARCHAR(1000) NULL,
  created_at DATETIME NOT NULL,
  PRIMARY KEY (vendor_id, user_id),
  FOREIGN KEY (vendor_id) REFERENCES pk_vendors(id) ON DELETE CASCADE,
  FOREIGN KEY (user_id) REFERENCES pk_users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS pk_events (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  title VARCHAR(120) NOT NULL,
  state VARCHAR(30) NOT NULL,
  city VARCHAR(80) NULL,
  place VARCHAR(200) NULL,
  starts_at DATETIME NOT NULL,
  note VARCHAR(500) NULL,
  created_by BIGINT NULL,
  created_at DATETIME NOT NULL,
  FOREIGN KEY (created_by) REFERENCES pk_users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS pk_event_rsvps (
  event_id BIGINT NOT NULL,
  user_id BIGINT NOT NULL,
  people SMALLINT NOT NULL DEFAULT 1 CHECK (people BETWEEN 1 AND 10),
  created_at DATETIME NOT NULL,
  PRIMARY KEY (event_id, user_id),
  FOREIGN KEY (event_id) REFERENCES pk_events(id) ON DELETE CASCADE,
  FOREIGN KEY (user_id) REFERENCES pk_users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS pk_visit_slots (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  admin_id BIGINT NOT NULL,
  starts_at DATETIME NOT NULL,
  minutes SMALLINT NOT NULL DEFAULT 90 CHECK (minutes BETWEEN 15 AND 480),
  status VARCHAR(10) NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'booked', 'done', 'cancelled')),
  member_id BIGINT NULL,
  booked_at DATETIME NULL,
  note VARCHAR(300) NULL,
  created_at DATETIME NOT NULL,
  UNIQUE (admin_id, starts_at),
  FOREIGN KEY (admin_id) REFERENCES pk_users(id) ON DELETE CASCADE,
  FOREIGN KEY (member_id) REFERENCES pk_users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS pk_stories (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  a_id BIGINT NULL,
  b_id BIGINT NULL,
  a_name VARCHAR(50) NOT NULL,
  b_name VARCHAR(50) NOT NULL,
  city VARCHAR(80) NULL,
  state VARCHAR(30) NULL,
  wedding_date DATE NULL,
  story VARCHAR(2000) NOT NULL,
  b_agreed SMALLINT NOT NULL DEFAULT 0 CHECK (b_agreed IN (0, 1)),
  status VARCHAR(16) NOT NULL DEFAULT 'waiting_partner'
    CHECK (status IN ('waiting_partner', 'pending', 'approved', 'rejected')),
  approved_by BIGINT NULL,
  approved_at DATETIME NULL,
  created_at DATETIME NOT NULL,
  FOREIGN KEY (a_id) REFERENCES pk_users(id) ON DELETE SET NULL,
  FOREIGN KEY (b_id) REFERENCES pk_users(id) ON DELETE SET NULL,
  FOREIGN KEY (approved_by) REFERENCES pk_users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS pk_planners (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  email VARCHAR(255) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  name VARCHAR(80) NOT NULL,
  phone VARCHAR(30) NULL,
  is_active SMALLINT NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
  session_version INTEGER NOT NULL DEFAULT 1,
  created_at DATETIME NOT NULL,
  last_login_at DATETIME NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS pk_wedding_plans (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  planner_id BIGINT NULL UNIQUE,
  user_id BIGINT NULL UNIQUE,
  wedding_date DATE NULL,
  city VARCHAR(80) NULL,
  state VARCHAR(30) NULL,
  guests INTEGER NULL,
  budget INTEGER NULL,
  notes VARCHAR(1000) NULL,
  created_at DATETIME NOT NULL,
  updated_at DATETIME NULL,
  FOREIGN KEY (planner_id) REFERENCES pk_planners(id) ON DELETE CASCADE,
  FOREIGN KEY (user_id) REFERENCES pk_users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS pk_plan_items (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  plan_id BIGINT NOT NULL,
  kind VARCHAR(20) NOT NULL,
  status VARCHAR(10) NOT NULL DEFAULT 'need' CHECK (status IN ('need', 'asked', 'booked', 'done')),
  vendor_id BIGINT NULL,
  outside_name VARCHAR(120) NULL,
  amount INTEGER NULL,
  note VARCHAR(300) NULL,
  created_at DATETIME NOT NULL,
  FOREIGN KEY (plan_id) REFERENCES pk_wedding_plans(id) ON DELETE CASCADE,
  FOREIGN KEY (vendor_id) REFERENCES pk_vendors(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS pk_vendor_leads (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  vendor_id BIGINT NULL,
  name VARCHAR(80) NOT NULL,
  email VARCHAR(255) NULL,
  phone VARCHAR(30) NULL,
  wedding_date DATE NULL,
  city VARCHAR(80) NULL,
  state VARCHAR(30) NULL,
  guests INTEGER NULL,
  message VARCHAR(1000) NULL,
  user_id BIGINT NULL,
  planner_id BIGINT NULL,
  status VARCHAR(12) NOT NULL DEFAULT 'new' CHECK (status IN ('new', 'contacted', 'booked', 'lost')),
  amount INTEGER NULL,
  commission INTEGER NULL,
  handled_by BIGINT NULL,
  created_at DATETIME NOT NULL,
  updated_at DATETIME NULL,
  FOREIGN KEY (vendor_id) REFERENCES pk_vendors(id) ON DELETE SET NULL,
  FOREIGN KEY (user_id) REFERENCES pk_users(id) ON DELETE SET NULL,
  FOREIGN KEY (planner_id) REFERENCES pk_planners(id) ON DELETE SET NULL,
  FOREIGN KEY (handled_by) REFERENCES pk_users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS pk_settings (
  name VARCHAR(60) NOT NULL PRIMARY KEY,
  value VARCHAR(2000) NULL,
  updated_by BIGINT NULL,
  updated_at DATETIME NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS pk_portal_access (
  user_id BIGINT NOT NULL,
  portal VARCHAR(20) NOT NULL,
  granted_by BIGINT NULL,
  created_at DATETIME NOT NULL,
  PRIMARY KEY (user_id, portal),
  FOREIGN KEY (user_id) REFERENCES pk_users(id) ON DELETE CASCADE,
  FOREIGN KEY (granted_by) REFERENCES pk_users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS pk_ledger (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  entry_date DATE NOT NULL,
  direction VARCHAR(3) NOT NULL CHECK (direction IN ('in', 'out')),
  category VARCHAR(30) NOT NULL,
  amount_cents INTEGER NOT NULL CHECK (amount_cents >= 0),
  description VARCHAR(300) NULL,
  source VARCHAR(10) NOT NULL DEFAULT 'manual' CHECK (source IN ('stripe', 'manual')),
  ref VARCHAR(120) NULL,
  user_id BIGINT NULL,
  vendor_id BIGINT NULL,
  lead_id BIGINT NULL,
  in_bank SMALLINT NOT NULL DEFAULT 0 CHECK (in_bank IN (0, 1)),
  added_by BIGINT NULL,
  created_at DATETIME NOT NULL,
  FOREIGN KEY (user_id) REFERENCES pk_users(id) ON DELETE SET NULL,
  FOREIGN KEY (vendor_id) REFERENCES pk_vendors(id) ON DELETE SET NULL,
  FOREIGN KEY (lead_id) REFERENCES pk_vendor_leads(id) ON DELETE SET NULL,
  FOREIGN KEY (added_by) REFERENCES pk_users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS pk_wedding_services (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  story_id BIGINT NOT NULL,
  kind VARCHAR(20) NOT NULL,
  source VARCHAR(10) NOT NULL CHECK (source IN ('pkbs', 'outside')),
  vendor_id BIGINT NULL,
  outside_name VARCHAR(120) NULL,
  booked_by BIGINT NULL,
  amount INTEGER NULL,
  note VARCHAR(300) NULL,
  added_by BIGINT NULL,
  created_at DATETIME NOT NULL,
  FOREIGN KEY (story_id) REFERENCES pk_stories(id) ON DELETE CASCADE,
  FOREIGN KEY (vendor_id) REFERENCES pk_vendors(id) ON DELETE SET NULL,
  FOREIGN KEY (booked_by) REFERENCES pk_users(id) ON DELETE SET NULL,
  FOREIGN KEY (added_by) REFERENCES pk_users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS pk_videos (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  user_id BIGINT NOT NULL UNIQUE,
  data MEDIUMBLOB NOT NULL,
  mime VARCHAR(20) NOT NULL,
  seconds SMALLINT NULL,
  status VARCHAR(10) NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'rejected')),
  checked_by BIGINT NULL,
  created_at DATETIME NOT NULL,
  FOREIGN KEY (user_id) REFERENCES pk_users(id) ON DELETE CASCADE,
  FOREIGN KEY (checked_by) REFERENCES pk_users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS pk_selfies (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  user_id BIGINT NOT NULL UNIQUE,
  data MEDIUMBLOB NOT NULL,
  created_at DATETIME NOT NULL,
  FOREIGN KEY (user_id) REFERENCES pk_users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS pk_notifications (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  user_id BIGINT NOT NULL,
  text VARCHAR(200) NOT NULL,
  link VARCHAR(200) NULL,
  read_at DATETIME NULL,
  created_at DATETIME NOT NULL,
  FOREIGN KEY (user_id) REFERENCES pk_users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS pk_daily_picks (
  user_id BIGINT NOT NULL,
  day DATE NOT NULL,
  target_id BIGINT NOT NULL,
  score SMALLINT NULL,
  PRIMARY KEY (user_id, day, target_id),
  FOREIGN KEY (user_id) REFERENCES pk_users(id) ON DELETE CASCADE,
  FOREIGN KEY (target_id) REFERENCES pk_users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS pk_saved_searches (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  user_id BIGINT NOT NULL,
  name VARCHAR(60) NOT NULL,
  query VARCHAR(500) NOT NULL,
  email_new SMALLINT NOT NULL DEFAULT 1 CHECK (email_new IN (0, 1)),
  last_sent_at DATETIME NULL,
  created_at DATETIME NOT NULL,
  FOREIGN KEY (user_id) REFERENCES pk_users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS pk_checks (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  member_id BIGINT NOT NULL,
  item VARCHAR(20) NOT NULL,
  note VARCHAR(300) NULL,
  checked_by BIGINT NULL,
  checked_at DATETIME NOT NULL,
  UNIQUE (member_id, item),
  FOREIGN KEY (member_id) REFERENCES pk_users(id) ON DELETE CASCADE,
  FOREIGN KEY (checked_by) REFERENCES pk_users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS pk_requests (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  member_id BIGINT NULL,
  kind VARCHAR(20) NOT NULL,
  amount INTEGER NULL,
  note VARCHAR(1000) NULL,
  asked_by BIGINT NULL,
  asked_at DATETIME NOT NULL,
  status VARCHAR(10) NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'declined')),
  decided_by BIGINT NULL,
  decided_at DATETIME NULL,
  decided_amount INTEGER NULL,
  reply VARCHAR(500) NULL,
  FOREIGN KEY (member_id) REFERENCES pk_users(id) ON DELETE CASCADE,
  FOREIGN KEY (asked_by) REFERENCES pk_users(id) ON DELETE SET NULL,
  FOREIGN KEY (decided_by) REFERENCES pk_users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS pk_visit_checkins (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  member_id BIGINT NOT NULL,
  staff_id BIGINT NULL,
  arrived_at DATETIME NOT NULL,
  lat DECIMAL(9,6) NULL,
  lng DECIMAL(9,6) NULL,
  accuracy_m INTEGER NULL,
  done_at DATETIME NULL,
  FOREIGN KEY (member_id) REFERENCES pk_users(id) ON DELETE CASCADE,
  FOREIGN KEY (staff_id) REFERENCES pk_users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS pk_talks (
  user_id BIGINT NOT NULL,
  other_id BIGINT NOT NULL,
  topic VARCHAR(20) NOT NULL,
  created_at DATETIME NOT NULL,
  PRIMARY KEY (user_id, other_id, topic),
  FOREIGN KEY (user_id) REFERENCES pk_users(id) ON DELETE CASCADE,
  FOREIGN KEY (other_id) REFERENCES pk_users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS pk_site_switch (
  id INTEGER NOT NULL PRIMARY KEY CHECK (id = 1),
  live BOOLEAN NOT NULL DEFAULT FALSE CHECK (live IN (0, 1))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Two small helpers: add a column or an index only when it is missing (MySQL 8 has no IF NOT EXISTS for these).
DROP PROCEDURE IF EXISTS pk_add_column;
DROP PROCEDURE IF EXISTS pk_add_index;
DROP PROCEDURE IF EXISTS pk_drop_kind_checks;
DELIMITER $$
CREATE PROCEDURE pk_add_column(IN t VARCHAR(64), IN c VARCHAR(64), IN def VARCHAR(255))
BEGIN
  IF NOT EXISTS (SELECT 1 FROM information_schema.COLUMNS
                 WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = t AND COLUMN_NAME = c) THEN
    SET @s = CONCAT('ALTER TABLE ', t, ' ADD COLUMN ', c, ' ', def);
    PREPARE st FROM @s; EXECUTE st; DEALLOCATE PREPARE st;
  END IF;
END$$
CREATE PROCEDURE pk_add_index(IN t VARCHAR(64), IN i VARCHAR(64), IN cols VARCHAR(255))
BEGIN
  IF NOT EXISTS (SELECT 1 FROM information_schema.STATISTICS
                 WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = t AND INDEX_NAME = i) THEN
    SET @s = CONCAT('CREATE INDEX ', i, ' ON ', t, ' ', cols);
    PREPARE st FROM @s; EXECUTE st; DEALLOCATE PREPARE st;
  END IF;
END$$
-- D115/D122: the old fixed lists of business kinds are removed from pk_vendors, pk_wedding_services and pk_plan_items
-- (the site checks kinds itself). Drops every CHECK on those tables that mentions `kind`, one at a time.
CREATE PROCEDURE pk_drop_kind_checks()
BEGIN
  DECLARE t VARCHAR(64);
  DECLARE n VARCHAR(64);
  drop_loop: LOOP
    SET t = NULL, n = NULL;
    SELECT tc.TABLE_NAME, tc.CONSTRAINT_NAME INTO t, n FROM information_schema.TABLE_CONSTRAINTS tc
      JOIN information_schema.CHECK_CONSTRAINTS cc ON cc.CONSTRAINT_SCHEMA = tc.CONSTRAINT_SCHEMA AND cc.CONSTRAINT_NAME = tc.CONSTRAINT_NAME
      WHERE tc.TABLE_SCHEMA = DATABASE() AND tc.TABLE_NAME IN ('pk_vendors', 'pk_wedding_services', 'pk_plan_items')
        AND tc.CONSTRAINT_TYPE = 'CHECK' AND cc.CHECK_CLAUSE LIKE '%kind%' LIMIT 1;
    IF n IS NULL THEN
      LEAVE drop_loop;
    END IF;
    SET @s = CONCAT('ALTER TABLE ', t, ' DROP CHECK `', n, '`');
    PREPARE st FROM @s; EXECUTE st; DEALLOCATE PREPARE st;
  END LOOP;
END$$
DELIMITER ;

-- ---------- columns added after the first release ----------
CALL pk_add_column('pk_users', 'staff_since', 'DATETIME NULL');
CALL pk_add_column('pk_profiles', 'father_country', 'VARCHAR(40) NULL');
CALL pk_add_column('pk_profiles', 'father_heritage', 'VARCHAR(40) NULL');
CALL pk_add_column('pk_profiles', 'mother_country', 'VARCHAR(40) NULL');
CALL pk_add_column('pk_profiles', 'mother_heritage', 'VARCHAR(40) NULL');
CALL pk_add_column('pk_profiles', 'pref_mixed', 'VARCHAR(20) NULL');
CALL pk_add_column('pk_photos', 'kind', 'VARCHAR(10) NULL');
CALL pk_add_column('pk_visit_slots', 'reminded_at', 'DATETIME NULL');
CALL pk_add_column('pk_requests', 'stage', 'VARCHAR(10) NULL');
CALL pk_add_column('pk_requests', 'stage_at', 'DATETIME NULL');
CALL pk_add_column('pk_users', 'staff_level', 'VARCHAR(10) NULL');
CALL pk_add_column('pk_users', 'staff_area', 'VARCHAR(40) NULL');
CALL pk_add_column('pk_profiles', 'cleared_at', 'DATETIME NULL');
CALL pk_add_column('pk_users', 'visit_fee', 'INTEGER NULL');
CALL pk_add_column('pk_users', 'visit_paid_at', 'DATETIME NULL');
CALL pk_add_column('pk_site_switch', 'visit_fee', 'INTEGER NULL');
CALL pk_add_column('pk_vendors', 'commission_pct', 'INTEGER NULL');
CALL pk_add_column('pk_requests', 'proposed_level', 'VARCHAR(10) NULL');
CALL pk_add_column('pk_requests', 'proposed_area', 'VARCHAR(30) NULL');
CALL pk_add_column('pk_users', 'family_hash', 'VARCHAR(255) NULL');
CALL pk_add_column('pk_profiles', 'visited_at', 'DATETIME NULL');
CALL pk_add_column('pk_profiles', 'visited_by', 'BIGINT NULL');
CALL pk_add_column('pk_vendors', 'status', 'VARCHAR(10) NOT NULL DEFAULT ''approved''');
CALL pk_add_column('pk_vendors', 'contact_name', 'VARCHAR(80) NULL');
CALL pk_add_column('pk_vendors', 'email', 'VARCHAR(255) NULL');
CALL pk_add_column('pk_vendors', 'about', 'VARCHAR(1000) NULL');
CALL pk_add_column('pk_vendors', 'price_range', 'VARCHAR(40) NULL');
CALL pk_add_column('pk_vendors', 'verified_at', 'DATETIME NULL');
CALL pk_add_column('pk_vendors', 'verified_by', 'BIGINT NULL');
CALL pk_add_column('pk_vendors', 'featured_until', 'DATE NULL');
CALL pk_add_column('pk_profiles', 'photo_verified_at', 'DATETIME NULL');
CALL pk_add_column('pk_profiles', 'photo_verified_by', 'BIGINT NULL');
CALL pk_add_column('pk_users', 'daily_email', 'SMALLINT NOT NULL DEFAULT 1');
CALL pk_add_column('pk_users', 'boost_until', 'DATETIME NULL');
CALL pk_add_column('pk_shortlist', 'by_family', 'SMALLINT NULL');
CALL pk_add_column('pk_interests', 'reminded_at', 'DATETIME NULL');
CALL pk_add_column('pk_interests', 'escalated_at', 'DATETIME NULL');
CALL pk_add_column('pk_interests', 'more_time', 'SMALLINT NULL');
CALL pk_add_column('pk_profiles', 'open_to_move', 'VARCHAR(40) NULL');
CALL pk_add_column('pk_profiles', 'want_children', 'VARCHAR(20) NULL');
CALL pk_add_column('pk_profiles', 'after_marriage', 'VARCHAR(30) NULL');
CALL pk_add_column('pk_profiles', 'pets', 'VARCHAR(20) NULL');
CALL pk_add_column('pk_profiles', 'run_by', 'VARCHAR(10) NULL');
CALL pk_add_column('pk_profiles', 'prompts', 'VARCHAR(1500) NULL');
CALL pk_add_column('pk_profiles', 'hide_same_work', 'SMALLINT NULL');
CALL pk_add_column('pk_users', 'incognito', 'SMALLINT NULL');
CALL pk_add_column('pk_events', 'style', 'VARCHAR(20) NULL');
CALL pk_add_column('pk_interests', 'engaged_at', 'DATETIME NULL');
CALL pk_add_column('pk_profiles', 'referred_by', 'BIGINT NULL');
CALL pk_add_column('pk_profiles', 'referral_rewarded_at', 'DATETIME NULL');
CALL pk_add_column('pk_profiles', 'sub_caste', 'VARCHAR(80) NULL');
CALL pk_add_column('pk_profiles', 'gothram', 'VARCHAR(60) NULL');
CALL pk_add_column('pk_profiles', 'physical_status', 'VARCHAR(30) NULL');
CALL pk_add_column('pk_profiles', 'weight', 'VARCHAR(20) NULL');
CALL pk_add_column('pk_profiles', 'body_type', 'VARCHAR(20) NULL');
CALL pk_add_column('pk_profiles', 'blood_group', 'VARCHAR(5) NULL');
CALL pk_add_column('pk_profiles', 'citizenship', 'VARCHAR(40) NULL');
CALL pk_add_column('pk_profiles', 'native_state', 'VARCHAR(40) NULL');
CALL pk_add_column('pk_profiles', 'native_place', 'VARCHAR(80) NULL');
CALL pk_add_column('pk_profiles', 'zip_code', 'VARCHAR(10) NULL');
CALL pk_add_column('pk_profiles', 'college', 'VARCHAR(120) NULL');
CALL pk_add_column('pk_profiles', 'employed_in', 'VARCHAR(40) NULL');
CALL pk_add_column('pk_profiles', 'work_city', 'VARCHAR(80) NULL');
CALL pk_add_column('pk_profiles', 'family_status', 'VARCHAR(30) NULL');
CALL pk_add_column('pk_profiles', 'family_location', 'VARCHAR(80) NULL');
CALL pk_add_column('pk_profiles', 'family_country', 'VARCHAR(40) NULL');
CALL pk_add_column('pk_profiles', 'family_state', 'VARCHAR(60) NULL');
CALL pk_add_column('pk_profiles', 'family_city', 'VARCHAR(80) NULL');
CALL pk_add_column('pk_profiles', 'father_caste', 'VARCHAR(80) NULL');
CALL pk_add_column('pk_profiles', 'mother_caste', 'VARCHAR(80) NULL');
CALL pk_add_column('pk_profiles', 'brothers_detail', 'VARCHAR(200) NULL');
CALL pk_add_column('pk_profiles', 'sisters_detail', 'VARCHAR(200) NULL');
CALL pk_add_column('pk_profiles', 'brothers', 'VARCHAR(3) NULL');
CALL pk_add_column('pk_profiles', 'brothers_married', 'VARCHAR(3) NULL');
CALL pk_add_column('pk_profiles', 'sisters', 'VARCHAR(3) NULL');
CALL pk_add_column('pk_profiles', 'sisters_married', 'VARCHAR(3) NULL');
CALL pk_add_column('pk_profiles', 'about_family', 'VARCHAR(1000) NULL');
CALL pk_add_column('pk_profiles', 'hobbies', 'VARCHAR(600) NULL');
CALL pk_add_column('pk_profiles', 'languages_known', 'VARCHAR(300) NULL');
CALL pk_add_column('pk_profiles', 'horoscope_match', 'VARCHAR(20) NULL');
CALL pk_add_column('pk_profiles', 'contact_person', 'VARCHAR(60) NULL');
CALL pk_add_column('pk_profiles', 'contact_relation', 'VARCHAR(20) NULL');
CALL pk_add_column('pk_profiles', 'alt_phone', 'VARCHAR(30) NULL');
CALL pk_add_column('pk_profiles', 'call_time', 'VARCHAR(40) NULL');
CALL pk_add_column('pk_profiles', 'pref_community', 'VARCHAR(200) NULL');
CALL pk_add_column('pk_profiles', 'pref_residency', 'VARCHAR(200) NULL');
CALL pk_add_column('pk_profiles', 'pref_profession', 'VARCHAR(200) NULL');
CALL pk_add_column('pk_profiles', 'pref_income', 'VARCHAR(30) NULL');
CALL pk_add_column('pk_profiles', 'pref_smoke', 'VARCHAR(20) NULL');
CALL pk_add_column('pk_profiles', 'pref_drink', 'VARCHAR(20) NULL');
CALL pk_add_column('pk_profiles', 'pref_manglik', 'VARCHAR(20) NULL');
CALL pk_add_column('pk_profiles', 'pref_physical', 'VARCHAR(20) NULL');
CALL pk_add_column('pk_profiles', 'pref_about', 'VARCHAR(1000) NULL');

-- ---------- indexes ----------
CALL pk_add_index('pk_users', 'pk_idx_users_admin', '(admin_id, role)');
CALL pk_add_index('pk_login_events', 'pk_idx_login_time', '(created_at)');
CALL pk_add_index('pk_departed', 'pk_idx_departed_email', '(email_hash)');
CALL pk_add_index('pk_departed', 'pk_idx_departed_time', '(left_at)');
CALL pk_add_index('pk_login_events', 'pk_idx_login_user', '(user_id, created_at)');
CALL pk_add_index('pk_profiles', 'pk_idx_prof_search', '(status, hidden, gender, birth_date)');
CALL pk_add_index('pk_profiles', 'pk_idx_prof_place', '(state, religion, mother_tongue)');
CALL pk_add_index('pk_photos', 'pk_idx_photos_user', '(user_id, status)');
CALL pk_add_index('pk_interests', 'pk_idx_int_to', '(to_id, status)');
CALL pk_add_index('pk_interests', 'pk_idx_int_from', '(from_id, created_at)');
CALL pk_add_index('pk_messages', 'pk_idx_msg_pair', '(from_id, to_id, id)');
CALL pk_add_index('pk_messages', 'pk_idx_msg_unread', '(to_id, read_at)');
CALL pk_add_index('pk_views', 'pk_idx_views_viewed', '(viewed_id, viewed_at)');
CALL pk_add_index('pk_reports', 'pk_idx_reports_status', '(status, created_at)');
CALL pk_add_index('pk_audit', 'pk_idx_audit_time', '(created_at)');
CALL pk_add_index('pk_calls', 'pk_idx_calls_member', '(member_id, ended_at, created_at)');
CALL pk_add_index('pk_calls', 'pk_idx_calls_caller', '(caller_id, created_at)');
CALL pk_add_index('pk_member_log', 'pk_idx_member_log', '(member_id, created_at)');
CALL pk_add_index('pk_member_log', 'pk_idx_member_log_open', '(kind, resolved_at)');
CALL pk_add_index('pk_references', 'pk_idx_refs_member', '(member_id)');
CALL pk_add_index('pk_visit_slots', 'pk_idx_slots_member', '(member_id, status)');
CALL pk_add_index('pk_stories', 'pk_idx_stories_status', '(status, approved_at)');
CALL pk_add_index('pk_meetings', 'pk_idx_meet_a', '(a_id, meet_at)');
CALL pk_add_index('pk_meetings', 'pk_idx_meet_b', '(b_id, meet_at)');
CALL pk_add_index('pk_vendors', 'pk_idx_vendors_place', '(state, kind)');
CALL pk_add_index('pk_vendors', 'pk_idx_vendors_status', '(status, state)');
CALL pk_add_index('pk_events', 'pk_idx_events_time', '(state, starts_at)');
CALL pk_add_index('pk_videos', 'pk_idx_videos_status', '(status, created_at)');
CALL pk_add_index('pk_notifications', 'pk_idx_notes_user', '(user_id, read_at, id)');
CALL pk_add_index('pk_daily_picks', 'pk_idx_picks_target', '(user_id, target_id)');
CALL pk_add_index('pk_saved_searches', 'pk_idx_saved_user', '(user_id)');
CALL pk_add_index('pk_users', 'pk_idx_users_post', '(role, staff_level, staff_area)');
CALL pk_add_index('pk_users', 'pk_idx_users_joined', '(created_at)');
CALL pk_add_index('pk_users', 'pk_idx_users_seen', '(last_login_at)');
CALL pk_add_index('pk_requests', 'pk_idx_requests_open', '(status, stage, asked_at)');
CALL pk_add_index('pk_stories', 'pk_idx_stories_place', '(state, status)');
CALL pk_add_index('pk_photos', 'pk_idx_photos_main', '(user_id, status, kind, is_main, id)');
CALL pk_add_index('pk_wedding_services', 'pk_idx_wedsvc_story', '(story_id, kind)');
CALL pk_add_index('pk_wedding_services', 'pk_idx_wedsvc_vendor', '(vendor_id)');
CALL pk_add_index('pk_vendor_leads', 'pk_idx_leads_status', '(status, created_at)');
CALL pk_add_index('pk_vendor_leads', 'pk_idx_leads_vendor', '(vendor_id, created_at)');
CALL pk_add_index('pk_plan_items', 'pk_idx_plan_items', '(plan_id, kind)');
CALL pk_add_index('pk_ledger', 'pk_idx_ledger_date', '(entry_date, direction)');
CALL pk_add_index('pk_ledger', 'pk_idx_ledger_ref', '(ref)');
CALL pk_add_index('pk_profiles', 'pk_idx_prof_visited', '(visited_by, visited_at)');
CALL pk_add_index('pk_requests', 'pk_idx_requests_decided', '(decided_by, decided_at)');
CALL pk_add_index('pk_vendor_leads', 'pk_idx_leads_handled', '(handled_by, status)');
CALL pk_add_index('pk_ledger', 'pk_idx_ledger_lead', '(lead_id)');
CALL pk_add_index('pk_blocks', 'pk_idx_blocks_target', '(target_id, user_id)');
CALL pk_add_index('pk_vendor_reviews', 'pk_idx_vreviews_vendor', '(vendor_id, rating)');

CALL pk_drop_kind_checks();
DROP PROCEDURE pk_drop_kind_checks;
DROP PROCEDURE pk_add_column;
DROP PROCEDURE pk_add_index;

-- ---------- site switch (one row) ----------
-- Live starts on the Coming Soon page. Open it later: UPDATE pk_site_switch SET live = TRUE;
INSERT IGNORE INTO pk_site_switch (id, live) VALUES (1, FALSE);

-- ---------- check ----------
SELECT COUNT(*) AS tables_made FROM information_schema.TABLES WHERE TABLE_SCHEMA = DATABASE();
SELECT live FROM pk_site_switch;
