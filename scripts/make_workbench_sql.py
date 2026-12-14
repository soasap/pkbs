"""Writes two SQL files to run in MySQL Workbench, built from the same table list the app uses (app/db.py):

    sql/pkbs_live_setup.sql   -> the LIVE database  `pkbs`       (tables only, site starts on Coming Soon)
    sql/pkbs_test_setup.sql   -> the TEST database  `pkbs_test`  (tables only, site open)

Both are safe to run again: they only add what is missing and never delete or change data.
No test members go into either file. Test members are added with: python scripts/load_test_data.py

    python scripts/make_workbench_sql.py
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.db import ADDED_COLUMNS, INDEXES, SCHEMA  # noqa: E402

HELPERS = """-- Two small helpers: add a column or an index only when it is missing (MySQL 8 has no IF NOT EXISTS for these).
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
"""


def build(dbname: str, live: bool) -> str:
    """The whole script for one database."""
    ddl = SCHEMA.replace("{ID}", "BIGINT AUTO_INCREMENT PRIMARY KEY").replace("{REF}", "BIGINT")
    ddl = ddl.replace("{BLOB}", "MEDIUMBLOB")
    tables = [s.strip() + " ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;" for s in ddl.split(";") if s.strip()]
    what = "LIVE (production)" if live else "TEST"
    out = [
        f"-- PKBS {what} database setup for MySQL Workbench.",
        "-- Made by scripts/make_workbench_sql.py from app/db.py. Do not edit by hand; run the script again instead.",
        "-- Safe to run again: creates only what is missing. Deletes nothing. No test members.",
        "-- Open the pelli connection, open this file, press the lightning button (Execute all).",
        "",
        f"CREATE DATABASE IF NOT EXISTS {dbname} DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;",
        f"USE {dbname};",
        "",
        "-- ---------- tables ----------",
        *tables,
        "",
        HELPERS,
        "-- ---------- columns added after the first release ----------",
        # Single quotes only: Aiven reads "double quotes" as a column name. A ' inside is written ''.
        *[f"CALL pk_add_column('{t}', '{c}', '{d.replace(chr(39), chr(39) * 2)}');" for t, c, d in ADDED_COLUMNS],
        "",
        "-- ---------- indexes ----------",
    ]
    for stmt in INDEXES:
        m = re.match(r"CREATE INDEX (\w+) ON (\w+) (\(.*\))", stmt)
        out.append(f"CALL pk_add_index('{m.group(2)}', '{m.group(1)}', '{m.group(3)}');")
    out += [
        "",
        "CALL pk_drop_kind_checks();",
        "DROP PROCEDURE pk_drop_kind_checks;",
        "DROP PROCEDURE pk_add_column;",
        "DROP PROCEDURE pk_add_index;",
        "",
        "-- ---------- site switch (one row) ----------",
        f"-- {'Live starts on the Coming Soon page. Open it later: UPDATE pk_site_switch SET live = TRUE;' if live else 'Test site is open.'}",
        f"INSERT IGNORE INTO pk_site_switch (id, live) VALUES (1, {'FALSE' if live else 'TRUE'});",
        "",
        "-- ---------- check ----------",
        "SELECT COUNT(*) AS tables_made FROM information_schema.TABLES WHERE TABLE_SCHEMA = DATABASE();",
        "SELECT live FROM pk_site_switch;",
        "",
    ]
    return "\n".join(out)


if __name__ == "__main__":
    folder = ROOT / "sql"
    folder.mkdir(exist_ok=True)
    (folder / "pkbs_live_setup.sql").write_text(build("pkbs", live=True), encoding="utf-8")
    (folder / "pkbs_test_setup.sql").write_text(build("pkbs_test", live=False), encoding="utf-8")
    print("Wrote sql/pkbs_live_setup.sql and sql/pkbs_test_setup.sql")
