"""Regression tests for Tikr's local SQLite data layer."""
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


import sqlite3

import tikr_app.config as config
import tikr_app.database as database


def point_database(tmp_path, monkeypatch):
    db_file = tmp_path / "tikr.db"
    backup_dir = tmp_path / "backups"
    monkeypatch.setattr(config, "db_path", str(db_file))
    monkeypatch.setattr(database, "db_path", str(db_file))
    monkeypatch.setattr(config, "DEFAULT_BACKUP_DIR", str(backup_dir))
    monkeypatch.setattr(database, "DEFAULT_BACKUP_DIR", str(backup_dir))
    return db_file, backup_dir


def test_fresh_database_supports_guest_moves_and_invitation_totals(tmp_path, monkeypatch):
    db_file, _ = point_database(tmp_path, monkeypatch)

    assert database.initialize_database() == "Database initialized successfully."
    assert database.initialize_database() == "Database initialized successfully."

    with sqlite3.connect(db_file) as conn:
        for table in ("invited_guests", "present_guests"):
            columns = {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}
            assert "invitations_sent" in columns

        conn.execute(
            "INSERT INTO invited_guests(name, invitations_sent) VALUES (?, ?)",
            ("Guest One", 2),
        )
        conn.execute(
            "INSERT INTO present_guests(name, invitations_sent) VALUES (?, ?)",
            ("Guest Two", 3),
        )
        total = conn.execute(
            """SELECT COALESCE(SUM(CAST(invitations_sent AS INTEGER)), 0)
               FROM (
                   SELECT invitations_sent FROM invited_guests
                   UNION ALL
                   SELECT invitations_sent FROM present_guests
               )"""
        ).fetchone()[0]

    assert total == 5

    # Simulate the same column-preserving transfer used by check-in/check-out.
    with sqlite3.connect(db_file) as conn:
        row = conn.execute("SELECT * FROM invited_guests WHERE name='Guest One'").fetchone()
        source_columns = [item[1] for item in conn.execute("PRAGMA table_info(invited_guests)")]
        target_columns = {item[1] for item in conn.execute("PRAGMA table_info(present_guests)")}
        names = [name for name in source_columns if name != "id" and name in target_columns]
        values = [row[source_columns.index(name)] for name in names]
        conn.execute(
            f"INSERT INTO present_guests ({','.join(names)}) VALUES ({','.join('?' for _ in names)})",
            values,
        )
        conn.execute("DELETE FROM invited_guests WHERE name='Guest One'")
        moved_count = conn.execute(
            "SELECT invitations_sent FROM present_guests WHERE name='Guest One'"
        ).fetchone()[0]
    assert moved_count == 2


def test_existing_database_is_upgraded_without_losing_guest_data(tmp_path, monkeypatch):
    db_file, _ = point_database(tmp_path, monkeypatch)

    with sqlite3.connect(db_file) as conn:
        for table in ("invited_guests", "present_guests"):
            invitation_column = ", invitations_sent TEXT" if table == "invited_guests" else ""
            conn.execute(
                f"""CREATE TABLE {table} (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT, email TEXT, payment TEXT, payment_type TEXT,
                    date TEXT, time TEXT, event TEXT, gender TEXT, status TEXT,
                    verification_code TEXT, qr TEXT{invitation_column}
                )"""
            )
        conn.execute("CREATE TABLE user_preferences (key TEXT PRIMARY KEY, value TEXT)")
        conn.execute("CREATE TABLE verification_code_table (code TEXT UNIQUE, expiry TEXT)")
        conn.execute(
            """CREATE TABLE email_credentials (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email_address TEXT UNIQUE, api_key TEXT, status TEXT
            )"""
        )
        conn.execute(
            """CREATE TABLE email_template (
                id INTEGER PRIMARY KEY AUTOINCREMENT, template TEXT, status TEXT
            )"""
        )
        conn.execute(
            "INSERT INTO invited_guests(name, invitations_sent) VALUES (?, ?)",
            ("Legacy guest", "4"),
        )

    assert database.initialize_database() == "Database initialized successfully."

    with sqlite3.connect(db_file) as conn:
        assert conn.execute(
            "SELECT name, invitations_sent FROM invited_guests"
        ).fetchone() == ("Legacy guest", "4")
        columns = {row[1] for row in conn.execute("PRAGMA table_info(present_guests)")}
        assert "invitations_sent" in columns


def test_sqlite_online_backup_is_readable(tmp_path, monkeypatch):
    db_file, backup_dir = point_database(tmp_path, monkeypatch)
    assert database.initialize_database() == "Database initialized successfully."

    with sqlite3.connect(db_file) as conn:
        conn.execute("INSERT INTO invited_guests(name) VALUES (?)", ("Backup guest",))

    ok, backup_path, error = database.backup_db()
    assert ok, error
    assert backup_path
    assert backup_dir.exists()

    with sqlite3.connect(backup_path) as backup:
        assert backup.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert backup.execute("SELECT name FROM invited_guests").fetchone()[0] == "Backup guest"



def test_failed_schema_migration_does_not_mark_database_upgraded(tmp_path, monkeypatch):
    db_file, _ = point_database(tmp_path, monkeypatch)
    with sqlite3.connect(db_file) as conn:
        conn.execute("CREATE TABLE email_credentials (email_address TEXT)")
        conn.execute("CREATE TABLE email_template (template TEXT)")
        conn.execute("CREATE TABLE user_preferences (key TEXT PRIMARY KEY, value TEXT)")

    result = database.initialize_database()
    assert result.startswith("Error initializing database:")
    with sqlite3.connect(db_file) as conn:
        version = conn.execute(
            "SELECT value FROM user_preferences WHERE key='schema_version'"
        ).fetchone()
    assert version is None
