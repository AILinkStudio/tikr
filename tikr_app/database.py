"""SQLite database setup, preference lookup, backups and verification-code helpers."""
# Copyright (C) 2026 AILinkStudio
# SPDX-License-Identifier: GPL-3.0-only
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, version 3 only.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program. If not, see <https://www.gnu.org/licenses/>.


import logging
import os
import secrets
import sqlite3
import string
from contextlib import contextmanager
from datetime import datetime

from tikr_app.config import db_path, DEFAULT_BACKUP_DIR
from tikr_app.logging_utils import log_action

backed_up   = False
backup_path = None   # always defined at module level


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def _connect():
    """Return a configured SQLite connection."""
    conn = sqlite3.connect(db_path, timeout=10)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA encoding='UTF-8'")
    return conn


@contextmanager
def _session():
    """Yield a connection, commit on success and always close it."""
    conn = _connect()
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def _ensure_columns(cursor):
    """Add columns that older databases (or releases) may not have."""
    guest = ["name", "email", "payment", "payment_type", "date", "time", "event",
             "gender", "status", "verification_code", "qr"]
    for table in ("invited_guests", "present_guests"):
        existing = {r[1] for r in cursor.execute(f"PRAGMA table_info({table})").fetchall()}
        for column in guest:
            if column not in existing:
                cursor.execute(f"ALTER TABLE {table} ADD COLUMN {column} TEXT")
        # Invitation counts must follow a guest when they move between the
        # invited and present tables. Older databases did not have this field
        # on present_guests, which caused dashboard queries to fail.
        if "invitations_sent" not in existing:
            cursor.execute(
                f"ALTER TABLE {table} ADD COLUMN invitations_sent INTEGER NOT NULL DEFAULT 0"
            )


def _get_schema_version(cursor) -> int:
    """Read schema_version from user_preferences; return 0 if absent."""
    try:
        cursor.execute(
            "SELECT value FROM user_preferences WHERE key='schema_version'"
        )
        row = cursor.fetchone()
        return int(row[0]) if row else 0
    except Exception:
        return 0


# ─────────────────────────────────────────────────────────────────────────────
# Migrations
# ─────────────────────────────────────────────────────────────────────────────

def _run_migrations(conn, cursor):
    """
    Apply incremental schema migrations.

    FIXED (issue 5 & 6 from audit):
    - schema_version default '1' is NO LONGER inserted before migration runs.
      initialize_database() now inserts schema_version ONLY AFTER migrations complete.
    - Each migration block is wrapped in a savepoint so a failure does NOT
      advance the version counter.
    - The version number is updated inside the savepoint, so it only advances
      on success.
    """
    current = _get_schema_version(cursor)

    # ── Migration 0 → 1: add id PK to email_credentials / email_template ──
    if current < 1:
        try:
            cursor.execute("SAVEPOINT mig_1")

            # email_credentials
            cursor.execute("PRAGMA table_info(email_credentials)")
            cols = [c[1] for c in cursor.fetchall()]
            if 'id' not in cols:
                cursor.execute("""
                    CREATE TABLE email_credentials_new (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        email_address TEXT UNIQUE,
                        api_key TEXT,
                        status TEXT
                    )
                """)
                cursor.execute("""
                    INSERT OR IGNORE INTO email_credentials_new
                        (email_address, api_key, status)
                    SELECT email_address, api_key, status
                    FROM email_credentials
                """)
                cursor.execute("DROP TABLE email_credentials")
                cursor.execute(
                    "ALTER TABLE email_credentials_new RENAME TO email_credentials"
                )

            # email_template
            cursor.execute("PRAGMA table_info(email_template)")
            cols = [c[1] for c in cursor.fetchall()]
            if 'id' not in cols:
                cursor.execute("""
                    CREATE TABLE email_template_new (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        template TEXT,
                        status TEXT
                    )
                """)
                cursor.execute("""
                    INSERT OR IGNORE INTO email_template_new (template, status)
                    SELECT template, status FROM email_template
                """)
                cursor.execute("DROP TABLE email_template")
                cursor.execute(
                    "ALTER TABLE email_template_new RENAME TO email_template"
                )

            # Only advance version on success
            cursor.execute("""
                INSERT OR REPLACE INTO user_preferences (key, value)
                VALUES ('schema_version', '1')
            """)
            cursor.execute("RELEASE SAVEPOINT mig_1")
            logging.info("✅ Migration 1 complete.")

        except Exception as exc:
            cursor.execute("ROLLBACK TO SAVEPOINT mig_1")
            cursor.execute("RELEASE SAVEPOINT mig_1")
            logging.exception("Migration 1 failed; changes were rolled back.")
            raise RuntimeError("Database migration 1 failed; the database was not upgraded.") from exc

    # Add future migrations here:
    # if current < 2:
    #     ...


# ─────────────────────────────────────────────────────────────────────────────
# Public API
# ─────────────────────────────────────────────────────────────────────────────

@log_action("🗄️ Initializing database and tables", log_return=True)
def initialize_database():
    """
    Initialize the SQLite database and all required tables.
    Runs schema migrations BEFORE inserting the schema_version default so
    that existing databases are correctly detected and upgraded.
    """
    backup_dir = DEFAULT_BACKUP_DIR

    # Preferences that are safe to insert with INSERT OR IGNORE
    # (schema_version is managed by the migration system, not here)
    default_prefs = {
        'default_theme':      'light',
        'button_font_size':   '10',
        'label_font_size':    '12',
        'entry_font_size':    '11',
        'export_file_format': 'csv',
        'backup_mode':        'auto',
        'backup_directory':   backup_dir,
        'invite_mode':        'auto',
        'currency':           'Rs',
    }

    try:
        conn   = _connect()
        cursor = conn.cursor()

        # ── Base tables (idempotent) ─────────────────────────────────────────
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_preferences (
                key   TEXT PRIMARY KEY,
                value TEXT
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS verification_code_table (
                code   TEXT UNIQUE,
                expiry TEXT
            )
        """)

        guest_schema = """
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            name              TEXT,
            email             TEXT,
            payment           TEXT,
            payment_type      TEXT,
            date              TEXT,
            time              TEXT,
            event             TEXT,
            gender            TEXT,
            status            TEXT,
            verification_code TEXT,
            qr                TEXT,
            invitations_sent  INTEGER NOT NULL DEFAULT 0
        """
        cursor.execute(f"""
            CREATE TABLE IF NOT EXISTS invited_guests (
                {guest_schema}
            )
        """)
        cursor.execute(f"""
            CREATE TABLE IF NOT EXISTS present_guests (
                {guest_schema}
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS email_credentials (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                email_address TEXT UNIQUE,
                api_key       TEXT,
                status        TEXT
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS email_template (
                id       INTEGER PRIMARY KEY AUTOINCREMENT,
                template TEXT,
                status   TEXT
            )
        """)

        conn.commit()

        # ── Run migrations BEFORE setting defaults ───────────────────────────
        # This is the critical order fix: we must know the *existing* version
        # before any INSERT OR IGNORE can interfere with it.
        _run_migrations(conn, cursor)
        _ensure_columns(cursor)
        conn.commit()

        # ── Insert preference defaults (safe with OR IGNORE) ─────────────────
        cursor.executemany(
            "INSERT OR IGNORE INTO user_preferences (key, value) VALUES (?, ?)",
            default_prefs.items()
        )
        # schema_version inserted here only if migration didn't already set it
        cursor.execute(
            "INSERT OR IGNORE INTO user_preferences (key, value) VALUES ('schema_version', '1')"
        )
        # Remove the retired update preference from older installations.
        cursor.execute("DELETE FROM user_preferences WHERE key = 'update_mode'")
        conn.commit()

        if not os.path.exists(backup_dir):
            os.makedirs(backup_dir)

        return "Database initialized successfully."

    except Exception as e:
        logging.exception("Database initialization failed")
        return f"Error initializing database: {e}"
    finally:
        if 'conn' in locals():
            conn.close()


def initialize_database_if_missing():
    """Ensure the database file and schema exist."""
    if not os.path.exists(db_path):
        initialize_database()


@log_action("Getting User Preferences")
def get_pref(key, default=None):
    """Retrieve a user preference value; returns *default* if not found."""
    if not os.path.exists(db_path):
        try:
            initialize_database()
        except Exception:
            logging.exception("Database initialization failed during get_pref().")
            return default
    try:
        with _session() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT value FROM user_preferences WHERE key = ?", (key,)
            )
            row = cursor.fetchone()
            return row[0] if row else default
    except Exception:
        logging.exception(f"Failed to retrieve preference for key: {key!r}")
        return default


@log_action("Running backup for database")
def backup_db():
    """
    Back up the database using SQLite's online backup API (safe while DB is open).
    Returns (success: bool, path: str | None, error: str | None).
    FIXED: uses sqlite3.Connection.backup() instead of shutil.copy on a live file.
    """
    global backup_path, backed_up

    try:
        initialize_database_if_missing()

        backup_dir = get_pref("backup_directory", DEFAULT_BACKUP_DIR)
        os.makedirs(backup_dir, exist_ok=True)

        timestamp   = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        backup_path = os.path.join(backup_dir, f"guests_backup_{timestamp}.db")

        src = _connect()
        dst = sqlite3.connect(backup_path)
        try:
            src.backup(dst)   # official SQLite online backup
            backed_up = True
            logging.info(f"✅ Backup successful: {backup_path}")
            return True, backup_path, None
        finally:
            dst.close()
            src.close()

    except Exception as e:
        logging.exception("❌ Backup failed.")
        return False, None, str(e)


@log_action("Auto Backup")
def auto_backup():
    """Create the configured startup backup synchronously."""
    if get_pref("backup_mode", "auto") == "auto":
        return backup_db()
    return None


@log_action("🔐 Generating verification code")
def generate_verification_code():
    """Generate a unique 8–12 character verification code."""
    try:
        charset      = string.ascii_letters + string.digits + "!@#$%^&*"
        max_attempts = 100

        for _ in range(max_attempts):
            code = ''.join(secrets.choice(charset) for _ in range(8 + secrets.randbelow(5)))
            if any(c.isupper() for c in code) and any(c in "!@#$%^&*" for c in code):
                if not code_exists_in_db(code):
                    return code

        logging.error("❌ Could not generate unique code in 100 attempts.")
        return None
    except Exception:
        logging.exception("❌ Exception in generate_verification_code")
        return None


@log_action("🔎 Checking if code exists in DB", log_return=True)
def code_exists_in_db(code: str) -> bool:
    """Check whether a verification code already exists."""
    try:
        initialize_database_if_missing()
        with _session() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT 1 FROM verification_code_table WHERE code = ?", (code,)
            )
            return cursor.fetchone() is not None
    except Exception:
        logging.exception("❌ DB error checking code existence")
        return False


def remove_expired_verification_codes():
    """Delete expired verification codes.  FIXED: was datetime.datetime.now()."""
    try:
        initialize_database_if_missing()
        today = datetime.now().date()   # ← was datetime.datetime.now() (bug fix)
        with _session() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "DELETE FROM verification_code_table WHERE DATE(expiry) <= DATE(?, '-2 days')",
                (str(today),)
            )
            conn.commit()
            logging.info("🧹 Expired verification codes cleaned.")
    except Exception:
        logging.exception("Failed to remove expired verification codes")
