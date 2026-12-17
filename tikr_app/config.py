"""Application configuration and per-installation data paths."""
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


import os
import tempfile
import time
from pathlib import Path
from cryptography.fernet import Fernet

APP_DIR = Path.home() / ".tikr"
APP_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = APP_DIR / "tikr.db"
LOG_PATH = APP_DIR / "tikr.log"
KEY_PATH = APP_DIR / "credentials.key"
BACKUP_DIR = APP_DIR / "backups"

def _load_local_fernet():
    """Load or create the per-installation key used for local API-key storage.

    An unreadable key is never silently overwritten: a permission or I/O error
    propagates, and a corrupt key file is kept aside before a new one is made.
    """
    try:
        return Fernet(KEY_PATH.read_bytes().strip())
    except FileNotFoundError:
        pass
    except ValueError:
        KEY_PATH.replace(KEY_PATH.with_name(f"credentials.key.invalid-{int(time.time())}"))
    key_bytes = Fernet.generate_key()
    KEY_PATH.write_bytes(key_bytes)
    try:
        os.chmod(KEY_PATH, 0o600)
    except OSError:
        pass
    return Fernet(key_bytes)

fernet = _load_local_fernet()
TEMP_DIR = tempfile.gettempdir()
db_path = str(DB_PATH)
log_file = str(LOG_PATH)
DEFAULT_BACKUP_DIR = str(BACKUP_DIR)
VERSION_NO = "1.1.3"
