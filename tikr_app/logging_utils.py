"""Logging configuration and the ``log_action`` decorator."""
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


import functools
import logging
import time

from tikr_app.config import log_file

logging.basicConfig(
    filename=log_file,
    encoding="utf-8",
    level=logging.INFO,
    format="%(asctime)s %(levelname)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)


def log_action(message=None, level=logging.INFO, log_return=False, log_args=False):
    """
    A decorator that logs detailed information about a function's execution.

    Logs:
    - Function name and custom message
    - Arguments and keyword arguments (optional)
    - Execution start and duration
    - Return value (optional)
    - Exceptions and tracebacks

    Parameters:
    ----------
    message : str, optional
        Custom log message. Defaults to "Running".
    level : int, optional
        Logging level (e.g., logging.INFO, logging.DEBUG). Default is logging.INFO.
    log_return : bool, optional
        Whether to log the return value. Default is False.
    log_args : bool, optional
        Whether to log function arguments. Default is True.

    Returns:
    -------
    decorator : function
        A decorator that logs execution details of the wrapped function.

    Example:
    -------
    @log_action(message="Processing data", level=logging.DEBUG, log_return=True, log_args=False)
    def process_data(data):
        ...
    """
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            func_name = func.__name__
            log_msg = f"[{func_name}] {message or 'Running'}"

            if log_args:
                args_repr = ", ".join(repr(a) for a in args)
                kwargs_repr = ", ".join(f"{k}={v!r}" for k, v in kwargs.items())
                combined_args = ", ".join(filter(None, [args_repr, kwargs_repr]))
                if combined_args:
                    log_msg += f" with args: ({combined_args})"

            logging.log(level, f"🟢 {log_msg}")
            start_time = time.time()

            try:
                result = func(*args, **kwargs)
                elapsed = time.time() - start_time
                formatted = time.strftime("%H:%M:%S", time.gmtime(elapsed))
                ms = f"{int((elapsed % 1) * 1000):03d}"
                logging.log(level, f"✅ [{func_name}] Finished in {formatted}.{ms}")
                if log_return:
                    logging.log(level, f"↩ [{func_name}] Returned: {result!r}")
                return result
            except Exception as e:
                logging.exception(f"❌ [{func_name}] Failed: {e}")
                raise

        return wrapper
    return decorator
