# Changelog

## 1.1.3 — Final stability and polish

- Changed the project license from MIT to GNU GPL-3.0-only for the PyQt6-based public release.

- Fixed a database schema mismatch: both invited and present guest tables now carry invitation counts, preventing dashboard failures and preserving counts through check-in and check-out.
- Added a safe upgrade path for existing databases missing the invitation-count column.
- Database migration failures now stop initialization instead of silently advancing the schema version.
- Added scrollable workspaces and wrapped headings/descriptions to keep controls accessible on smaller displays.
- Separated guest search from its action toolbar and made table columns horizontally scrollable to reduce clipping.
- Reduced the minimum window size and improved QR scanner sizing for shorter displays.
- Theme changes now apply immediately.
- Strengthened spreadsheet formula-injection protection for CSV and Excel exports.
- Improved guest and sender email validation and invitation-template checks.
- Updated AILinkStudio branding, team credits and release documentation.

## 1.1.2 — Startup and error handling

- Fixed a startup error on Windows: a window method named `metric` overrode a built-in Qt method.
- Errors are also printed to the console, and the error dialog no longer opens during repainting.

## 1.1.1 — Bug fixes and stability

- Fixed dashboard totals: checked-in guests now stay in "Invited guests", "Pending", "Invitations sent" and "Recent registrations".
- Invitation counts are kept through check-in and undo.
- Unexpected errors are logged and shown in a dialog instead of closing the app; database startup and backup failures are reported.
- QR scanner: one result per scan, camera released on Esc, camera failures reported.
- Editing a guest no longer overwrites untouched values from older data; the currency label is now used.
- Table actions apply only to a visibly selected row, and the selection follows the guest.
- Email: 20-second network timeout, progress and Cancel for bulk sending, errors reported, guest details escaped.
- Unsaved email settings are no longer overwritten; cleared settings disappear from the form.
- Exports: Excel format is remembered and guest text is not run as a spreadsheet formula.
- A damaged encryption key is kept aside rather than overwritten; the log is written as UTF-8.
- Switched to `opencv-python-headless` to avoid Qt plugin conflicts.

## 1.1.0 — PyQt6 interface

- Replaced the legacy Tkinter interface with a modern PyQt6 desktop UI.
- Added responsive page layout, navigation sidebar, dashboard metrics and resizable guest tables.
- Preserved the existing SQLite schema and local data directory for compatibility with existing Community Edition installations.
- Reimplemented guest creation, editing, deletion, search, manual check-in/check-out and QR camera scanning.
- Reimplemented SendGrid credentials, encrypted key storage, invitation templates and invitation sending.
- Reimplemented CSV, JSON and Excel export, database backup, preferences and data-clearing tools.
- Removed the unused Tkinter UI modules and `tkcalendar` dependency.

## 1.0.0 — Community Edition

- Removed proprietary licensing and activation requirements.
- Removed background threading from the original UI flow.
- Added open-source release documentation and MIT license.
