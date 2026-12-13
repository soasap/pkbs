## Appendix A. Database design (generated from app/db.py)

27 tables. Names on the left of an arrow point to the table on the right. **PK** = primary key, **FK** = link to another table, **composite** = a key made of two columns. Types are MySQL (Aiven); the laptop's SQLite uses the matching types.

![Database diagram](8_database_er.png)

### pk_users

Every account: members, matchmakers and the Super Admin. Login, role, plan, assigned matchmaker.

**Primary key:** id  
**Unique:** email  
**Links:** `admin_id` → `pk_users.id` (on delete: set null)  
**Indexes:** pk_idx_users_admin (admin_id, role)

| Column | Type / size | Null | Default | Key | Rule |
|---|---|---|---|---|---|
| `id` | BIGINT | NOT NULL |  | PK (auto) |  |
| `email` | VARCHAR(255) | NOT NULL |  | unique |  |
| `password_hash` | VARCHAR(255) | NOT NULL |  |  |  |
| `role` | SMALLINT | NOT NULL | 1 |  | role IN (1, 2, 3) |
| `email_verified` | SMALLINT | NOT NULL | 0 |  | email_verified IN (0, 1) |
| `is_active` | SMALLINT | NOT NULL | 1 |  | is_active IN (0, 1) |
| `session_version` | INTEGER | NOT NULL | 1 |  |  |
| `plan` | VARCHAR(20) | NOT NULL | 'free' |  | plan IN ('free', 'premium') |
| `plan_until` | DATETIME | NULL |  |  |  |
| `stripe_customer` | VARCHAR(64) | NULL |  |  |  |
| `created_at` | DATETIME | NOT NULL |  |  |  |
| `last_login_at` | DATETIME | NULL |  |  |  |
| `admin_id` | BIGINT | NULL |  | FK → pk_users |  |
| `can_geo` | SMALLINT | NOT NULL | 0 |  | can_geo IN (0, 1) |
| `returned_from` | BIGINT | NULL |  |  |  |
| `family_hash` | VARCHAR(255) | NULL |  |  |  |
| `daily_email` | SMALLINT | NOT NULL | 1 |  | daily_email IN (0, 1) |

### pk_profiles

The matrimonial profile (one per account) and the partner wishes.

**Primary key:** user_id  
**Links:** `user_id` → `pk_users.id` (on delete: cascade)  
**Indexes:** pk_idx_prof_search (status, hidden, gender, birth_date); pk_idx_prof_place (state, religion, mother_tongue)

| Column | Type / size | Null | Default | Key | Rule |
|---|---|---|---|---|---|
| `user_id` | BIGINT | NOT NULL |  | PK, FK → pk_users |  |
| `status` | VARCHAR(12) | NOT NULL | 'draft' |  | status IN ('draft', 'pending', 'approved', 'rejected') |
| `reject_reason` | VARCHAR(300) | NULL |  |  |  |
| `hidden` | SMALLINT | NOT NULL | 0 |  | hidden IN (0, 1) |
| `created_for` | VARCHAR(20) | NULL |  |  |  |
| `first_name` | VARCHAR(50) | NULL |  |  |  |
| `last_name` | VARCHAR(50) | NULL |  |  |  |
| `gender` | VARCHAR(10) | NOT NULL |  |  | gender IN ('Woman', 'Man') |
| `looking_for` | VARCHAR(10) | NOT NULL |  |  | looking_for IN ('Woman', 'Man') |
| `birth_date` | DATE | NOT NULL |  |  |  |
| `height_cm` | SMALLINT | NULL |  |  | height_cm IS NULL OR height_cm BETWEEN 120 AND 230 |
| `marital_status` | VARCHAR(20) | NULL |  |  |  |
| `has_children` | VARCHAR(30) | NULL |  |  |  |
| `mother_tongue` | VARCHAR(30) | NULL |  |  |  |
| `religion` | VARCHAR(30) | NULL |  |  |  |
| `community` | VARCHAR(80) | NULL |  |  |  |
| `community_no_bar` | SMALLINT | NOT NULL | 0 |  |  |
| `city` | VARCHAR(80) | NULL |  |  |  |
| `state` | VARCHAR(30) | NULL |  |  |  |
| `country` | VARCHAR(40) | NOT NULL | 'United States' |  |  |
| `residency` | VARCHAR(30) | NULL |  |  |  |
| `grew_up_in` | VARCHAR(40) | NULL |  |  |  |
| `education` | VARCHAR(40) | NULL |  |  |  |
| `education_field` | VARCHAR(80) | NULL |  |  |  |
| `profession` | VARCHAR(80) | NULL |  |  |  |
| `employer` | VARCHAR(80) | NULL |  |  |  |
| `income` | VARCHAR(30) | NULL |  |  |  |
| `diet` | VARCHAR(20) | NULL |  |  |  |
| `smoke` | VARCHAR(12) | NULL |  |  |  |
| `drink` | VARCHAR(12) | NULL |  |  |  |
| `family_type` | VARCHAR(20) | NULL |  |  |  |
| `family_values` | VARCHAR(20) | NULL |  |  |  |
| `father_occupation` | VARCHAR(80) | NULL |  |  |  |
| `mother_occupation` | VARCHAR(80) | NULL |  |  |  |
| `siblings` | VARCHAR(120) | NULL |  |  |  |
| `about` | TEXT | NULL |  |  |  |
| `star` | VARCHAR(30) | NULL |  |  |  |
| `rasi` | VARCHAR(30) | NULL |  |  |  |
| `manglik` | VARCHAR(12) | NULL |  |  |  |
| `birth_time` | VARCHAR(10) | NULL |  |  |  |
| `birth_place` | VARCHAR(80) | NULL |  |  |  |
| `phone` | VARCHAR(30) | NULL |  |  |  |
| `phone_verified` | SMALLINT | NOT NULL | 0 |  |  |
| `id_verified` | SMALLINT | NOT NULL | 0 |  |  |
| `photo_visibility` | VARCHAR(12) | NOT NULL | 'members' |  | photo_visibility IN ('members', 'accepted', 'hidden') |
| `pref_age_min` | SMALLINT | NULL |  |  |  |
| `pref_age_max` | SMALLINT | NULL |  |  |  |
| `pref_height_min` | SMALLINT | NULL |  |  |  |
| `pref_height_max` | SMALLINT | NULL |  |  |  |
| `pref_marital` | VARCHAR(120) | NULL |  |  |  |
| `pref_religions` | VARCHAR(200) | NULL |  |  |  |
| `pref_tongues` | VARCHAR(300) | NULL |  |  |  |
| `pref_states` | VARCHAR(600) | NULL |  |  |  |
| `pref_education` | VARCHAR(40) | NULL |  |  |  |
| `pref_diet` | VARCHAR(20) | NULL |  |  |  |
| `sub_caste` | VARCHAR(80) | NULL |  |  |  |
| `gothram` | VARCHAR(60) | NULL |  |  |  |
| `physical_status` | VARCHAR(30) | NULL |  |  |  |
| `weight` | VARCHAR(20) | NULL |  |  |  |
| `body_type` | VARCHAR(20) | NULL |  |  |  |
| `blood_group` | VARCHAR(5) | NULL |  |  |  |
| `citizenship` | VARCHAR(40) | NULL |  |  |  |
| `native_state` | VARCHAR(40) | NULL |  |  |  |
| `native_place` | VARCHAR(80) | NULL |  |  |  |
| `zip_code` | VARCHAR(10) | NULL |  |  |  |
| `college` | VARCHAR(120) | NULL |  |  |  |
| `employed_in` | VARCHAR(40) | NULL |  |  |  |
| `work_city` | VARCHAR(80) | NULL |  |  |  |
| `family_status` | VARCHAR(30) | NULL |  |  |  |
| `family_location` | VARCHAR(80) | NULL |  |  |  |
| `brothers` | VARCHAR(3) | NULL |  |  |  |
| `brothers_married` | VARCHAR(3) | NULL |  |  |  |
| `sisters` | VARCHAR(3) | NULL |  |  |  |
| `sisters_married` | VARCHAR(3) | NULL |  |  |  |
| `about_family` | VARCHAR(1000) | NULL |  |  |  |
| `hobbies` | VARCHAR(600) | NULL |  |  |  |
| `languages_known` | VARCHAR(300) | NULL |  |  |  |
| `horoscope_match` | VARCHAR(20) | NULL |  |  |  |
| `contact_person` | VARCHAR(60) | NULL |  |  |  |
| `contact_relation` | VARCHAR(20) | NULL |  |  |  |
| `alt_phone` | VARCHAR(30) | NULL |  |  |  |
| `call_time` | VARCHAR(40) | NULL |  |  |  |
| `pref_community` | VARCHAR(200) | NULL |  |  |  |
| `pref_residency` | VARCHAR(200) | NULL |  |  |  |
| `pref_profession` | VARCHAR(200) | NULL |  |  |  |
| `pref_income` | VARCHAR(30) | NULL |  |  |  |
| `pref_smoke` | VARCHAR(20) | NULL |  |  |  |
| `pref_drink` | VARCHAR(20) | NULL |  |  |  |
| `pref_manglik` | VARCHAR(20) | NULL |  |  |  |
| `pref_physical` | VARCHAR(20) | NULL |  |  |  |
| `pref_about` | VARCHAR(1000) | NULL |  |  |  |
| `visited_at` | DATETIME | NULL |  |  |  |
| `visited_by` | BIGINT | NULL |  |  |  |
| `photo_verified_at` | DATETIME | NULL |  |  |  |
| `photo_verified_by` | BIGINT | NULL |  |  |  |
| `updated_at` | DATETIME | NULL |  |  |  |
| `approved_at` | DATETIME | NULL |  |  |  |

### pk_photos

Profile photos (up to 6), with a small thumbnail; checked by a matchmaker.

**Primary key:** id  
**Links:** `user_id` → `pk_users.id` (on delete: cascade)  
**Indexes:** pk_idx_photos_user (user_id, status)

| Column | Type / size | Null | Default | Key | Rule |
|---|---|---|---|---|---|
| `id` | BIGINT | NOT NULL |  | PK (auto) |  |
| `user_id` | BIGINT | NOT NULL |  | FK → pk_users |  |
| `data` | MEDIUMBLOB | NOT NULL |  |  |  |
| `thumb` | MEDIUMBLOB | NOT NULL |  |  |  |
| `status` | VARCHAR(12) | NOT NULL | 'pending' |  | status IN ('pending', 'approved', 'rejected') |
| `is_main` | SMALLINT | NOT NULL | 0 |  | is_main IN (0, 1) |
| `created_at` | DATETIME | NOT NULL |  |  |  |

### pk_interests

Interest sent from one member to another, and the answer.

**Primary key:** id  
**Unique:** from_id, to_id (composite)  
**Links:** `from_id` → `pk_users.id` (on delete: cascade); `to_id` → `pk_users.id` (on delete: cascade)  
**Table rules:** `(from_id <> to_id)`  
**Indexes:** pk_idx_int_to (to_id, status); pk_idx_int_from (from_id, created_at)

| Column | Type / size | Null | Default | Key | Rule |
|---|---|---|---|---|---|
| `id` | BIGINT | NOT NULL |  | PK (auto) |  |
| `from_id` | BIGINT | NOT NULL |  | FK → pk_users |  |
| `to_id` | BIGINT | NOT NULL |  | FK → pk_users |  |
| `status` | VARCHAR(10) | NOT NULL | 'sent' |  | status IN ('sent', 'accepted', 'declined') |
| `note` | VARCHAR(300) | NULL |  |  |  |
| `created_at` | DATETIME | NOT NULL |  |  |  |
| `answered_at` | DATETIME | NULL |  |  |  |

### pk_messages

Chat messages between two connected members.

**Primary key:** id  
**Links:** `from_id` → `pk_users.id` (on delete: cascade); `to_id` → `pk_users.id` (on delete: cascade)  
**Table rules:** `(from_id <> to_id)`  
**Indexes:** pk_idx_msg_pair (from_id, to_id, id); pk_idx_msg_unread (to_id, read_at)

| Column | Type / size | Null | Default | Key | Rule |
|---|---|---|---|---|---|
| `id` | BIGINT | NOT NULL |  | PK (auto) |  |
| `from_id` | BIGINT | NOT NULL |  | FK → pk_users |  |
| `to_id` | BIGINT | NOT NULL |  | FK → pk_users |  |
| `body` | VARCHAR(2000) | NOT NULL |  |  |  |
| `created_at` | DATETIME | NOT NULL |  |  |  |
| `read_at` | DATETIME | NULL |  |  |  |

### pk_shortlist

Profiles a member saved to look at later.

**Primary key:** user_id, target_id (composite)  
**Links:** `user_id` → `pk_users.id` (on delete: cascade); `target_id` → `pk_users.id` (on delete: cascade)  
**Table rules:** `(user_id <> target_id)`

| Column | Type / size | Null | Default | Key | Rule |
|---|---|---|---|---|---|
| `user_id` | BIGINT | NOT NULL |  | PK, FK → pk_users |  |
| `target_id` | BIGINT | NOT NULL |  | PK, FK → pk_users |  |
| `created_at` | DATETIME | NOT NULL |  |  |  |

### pk_blocks

Members someone blocked (both then disappear for each other).

**Primary key:** user_id, target_id (composite)  
**Links:** `user_id` → `pk_users.id` (on delete: cascade); `target_id` → `pk_users.id` (on delete: cascade)  
**Table rules:** `(user_id <> target_id)`

| Column | Type / size | Null | Default | Key | Rule |
|---|---|---|---|---|---|
| `user_id` | BIGINT | NOT NULL |  | PK, FK → pk_users |  |
| `target_id` | BIGINT | NOT NULL |  | PK, FK → pk_users |  |
| `created_at` | DATETIME | NOT NULL |  |  |  |

### pk_views

Who viewed whose profile (last time only).

**Primary key:** viewer_id, viewed_id (composite)  
**Links:** `viewer_id` → `pk_users.id` (on delete: cascade); `viewed_id` → `pk_users.id` (on delete: cascade)  
**Indexes:** pk_idx_views_viewed (viewed_id, viewed_at)

| Column | Type / size | Null | Default | Key | Rule |
|---|---|---|---|---|---|
| `viewer_id` | BIGINT | NOT NULL |  | PK, FK → pk_users |  |
| `viewed_id` | BIGINT | NOT NULL |  | PK, FK → pk_users |  |
| `viewed_at` | DATETIME | NOT NULL |  |  |  |

### pk_reports

Safety reports about a member, and how they were handled.

**Primary key:** id  
**Links:** `reporter_id` → `pk_users.id` (on delete: set null); `target_id` → `pk_users.id` (on delete: set null); `handled_by` → `pk_users.id` (on delete: set null)  
**Indexes:** pk_idx_reports_status (status, created_at)

| Column | Type / size | Null | Default | Key | Rule |
|---|---|---|---|---|---|
| `id` | BIGINT | NOT NULL |  | PK (auto) |  |
| `reporter_id` | BIGINT | NULL |  | FK → pk_users |  |
| `target_id` | BIGINT | NULL |  | FK → pk_users |  |
| `reason` | VARCHAR(40) | NOT NULL |  |  |  |
| `details` | VARCHAR(1000) | NULL |  |  |  |
| `status` | VARCHAR(12) | NOT NULL | 'open' |  | status IN ('open', 'action', 'dismissed') |
| `created_at` | DATETIME | NOT NULL |  |  |  |
| `handled_by` | BIGINT | NULL |  | FK → pk_users |  |
| `handled_at` | DATETIME | NULL |  |  |  |

### pk_audit

Every admin action, for the Super Admin's audit log.

**Primary key:** id  
**Links:** `actor_id` → `pk_users.id` (on delete: set null); `target_id` → `pk_users.id` (on delete: set null)  
**Indexes:** pk_idx_audit_time (created_at)

| Column | Type / size | Null | Default | Key | Rule |
|---|---|---|---|---|---|
| `id` | BIGINT | NOT NULL |  | PK (auto) |  |
| `actor_id` | BIGINT | NULL |  | FK → pk_users |  |
| `target_id` | BIGINT | NULL |  | FK → pk_users |  |
| `action` | VARCHAR(50) | NOT NULL |  |  |  |
| `details` | VARCHAR(500) | NULL |  |  |  |
| `created_at` | DATETIME | NOT NULL |  |  |  |

### pk_login_events

Where each join and login came from (city, state, country, map point).

**Primary key:** id  
**Links:** `user_id` → `pk_users.id` (on delete: cascade)  
**Indexes:** pk_idx_login_time (created_at); pk_idx_login_user (user_id, created_at)

| Column | Type / size | Null | Default | Key | Rule |
|---|---|---|---|---|---|
| `id` | BIGINT | NOT NULL |  | PK (auto) |  |
| `user_id` | BIGINT | NOT NULL |  | FK → pk_users |  |
| `event_type` | VARCHAR(10) | NOT NULL |  |  | event_type IN ('login', 'signup') |
| `ip_hash` | VARCHAR(64) | NULL |  |  |  |
| `country` | VARCHAR(60) | NULL |  |  |  |
| `country_code` | VARCHAR(2) | NULL |  |  |  |
| `region` | VARCHAR(80) | NULL |  |  |  |
| `city` | VARCHAR(80) | NULL |  |  |  |
| `latitude` | DECIMAL(7, 2) | NULL |  |  |  |
| `longitude` | DECIMAL(7, 2) | NULL |  |  |  |
| `created_at` | DATETIME | NOT NULL |  |  |  |

### pk_departed

Private history of members who left. No name, photos or messages; email only as a hash.

**Primary key:** id  
**Links:** `former_admin_id` → `pk_users.id` (on delete: set null)  
**Indexes:** pk_idx_departed_email (email_hash); pk_idx_departed_time (left_at)

| Column | Type / size | Null | Default | Key | Rule |
|---|---|---|---|---|---|
| `id` | BIGINT | NOT NULL |  | PK (auto) |  |
| `email_hash` | VARCHAR(64) | NOT NULL |  |  |  |
| `former_ref` | VARCHAR(12) | NULL |  |  |  |
| `joined_at` | DATETIME | NULL |  |  |  |
| `left_at` | DATETIME | NOT NULL |  |  |  |
| `how` | VARCHAR(12) | NOT NULL | 'self' |  | how IN ('self', 'removed') |
| `reason` | VARCHAR(40) | NULL |  |  |  |
| `note` | VARCHAR(300) | NULL |  |  |  |
| `gender` | VARCHAR(10) | NULL |  |  |  |
| `birth_year` | SMALLINT | NULL |  |  |  |
| `state` | VARCHAR(30) | NULL |  |  |  |
| `city` | VARCHAR(80) | NULL |  |  |  |
| `community` | VARCHAR(80) | NULL |  |  |  |
| `plan` | VARCHAR(20) | NULL |  |  |  |
| `was_suspended` | SMALLINT | NOT NULL | 0 |  | was_suspended IN (0, 1) |
| `former_admin_id` | BIGINT | NULL |  | FK → pk_users |  |

### pk_calls

Voice / video calls a matchmaker or the Super Admin started with a person (random Jitsi room, no phone numbers).

**Primary key:** id  
**Unique:** room  
**Links:** `caller_id` → `pk_users.id` (on delete: set null); `member_id` → `pk_users.id` (on delete: cascade)  
**Indexes:** pk_idx_calls_member (member_id, ended_at, created_at); pk_idx_calls_caller (caller_id, created_at)

| Column | Type / size | Null | Default | Key | Rule |
|---|---|---|---|---|---|
| `id` | BIGINT | NOT NULL |  | PK (auto) |  |
| `caller_id` | BIGINT | NULL |  | FK → pk_users |  |
| `member_id` | BIGINT | NOT NULL |  | FK → pk_users |  |
| `room` | VARCHAR(64) | NOT NULL |  | unique |  |
| `kind` | VARCHAR(10) | NOT NULL | 'video' |  | kind IN ('video', 'voice') |
| `created_at` | DATETIME | NOT NULL |  |  |  |
| `ended_at` | DATETIME | NULL |  |  |  |

### pk_member_log

Private customer log: what matchmakers saw on visits and calls, concerns, and requests for the Super Admin to validate. Never shown to the customer.

**Primary key:** id  
**Links:** `member_id` → `pk_users.id` (on delete: cascade); `author_id` → `pk_users.id` (on delete: set null); `resolved_by` → `pk_users.id` (on delete: set null)  
**Indexes:** pk_idx_member_log (member_id, created_at); pk_idx_member_log_open (kind, resolved_at)

| Column | Type / size | Null | Default | Key | Rule |
|---|---|---|---|---|---|
| `id` | BIGINT | NOT NULL |  | PK (auto) |  |
| `member_id` | BIGINT | NOT NULL |  | FK → pk_users |  |
| `author_id` | BIGINT | NULL |  | FK → pk_users |  |
| `kind` | VARCHAR(12) | NOT NULL | 'note' |  | kind IN ('note', 'visit', 'call', 'concern', 'escalate') |
| `body` | VARCHAR(4000) | NOT NULL |  |  |  |
| `created_at` | DATETIME | NOT NULL |  |  |  |
| `resolved_at` | DATETIME | NULL |  |  |  |
| `resolved_by` | BIGINT | NULL |  | FK → pk_users |  |

### pk_references

Two elders who know the family; the matchmaker calls them and confirms (phones seen only by matchmakers).

**Primary key:** id  
**Links:** `member_id` → `pk_users.id` (on delete: cascade); `checked_by` → `pk_users.id` (on delete: set null)  
**Indexes:** pk_idx_refs_member (member_id)

| Column | Type / size | Null | Default | Key | Rule |
|---|---|---|---|---|---|
| `id` | BIGINT | NOT NULL |  | PK (auto) |  |
| `member_id` | BIGINT | NOT NULL |  | FK → pk_users |  |
| `name` | VARCHAR(80) | NOT NULL |  |  |  |
| `relation` | VARCHAR(40) | NULL |  |  |  |
| `phone` | VARCHAR(30) | NULL |  |  |  |
| `city` | VARCHAR(80) | NULL |  |  |  |
| `status` | VARCHAR(12) | NOT NULL | 'pending' |  | status IN ('pending', 'confirmed', 'not_reached') |
| `checked_by` | BIGINT | NULL |  | FK → pk_users |  |
| `checked_at` | DATETIME | NULL |  |  |  |
| `created_at` | DATETIME | NOT NULL |  |  |  |

### pk_meetings

Pellichupulu (first meetings) the matchmaker arranged between two connected families.

**Primary key:** id  
**Links:** `a_id` → `pk_users.id` (on delete: cascade); `b_id` → `pk_users.id` (on delete: cascade); `arranged_by` → `pk_users.id` (on delete: set null)  
**Table rules:** `(a_id <> b_id)`  
**Indexes:** pk_idx_meet_a (a_id, meet_at); pk_idx_meet_b (b_id, meet_at)

| Column | Type / size | Null | Default | Key | Rule |
|---|---|---|---|---|---|
| `id` | BIGINT | NOT NULL |  | PK (auto) |  |
| `a_id` | BIGINT | NOT NULL |  | FK → pk_users |  |
| `b_id` | BIGINT | NOT NULL |  | FK → pk_users |  |
| `arranged_by` | BIGINT | NULL |  | FK → pk_users |  |
| `meet_at` | DATETIME | NOT NULL |  |  |  |
| `place` | VARCHAR(200) | NOT NULL |  |  |  |
| `status` | VARCHAR(10) | NOT NULL | 'planned' |  | status IN ('planned', 'done', 'cancelled') |
| `note` | VARCHAR(500) | NULL |  |  |  |
| `created_at` | DATETIME | NOT NULL |  |  |  |

### pk_vendors

Wedding services marketplace: businesses by state; pending until approved, verified seal, featured until a date.

**Primary key:** id  
**Links:** `added_by` → `pk_users.id` (on delete: set null); `verified_by` → `pk_users.id` (on delete: set null)  
**Indexes:** pk_idx_vendors_place (state, kind); pk_idx_vendors_status (status, state)

| Column | Type / size | Null | Default | Key | Rule |
|---|---|---|---|---|---|
| `id` | BIGINT | NOT NULL |  | PK (auto) |  |
| `kind` | VARCHAR(20) | NOT NULL |  |  | kind IN ('Priest', 'Caterer', 'Hall', 'Decorator', 'Photographer', 'Mehendi', 'Music', 'Other') |
| `name` | VARCHAR(120) | NOT NULL |  |  |  |
| `city` | VARCHAR(80) | NULL |  |  |  |
| `state` | VARCHAR(30) | NULL |  |  |  |
| `phone` | VARCHAR(30) | NULL |  |  |  |
| `website` | VARCHAR(200) | NULL |  |  |  |
| `note` | VARCHAR(300) | NULL |  |  |  |
| `added_by` | BIGINT | NULL |  | FK → pk_users |  |
| `created_at` | DATETIME | NOT NULL |  |  |  |
| `status` | VARCHAR(10) | NOT NULL | 'approved' |  | status IN ('pending', 'approved', 'rejected') |
| `contact_name` | VARCHAR(80) | NULL |  |  |  |
| `email` | VARCHAR(255) | NULL |  |  |  |
| `about` | VARCHAR(1000) | NULL |  |  |  |
| `price_range` | VARCHAR(40) | NULL |  |  |  |
| `verified_at` | DATETIME | NULL |  |  |  |
| `verified_by` | BIGINT | NULL |  | FK → pk_users |  |
| `featured_until` | DATE | NULL |  |  |  |

### pk_vendor_reviews

Members' star ratings and reviews of wedding businesses (one per member per business).

**Primary key:** vendor_id, user_id (composite)  
**Links:** `vendor_id` → `pk_vendors.id` (on delete: cascade); `user_id` → `pk_users.id` (on delete: cascade)

| Column | Type / size | Null | Default | Key | Rule |
|---|---|---|---|---|---|
| `vendor_id` | BIGINT | NOT NULL |  | PK, FK → pk_vendors |  |
| `user_id` | BIGINT | NOT NULL |  | PK, FK → pk_users |  |
| `rating` | SMALLINT | NOT NULL |  |  | rating BETWEEN 1 AND 5 |
| `review` | VARCHAR(1000) | NULL |  |  |  |
| `created_at` | DATETIME | NOT NULL |  |  |  |

### pk_events

Family meetups by state, planned by matchmakers.

**Primary key:** id  
**Links:** `created_by` → `pk_users.id` (on delete: set null)  
**Indexes:** pk_idx_events_time (state, starts_at)

| Column | Type / size | Null | Default | Key | Rule |
|---|---|---|---|---|---|
| `id` | BIGINT | NOT NULL |  | PK (auto) |  |
| `title` | VARCHAR(120) | NOT NULL |  |  |  |
| `state` | VARCHAR(30) | NOT NULL |  |  |  |
| `city` | VARCHAR(80) | NULL |  |  |  |
| `place` | VARCHAR(200) | NULL |  |  |  |
| `starts_at` | DATETIME | NOT NULL |  |  |  |
| `note` | VARCHAR(500) | NULL |  |  |  |
| `created_by` | BIGINT | NULL |  | FK → pk_users |  |
| `created_at` | DATETIME | NOT NULL |  |  |  |

### pk_event_rsvps

Which family is coming to which meetup, and how many people.

**Primary key:** event_id, user_id (composite)  
**Links:** `event_id` → `pk_events.id` (on delete: cascade); `user_id` → `pk_users.id` (on delete: cascade)

| Column | Type / size | Null | Default | Key | Rule |
|---|---|---|---|---|---|
| `event_id` | BIGINT | NOT NULL |  | PK, FK → pk_events |  |
| `user_id` | BIGINT | NOT NULL |  | PK, FK → pk_users |  |
| `people` | SMALLINT | NOT NULL | 1 |  | people BETWEEN 1 AND 10 |
| `created_at` | DATETIME | NOT NULL |  |  |  |

### pk_visit_slots

Home-visit calendar: times each matchmaker opens, and which family booked each one.

**Primary key:** id  
**Unique:** admin_id, starts_at (composite)  
**Links:** `admin_id` → `pk_users.id` (on delete: cascade); `member_id` → `pk_users.id` (on delete: set null)  
**Indexes:** pk_idx_slots_member (member_id, status)

| Column | Type / size | Null | Default | Key | Rule |
|---|---|---|---|---|---|
| `id` | BIGINT | NOT NULL |  | PK (auto) |  |
| `admin_id` | BIGINT | NOT NULL |  | FK → pk_users |  |
| `starts_at` | DATETIME | NOT NULL |  |  |  |
| `minutes` | SMALLINT | NOT NULL | 90 |  | minutes BETWEEN 15 AND 480 |
| `status` | VARCHAR(10) | NOT NULL | 'open' |  | status IN ('open', 'booked', 'done', 'cancelled') |
| `member_id` | BIGINT | NULL |  | FK → pk_users |  |
| `booked_at` | DATETIME | NULL |  |  |  |
| `note` | VARCHAR(300) | NULL |  |  |  |
| `created_at` | DATETIME | NOT NULL |  |  |  |

### pk_stories

Success stories: written by one partner, agreed by the other, published by a matchmaker.

**Primary key:** id  
**Links:** `a_id` → `pk_users.id` (on delete: set null); `b_id` → `pk_users.id` (on delete: set null); `approved_by` → `pk_users.id` (on delete: set null)  
**Table rules:** `(status IN ('waiting_partner', 'pending', 'approved', 'rejected'))`  
**Indexes:** pk_idx_stories_status (status, approved_at)

| Column | Type / size | Null | Default | Key | Rule |
|---|---|---|---|---|---|
| `id` | BIGINT | NOT NULL |  | PK (auto) |  |
| `a_id` | BIGINT | NULL |  | FK → pk_users |  |
| `b_id` | BIGINT | NULL |  | FK → pk_users |  |
| `a_name` | VARCHAR(50) | NOT NULL |  |  |  |
| `b_name` | VARCHAR(50) | NOT NULL |  |  |  |
| `city` | VARCHAR(80) | NULL |  |  |  |
| `state` | VARCHAR(30) | NULL |  |  |  |
| `wedding_date` | DATE | NULL |  |  |  |
| `story` | VARCHAR(2000) | NOT NULL |  |  |  |
| `b_agreed` | SMALLINT | NOT NULL | 0 |  | b_agreed IN (0, 1) |
| `status` | VARCHAR(16) | NOT NULL | 'waiting_partner' |  |  |
| `approved_by` | BIGINT | NULL |  | FK → pk_users |  |
| `approved_at` | DATETIME | NULL |  |  |  |
| `created_at` | DATETIME | NOT NULL |  |  |  |

### pk_videos

Video profile: one short video per member, checked by a matchmaker before it shows.

**Primary key:** id  
**Unique:** user_id  
**Links:** `user_id` → `pk_users.id` (on delete: cascade); `checked_by` → `pk_users.id` (on delete: set null)  
**Indexes:** pk_idx_videos_status (status, created_at)

| Column | Type / size | Null | Default | Key | Rule |
|---|---|---|---|---|---|
| `id` | BIGINT | NOT NULL |  | PK (auto) |  |
| `user_id` | BIGINT | NOT NULL |  | FK → pk_users, unique |  |
| `data` | MEDIUMBLOB | NOT NULL |  |  |  |
| `mime` | VARCHAR(20) | NOT NULL |  |  |  |
| `seconds` | SMALLINT | NULL |  |  |  |
| `status` | VARCHAR(10) | NOT NULL | 'pending' |  | status IN ('pending', 'approved', 'rejected') |
| `checked_by` | BIGINT | NULL |  | FK → pk_users |  |
| `created_at` | DATETIME | NOT NULL |  |  |  |

### pk_selfies

Selfie photo check: a live selfie waiting for the matchmaker; deleted right after the check.

**Primary key:** id  
**Unique:** user_id  
**Links:** `user_id` → `pk_users.id` (on delete: cascade)

| Column | Type / size | Null | Default | Key | Rule |
|---|---|---|---|---|---|
| `id` | BIGINT | NOT NULL |  | PK (auto) |  |
| `user_id` | BIGINT | NOT NULL |  | FK → pk_users, unique |  |
| `data` | MEDIUMBLOB | NOT NULL |  |  |  |
| `created_at` | DATETIME | NOT NULL |  |  |  |

### pk_notifications

The bell: new interests, acceptances, messages and today's matches for each member.

**Primary key:** id  
**Links:** `user_id` → `pk_users.id` (on delete: cascade)  
**Indexes:** pk_idx_notes_user (user_id, read_at, id)

| Column | Type / size | Null | Default | Key | Rule |
|---|---|---|---|---|---|
| `id` | BIGINT | NOT NULL |  | PK (auto) |  |
| `user_id` | BIGINT | NOT NULL |  | FK → pk_users |  |
| `text` | VARCHAR(200) | NOT NULL |  |  |  |
| `link` | VARCHAR(200) | NULL |  |  |  |
| `read_at` | DATETIME | NULL |  |  |  |
| `created_at` | DATETIME | NOT NULL |  |  |  |

### pk_daily_picks

Today's 5: the matches picked for each member each day (no repeats within 14 days).

**Primary key:** user_id, day, target_id (composite)  
**Links:** `user_id` → `pk_users.id` (on delete: cascade); `target_id` → `pk_users.id` (on delete: cascade)  
**Indexes:** pk_idx_picks_target (user_id, target_id)

| Column | Type / size | Null | Default | Key | Rule |
|---|---|---|---|---|---|
| `user_id` | BIGINT | NOT NULL |  | PK, FK → pk_users |  |
| `day` | DATE | NOT NULL |  | PK |  |
| `target_id` | BIGINT | NOT NULL |  | PK, FK → pk_users |  |
| `score` | SMALLINT | NULL |  |  |  |

### pk_site_switch

The one ON/OFF row: live = FALSE shows Coming Soon, TRUE opens the site.

**Primary key:** id

| Column | Type / size | Null | Default | Key | Rule |
|---|---|---|---|---|---|
| `id` | INTEGER | NOT NULL |  | PK | id = 1 |
| `live` | BOOLEAN | NOT NULL | FALSE |  | live IN (0, 1) |
