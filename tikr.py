"""Tikr - free event guest management and check-in software."""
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

import tikr_app.logging_utils  # configure file logging before startup
from tikr_app.app import run_app

if __name__ == "__main__":
    raise SystemExit(run_app())
