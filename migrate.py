"""
migrate.py — One-time DB migration for schema fixes.

Run once with:
    python migrate.py

Changes applied:
  1. placements.student_id  — drops the UNIQUE constraint so students can be reassigned
  2. evaluations            — adds a 'year' column and updates the unique constraint
                             to (student_id, week_number, year)
"""
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "instance" / "interntrack.db"


def run():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = OFF")

    # ── 1. Recreate placements without UNIQUE on student_id ───────────────────
    conn.execute("""
        CREATE TABLE placements_new (
            id              INTEGER NOT NULL PRIMARY KEY,
            student_id      INTEGER NOT NULL REFERENCES students(id),
            organization_id INTEGER NOT NULL REFERENCES organizations(id),
            mentor_id       INTEGER NOT NULL REFERENCES users(id),
            start_date      DATE,
            end_date        DATE,
            role_title      VARCHAR(100),
            status          VARCHAR(20),
            approved_by     INTEGER REFERENCES users(id),
            approved_at     DATETIME,
            created_at      DATETIME
        )
    """)
    conn.execute("INSERT INTO placements_new SELECT * FROM placements")
    conn.execute("DROP TABLE placements")
    conn.execute("ALTER TABLE placements_new RENAME TO placements")
    print("  ✔ placements: unique constraint on student_id removed")

    # ── 2. Add year column to evaluations ─────────────────────────────────────
    try:
        conn.execute("ALTER TABLE evaluations ADD COLUMN year INTEGER")
        conn.execute(
            "UPDATE evaluations SET year = CAST(strftime('%Y', evaluated_at) AS INTEGER)"
        )
        print("  ✔ evaluations: year column added")
    except sqlite3.OperationalError:
        print("  ℹ evaluations: year column already exists, skipping add")

    # ── 3. Recreate evaluations with new unique constraint ────────────────────
    conn.execute("""
        CREATE TABLE evaluations_new (
            id           INTEGER NOT NULL PRIMARY KEY,
            student_id   INTEGER NOT NULL REFERENCES students(id),
            mentor_id    INTEGER NOT NULL REFERENCES users(id),
            week_number  INTEGER NOT NULL,
            year         INTEGER NOT NULL,
            grade        INTEGER,
            attendance   BOOLEAN,
            comments     TEXT,
            evaluated_at DATETIME,
            UNIQUE (student_id, week_number, year)
        )
    """)
    conn.execute("""
        INSERT INTO evaluations_new
        SELECT id, student_id, mentor_id, week_number,
               COALESCE(year, CAST(strftime('%Y', evaluated_at) AS INTEGER)),
               grade, attendance, comments, evaluated_at
        FROM evaluations
    """)
    conn.execute("DROP TABLE evaluations")
    conn.execute("ALTER TABLE evaluations_new RENAME TO evaluations")
    print("  ✔ evaluations: unique constraint updated to (student_id, week_number, year)")

    conn.execute("PRAGMA foreign_keys = ON")
    conn.commit()
    conn.close()
    print("\n✅ Migration complete. Restart the app.")


if __name__ == "__main__":
    print(f"Migrating {DB_PATH} …")
    run()
