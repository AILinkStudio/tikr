"""Modern PyQt6 interface for Tikr Community Edition."""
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

from __future__ import annotations
import base64, csv, html, json, logging, os, re, sqlite3, sys, time, traceback
from datetime import datetime
from io import BytesIO
from pathlib import Path
from contextlib import contextmanager

import cv2
import qrcode
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QPixmap, QImage
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QPushButton, QLineEdit, QComboBox, QDateEdit, QTimeEdit, QDoubleSpinBox,
    QTableWidget, QTableWidgetItem, QHeaderView, QTabWidget, QDialog, QFormLayout,
    QDialogButtonBox, QMessageBox, QFileDialog, QPlainTextEdit, QGroupBox,
    QCheckBox, QStackedWidget, QProgressDialog, QScrollArea, QFrame
)
from PyQt6.QtCore import QDate, QTime

from tikr_app.config import db_path, fernet, DEFAULT_BACKUP_DIR, VERSION_NO
from tikr_app.database import initialize_database, initialize_database_if_missing, backup_db, generate_verification_code
from tikr_app.logging_utils import log_file

APP_STYLE = """
* { font-family: 'Segoe UI', Arial; font-size: 10pt; }
QMainWindow, QWidget { background: #f4f7fb; color: #172033; }
QWidget#Sidebar { background: #111c35; }
QLabel#Brand { color: white; font-size: 21pt; font-weight: 700; padding: 16px 12px; }
QLabel#Subtle { color: #64748b; }
QLabel#PageTitle { color: #172033; font-size: 20pt; font-weight: 700; }
QLabel#Metric { color: #172033; font-size: 23pt; font-weight: 700; }
QPushButton { background: #e8eef8; color: #1d355d; border: 0; border-radius: 7px; padding: 9px 14px; font-weight: 600; }
QPushButton:hover { background: #d7e4f7; }
QPushButton#Primary { background: #2563eb; color: white; }
QPushButton#Primary:hover { background: #1d4ed8; }
QPushButton#Danger { background: #fee2e2; color: #991b1b; }
QPushButton#Nav { background: transparent; color: #d8e2f2; text-align: left; padding: 12px 16px; border-radius: 7px; }
QPushButton#Nav:checked, QPushButton#Nav:hover { background: #263a60; color: white; }
QLineEdit, QComboBox, QDateEdit, QTimeEdit, QDoubleSpinBox, QSpinBox, QPlainTextEdit { background: white; border: 1px solid #d8e0ec; border-radius: 6px; padding: 8px; selection-background-color: #2563eb; }
QTableWidget { background: white; alternate-background-color: #f7f9fc; border: 1px solid #e1e7f0; border-radius: 8px; gridline-color: #edf1f6; selection-background-color: #dbeafe; selection-color: #172033; }
QHeaderView::section { background: #edf2f9; color: #334155; border: 0; border-bottom: 1px solid #dbe3ef; padding: 9px 7px; font-weight: 700; }
QTabWidget::pane { border: 1px solid #e1e7f0; border-radius: 8px; background: white; }
QTabBar::tab { padding: 10px 18px; background: #e9eff7; margin-right: 3px; border-top-left-radius: 6px; border-top-right-radius: 6px; }
QTabBar::tab:selected { background: white; color: #2563eb; font-weight: 700; }
QGroupBox { background: white; border: 1px solid #e1e7f0; border-radius: 9px; margin-top: 12px; padding: 12px; font-weight: 700; }
QGroupBox::title { subcontrol-origin: margin; left: 12px; padding: 0 5px; }
"""

DARK_STYLE = """
* { font-family: 'Segoe UI', Arial; font-size: 10pt; }
QMainWindow, QWidget { background: #171d2b; color: #e5eaf3; }
QWidget#Sidebar { background: #0c1425; }
QLabel#Brand { color: white; font-size: 21pt; font-weight: 700; padding: 16px 12px; }
QLabel#Subtle { color: #9aa9c0; }
QLabel#PageTitle, QLabel#Metric { color: #f1f5fb; }
QLabel#PageTitle { font-size: 20pt; font-weight: 700; }
QLabel#Metric { font-size: 23pt; font-weight: 700; }
QPushButton { background: #2b3850; color: #e5eaf3; border: 0; border-radius: 7px; padding: 9px 14px; font-weight: 600; }
QPushButton:hover { background: #394b69; }
QPushButton#Primary { background: #2563eb; color: white; }
QPushButton#Danger { background: #542b35; color: #ffdce2; }
QPushButton#Nav { background: transparent; color: #d8e2f2; text-align: left; padding: 12px 16px; border-radius: 7px; }
QPushButton#Nav:checked, QPushButton#Nav:hover { background: #263a60; color: white; }
QLineEdit, QComboBox, QDateEdit, QTimeEdit, QDoubleSpinBox, QSpinBox, QPlainTextEdit { background: #222c3e; color: #edf2fa; border: 1px solid #3b4960; border-radius: 6px; padding: 8px; }
QTableWidget { background: #1d2738; alternate-background-color: #222e42; color: #edf2fa; border: 1px solid #35435a; border-radius: 8px; gridline-color: #344158; selection-background-color: #315b9d; }
QHeaderView::section { background: #2b3850; color: #e5eaf3; border: 0; padding: 9px 7px; font-weight: 700; }
QTabWidget::pane, QGroupBox { border: 1px solid #35435a; border-radius: 8px; background: #1d2738; }
QTabBar::tab { padding: 10px 18px; background: #2b3850; margin-right: 3px; border-top-left-radius: 6px; border-top-right-radius: 6px; }
QTabBar::tab:selected { background: #1d2738; color: #83b1ff; font-weight: 700; }
QGroupBox { margin-top: 12px; padding: 12px; font-weight: 700; }
QGroupBox::title { subcontrol-origin: margin; left: 12px; padding: 0 5px; }
"""

GUEST_FIELDS = ["name", "email", "payment", "payment_type", "date", "time", "event", "gender", "status"]
TABLE_COLS = ["ID", "Name", "Email", "Payment", "Payment Type", "Date", "Time", "Event", "Gender", "Status", "Invitations"]


@contextmanager
def connect():
    """Yield a configured SQLite connection and always close it."""
    c = sqlite3.connect(db_path, timeout=15)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    try:
        yield c
        c.commit()
    except Exception:
        c.rollback()
        raise
    finally:
        c.close()


def pref(key, default=""):
    with connect() as c:
        r = c.execute("SELECT value FROM user_preferences WHERE key=?", (key,)).fetchone()
        return r[0] if r else default


def parse_amount(value):
    """Read a stored payment such as '1500', '1,500.00' or 'Rs. 1500'."""
    match = re.search(r"\d+(\.\d+)?", str(value).replace(",", ""))
    return float(match.group()) if match else 0.0


def parse_date(value):
    for fmt in ("yyyy-MM-dd", "dd/MM/yyyy", "MM/dd/yyyy", "dd-MM-yyyy", "M/d/yy"):
        d = QDate.fromString(value, fmt)
        if d.isValid():
            return d
    return QDate.currentDate()


def parse_time(value):
    for fmt in ("HH:mm", "H:mm", "HH:mm:ss", "h:mm AP", "h:mmAP"):
        t = QTime.fromString(value, fmt)
        if t.isValid():
            return t
    return QTime(18, 0)


ILLEGAL_XML = re.compile("[\\x00-\\x08\\x0b\\x0c\\x0e-\\x1f]")


def safe_cell(column, value):
    """Stop spreadsheet programs from running guest text as a CSV formula."""
    if column not in ("verification_code", "qr") and isinstance(value, str):
        # Spreadsheet programs may interpret formulas after leading whitespace.
        if value.lstrip(" \t\r\n")[:1] in ("=", "+", "-", "@"):
            return "'" + value
    return value


def set_pref(key, value):
    with connect() as c:
        c.execute("INSERT OR REPLACE INTO user_preferences(key,value) VALUES(?,?)", (key, str(value)))


class GuestDialog(QDialog):
    def __init__(self, parent=None, record=None):
        super().__init__(parent); self.record = record
        self.setWindowTitle("Edit guest" if record else "Add guest")
        self.setMinimumWidth(460)
        screen = self.screen()
        available_height = screen.availableGeometry().height() if screen else 720
        self.resize(500, min(620, max(420, available_height - 80)))
        outer = QVBoxLayout(self)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        content = QWidget()
        form = QFormLayout(content)
        self.inputs = {}
        for key, label in [("name","Full name"),("email","Email"),("payment","Payment amount"),("payment_type","Payment type"),("date","Event date"),("time","Event time"),("event","Event name"),("gender","Gender"),("status","Status")]:
            if key == "date":
                w=QDateEdit(); w.setCalendarPopup(True); w.setDisplayFormat("yyyy-MM-dd"); w.setDate(QDate.currentDate())
            elif key == "time":
                w=QTimeEdit(); w.setDisplayFormat("HH:mm"); w.setTime(QTime(18,0))
            elif key == "payment":
                w=QDoubleSpinBox(); w.setMaximum(999999999); w.setDecimals(2); w.setPrefix(pref("currency","Rs")+" ")
            elif key in ("payment_type","gender","status"):
                w=QComboBox(); choices={"payment_type":["Cash","Bank Transfer","Online","Card","Other"],"gender":["Not specified","Male","Female","Other"],"status":["Pending","Paid","Confirmed","Cancelled"]}[key]; w.addItems(choices)
            else:
                w=QLineEdit(); w.setPlaceholderText(label)
            self.inputs[key]=w; form.addRow(label,w)
        self.initial={}
        if record:
            for k,w in self.inputs.items():
                v="" if record[k] is None else str(record[k])
                if isinstance(w,QLineEdit): w.setText(v)
                elif isinstance(w,QComboBox):
                    if v and w.findText(v)<0: w.addItem(v)
                    w.setCurrentIndex(max(w.findText(v),0))
                elif isinstance(w,QDateEdit): w.setDate(parse_date(v))
                elif isinstance(w,QTimeEdit): w.setTime(parse_time(v))
                elif isinstance(w,QDoubleSpinBox): w.setValue(parse_amount(v))
            self.initial=self._read()
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Save|QDialogButtonBox.StandardButton.Cancel); buttons.accepted.connect(self.accept); buttons.rejected.connect(self.reject); form.addRow(buttons)
        scroll.setWidget(content)
        outer.addWidget(scroll)
    def values(self):
        out=self._read()
        if self.record:
            # Keep the stored value for every field the user did not touch.
            for k,v in out.items():
                if v==self.initial[k]: out[k]=self.record[k]
        return out
    def _read(self):
        out={}
        for k,w in self.inputs.items():
            if isinstance(w,QLineEdit): v=w.text().strip()
            elif isinstance(w,QComboBox): v=w.currentText()
            elif isinstance(w,QDateEdit): v=w.date().toString("yyyy-MM-dd")
            elif isinstance(w,QTimeEdit): v=w.time().toString("HH:mm")
            else: v=f"{w.value():.2f}"
            out[k]=v
        return out
    def accept(self):
        if not self.inputs["name"].text().strip(): QMessageBox.warning(self,"Required field","Please enter the guest's name."); return
        email=self.inputs["email"].text().strip()
        if email and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            QMessageBox.warning(self,"Invalid email","Please enter a valid email address.")
            return
        super().accept()


class CameraDialog(QDialog):
    def __init__(self,parent):
        super().__init__(parent); self.setWindowTitle("QR check-in scanner"); self.resize(680,500); self.setMinimumSize(520,380); self.cap=None
        layout=QVBoxLayout(self); self.view=QLabel("Camera is stopped"); self.view.setAlignment(Qt.AlignmentFlag.AlignCenter); self.view.setMinimumHeight(220); self.view.setStyleSheet("background:#101827;color:white;border-radius:8px")
        layout.addWidget(self.view); self.status=QLabel("Start the camera and show a Tikr guest QR code."); layout.addWidget(self.status)
        row=QHBoxLayout(); start=QPushButton("Start camera"); stop=QPushButton("Stop"); close=QPushButton("Close"); row.addWidget(start);row.addWidget(stop);row.addStretch();row.addWidget(close);layout.addLayout(row)
        self.timer=QTimer(self);self.timer.timeout.connect(self.frame);start.clicked.connect(self.start);stop.clicked.connect(self.stop);close.clicked.connect(self.close)
        self.detector=cv2.QRCodeDetector();self.last_data=None;self.last_seen=0.0;self.failures=0
    def start(self):
        if self.cap:return
        cap=cv2.VideoCapture(0)
        if not cap.isOpened(): cap.release();self.status.setText("Unable to open a camera.");return
        self.cap=cap;self.failures=0;self.last_data=None;self.timer.start(40);self.status.setText("Scanning…")
    def stop(self):
        self.timer.stop()
        if self.cap:self.cap.release();self.cap=None
        self.view.clear();self.view.setText("Camera is stopped")
    def frame(self):
        if not self.cap:return
        ok,frame=self.cap.read()
        if not ok:
            self.failures+=1
            if self.failures>=50:self.stop();self.status.setText("The camera stopped responding. Reconnect it and press Start.")
            return
        self.failures=0
        try:data,_,_=self.detector.detectAndDecode(frame)
        except cv2.error:data=""
        if data:self.handle(data)
        rgb=cv2.cvtColor(frame,cv2.COLOR_BGR2RGB);h,w,ch=rgb.shape
        q=QImage(rgb.data,w,h,ch*w,QImage.Format.Format_RGB888)
        self.view.setPixmap(QPixmap.fromImage(q).scaled(self.view.size(),Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation))
    def handle(self,data):
        # A code held in front of the camera is decoded many times a second;
        # act on it once until it has been out of view for a few seconds.
        now=time.monotonic();repeat=data==self.last_data and now-self.last_seen<3
        self.last_data,self.last_seen=data,now
        if repeat:return
        try:
            payload=json.loads(data);token=payload.get("tikr_token") or payload.get("Verification_Code")
        except (ValueError,AttributeError):self.status.setText("Unrecognized QR code.");return
        try:
            name=self.parent().checkin_token(str(token)) if token else None
        except sqlite3.Error:
            logging.exception("QR check-in failed");self.last_data=None;self.status.setText("Database error. Please scan again.");return
        self.status.setText(f"Checked in: {name}" if name is not None else "QR code not found or guest already checked in.")
    def done(self,result):self.stop();super().done(result)   # Esc / Close button
    def closeEvent(self,e):self.stop();super().closeEvent(e)


class TikrWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Tikr | AILinkStudio")
        self.resize(1240, 800)
        self.setMinimumSize(800, 560)
        root=QWidget();self.setCentralWidget(root);outer=QHBoxLayout(root);outer.setContentsMargins(0,0,0,0);outer.setSpacing(0)
        sidebar=QWidget();sidebar.setObjectName("Sidebar");sidebar.setFixedWidth(205);sl=QVBoxLayout(sidebar);sl.setContentsMargins(12,18,12,18)
        brand=QLabel("tikr");brand.setObjectName("Brand");sl.addWidget(brand);tag=QLabel("EVENT GUEST MANAGER");tag.setStyleSheet("color:#8ea4c7;font-size:8pt;padding-left:14px");sl.addWidget(tag);sl.addSpacing(22)
        self.nav=[]
        for text,idx in [("Overview",0),("Guests",1),("Invitations",2),("Reports & Export",3),("Settings",4)]:
            b=QPushButton(text);b.setObjectName("Nav");b.setCheckable(True);b.clicked.connect(lambda checked=False,i=idx:self.navigate(i));sl.addWidget(b);self.nav.append(b)
        foot=QLabel(f"AILinkStudio\nProject lead: Muhammad Usman Aslam\nCommunity Edition {VERSION_NO}")
        foot.setWordWrap(True)
        foot.setStyleSheet("color:#8ea4c7;padding:12px;font-size:8pt")
        sl.addWidget(foot)
        outer.addWidget(sidebar)
        self.pages=QStackedWidget();outer.addWidget(self.pages,1)
        self.pages.addWidget(self.build_overview());self.pages.addWidget(self.build_guests());self.pages.addWidget(self.build_invitations());self.pages.addWidget(self.build_reports());self.pages.addWidget(self.build_settings())
        self.navigate(0);self.refresh_all();self.load_email_settings()
    def navigate(self,i):
        self.pages.setCurrentIndex(i)
        for n,b in enumerate(self.nav):b.setChecked(n==i)
        if i==0:self.refresh_stats()
        if i==1:self.refresh_guests()
    def page(self,title,desc=""):
        # Scrollable page content keeps every control reachable on short displays.
        w=QWidget()
        outer=QVBoxLayout(w)
        outer.setContentsMargins(0,0,0,0)
        scroll=QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        content=QWidget()
        l=QVBoxLayout(content)
        l.setContentsMargins(24,20,24,24)
        l.setSpacing(14)
        h=QLabel(title)
        h.setObjectName("PageTitle")
        h.setWordWrap(True)
        l.addWidget(h)
        if desc:
            d=QLabel(desc)
            d.setObjectName("Subtle")
            d.setWordWrap(True)
            l.addWidget(d)
        scroll.setWidget(content)
        outer.addWidget(scroll)
        return w,l
    def make_metric_card(self,title):
        box=QGroupBox(title);v=QVBoxLayout(box);num=QLabel("0");num.setObjectName("Metric");v.addWidget(num);return box,num
    def build_overview(self):
        w,l=self.page("Overview","A clear view of your event registrations and attendance.")
        grid=QGridLayout();self.metrics={}
        for i,t in enumerate(["Invited guests","Checked in","Pending","Invitations sent"]):
            box,num=self.make_metric_card(t);grid.addWidget(box,0,i);self.metrics[t]=num
        l.addLayout(grid);row=QHBoxLayout();add=QPushButton("＋ Add guest");add.setObjectName("Primary");add.clicked.connect(self.add_guest);scan=QPushButton("▣ Scan QR code");scan.clicked.connect(self.open_scanner);row.addWidget(add);row.addWidget(scan);row.addStretch();l.addLayout(row)
        box=QGroupBox("Recent registrations");bl=QVBoxLayout(box);self.recent=self.make_table(["Name","Email","Event","Date","Status"]);bl.addWidget(self.recent);l.addWidget(box,1);return w
    def build_guests(self):
        w,l=self.page("Guest management","Add, update, search and manage guest attendance.")
        search_row=QHBoxLayout()
        self.search=QLineEdit()
        self.search.setPlaceholderText("Search by name, email or event…")
        self.search.textChanged.connect(self.refresh_guests)
        search_row.addWidget(self.search,1)
        l.addLayout(search_row)
        actions=QGridLayout()
        add=QPushButton("＋ Add guest");add.setObjectName("Primary");add.clicked.connect(self.add_guest)
        edit=QPushButton("Edit selected");edit.clicked.connect(self.edit_guest)
        delete=QPushButton("Delete");delete.setObjectName("Danger");delete.clicked.connect(self.delete_guest)
        invite=QPushButton("Send invitation");invite.clicked.connect(self.invite_selected)
        check=QPushButton("Check in");check.clicked.connect(self.checkin_selected)
        out=QPushButton("Undo check-in");out.clicked.connect(self.checkout_selected)
        for index,b in enumerate([add,edit,delete,invite,check,out]):
            actions.addWidget(b,index//3,index%3)
        for column in range(3):
            actions.setColumnStretch(column,1)
        l.addLayout(actions)
        self.guest_tabs=QTabWidget()
        self.invited_table=self.make_table(TABLE_COLS)
        self.present_table=self.make_table(TABLE_COLS[:-1])
        self.guest_tabs.addTab(self.invited_table,"Invited guests")
        self.guest_tabs.addTab(self.present_table,"Present guests")
        l.addWidget(self.guest_tabs,1)
        return w
    def build_invitations(self):
        w,l=self.page("Invitations","Configure SendGrid and manage the email template used for guest invitations.")
        form=QGroupBox("SendGrid sender settings");f=QFormLayout(form);self.sender=QLineEdit();self.sender.setPlaceholderText("verified-sender@example.com");self.api=QLineEdit();self.api.setEchoMode(QLineEdit.EchoMode.Password);self.api.setPlaceholderText("SG.…");f.addRow("Verified sender email",self.sender);f.addRow("SendGrid API key",self.api)
        save=QPushButton("Save credentials");save.setObjectName("Primary");save.clicked.connect(self.save_credentials);f.addRow(save);l.addWidget(form)
        tmpl=QGroupBox("Invitation email template");tl=QVBoxLayout(tmpl);hint=QLabel("First line: Subject: Your event invitation\nBlank line, then email body. Placeholders: {name}, {email}, {payment}, {payment_type}, {date}, {time}, {event}, {gender}, {code}.");hint.setWordWrap(True);hint.setObjectName("Subtle");tl.addWidget(hint);self.template=QPlainTextEdit();self.template.setMinimumHeight(170);tl.addWidget(self.template);sv=QPushButton("Save template");sv.clicked.connect(self.save_template);tl.addWidget(sv);l.addWidget(tmpl)
        row=QHBoxLayout();self.auto_invite=QCheckBox("Send invitation automatically when a guest is added");self.auto_invite.setChecked(pref("invite_mode","auto")=="auto");self.auto_invite.toggled.connect(lambda v:set_pref("invite_mode","auto" if v else "manual"));row.addWidget(self.auto_invite);row.addStretch();send=QPushButton("Send to all pending guests");send.setObjectName("Primary");send.clicked.connect(self.send_all);row.addWidget(send);l.addLayout(row);l.addStretch();self.load_email_settings();return w
    def build_reports(self):
        w,l=self.page("Reports & export","Export guest records or create a safe database backup.")
        box=QGroupBox("Export guest data");f=QFormLayout(box);self.export_format=QComboBox();self.export_format.addItems(["CSV","JSON","Excel"]);self.export_format.setCurrentText({"csv":"CSV","json":"JSON","excel":"Excel"}.get(pref("export_file_format","csv").lower(),"CSV"));f.addRow("File format",self.export_format);btn=QPushButton("Export invited and present guests");btn.setObjectName("Primary");btn.clicked.connect(self.export_data);f.addRow(btn);l.addWidget(box)
        backup=QGroupBox("Database backup");bl=QVBoxLayout(backup);bl.addWidget(QLabel(f"Database location: {db_path}"));b=QPushButton("Create backup now");b.clicked.connect(self.make_backup);bl.addWidget(b);l.addWidget(backup);l.addStretch();return w
    def build_settings(self):
        w,l=self.page("Settings","Manage local data, appearance and application preferences.")
        app=QGroupBox("Preferences");f=QFormLayout(app);self.theme=QComboBox();self.theme.addItems(["Light","Dark"]);self.theme.setCurrentText(pref("default_theme","light").title());f.addRow("Theme",self.theme);self.currency=QLineEdit(pref("currency","Rs"));f.addRow("Currency label",self.currency);self.backup_mode=QComboBox();self.backup_mode.addItems(["auto","manual"]);self.backup_mode.setCurrentText(pref("backup_mode","auto"));f.addRow("Startup backup",self.backup_mode);save=QPushButton("Save preferences");save.setObjectName("Primary");save.clicked.connect(self.save_preferences);f.addRow(save);l.addWidget(app)
        clear=QGroupBox("Clear local data");cl=QHBoxLayout(clear);self.clear_kind=QComboBox();self.clear_kind.addItems(["Guest Data","Email and API","Email Template","All Data"]);cl.addWidget(self.clear_kind);d=QPushButton("Delete selected data");d.setObjectName("Danger");d.clicked.connect(self.clear_data);cl.addWidget(d);l.addWidget(clear);l.addStretch();return w
    def make_table(self,headers):
        t=QTableWidget(0,len(headers));t.setHorizontalHeaderLabels(headers);t.setAlternatingRowColors(True);t.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows);t.setSelectionMode(QTableWidget.SelectionMode.SingleSelection);t.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers);t.verticalHeader().setVisible(False);t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents);t.horizontalHeader().setStretchLastSection(False);t.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded);return t
    def refresh_all(self):self.refresh_stats();self.refresh_guests()
    def refresh_stats(self):
        with connect() as c:
            waiting=c.execute("SELECT COUNT(*) FROM invited_guests").fetchone()[0];present=c.execute("SELECT COUNT(*) FROM present_guests").fetchone()[0]
            # Guests present in both tables (possible in older data) count once.
            both=c.execute("SELECT COUNT(*) FROM invited_guests WHERE COALESCE(verification_code,'')<>'' AND verification_code IN (SELECT verification_code FROM present_guests)").fetchone()[0]
            sent=c.execute("SELECT COALESCE(SUM(CAST(invitations_sent AS INTEGER)),0) FROM (SELECT invitations_sent FROM invited_guests UNION ALL SELECT invitations_sent FROM present_guests)").fetchone()[0]
            for k,v in [("Invited guests",waiting+present-both),("Checked in",present),("Pending",waiting-both),("Invitations sent",sent)]:self.metrics[k].setText(str(v))
            rows=c.execute("""SELECT name,email,event,date,status FROM (
                SELECT id,name,email,event,date,status,verification_code FROM invited_guests
                WHERE COALESCE(verification_code,'')='' OR verification_code NOT IN (SELECT COALESCE(verification_code,'') FROM present_guests)
                UNION ALL SELECT id,name,email,event,date,status,verification_code FROM present_guests
            ) ORDER BY id DESC LIMIT 8""").fetchall()
        self.fill_table(self.recent,rows)
    def fill_table(self,table,rows):
        table.setRowCount(len(rows))
        for ri,row in enumerate(rows):
            vals=list(row)
            for ci,val in enumerate(vals):table.setItem(ri,ci,QTableWidgetItem("" if val is None else str(val)))
    def refresh_guests(self):
        if not hasattr(self,"invited_table"):return
        term=self.search.text().strip() if hasattr(self,"search") else ""
        keep={t:self.row_id(t) for t in (self.invited_table,self.present_table)}
        like="%"+term.replace("\\","\\\\").replace("%","\\%").replace("_","\\_")+"%"
        where="WHERE name LIKE ? ESCAPE '\\' OR email LIKE ? ESCAPE '\\' OR event LIKE ? ESCAPE '\\' ORDER BY id DESC"
        cols="id,name,email,payment,payment_type,date,time,event,gender,status"
        with connect() as c:
            a=c.execute(f"SELECT {cols},COALESCE(invitations_sent,0) FROM invited_guests {where}",(like,like,like)).fetchall()
            b=c.execute(f"SELECT {cols} FROM present_guests {where}",(like,like,like)).fetchall()
        for table,rows in ((self.invited_table,a),(self.present_table,b)):
            self.fill_table(table,rows);table.clearSelection();table.setCurrentCell(-1,-1)
            for i,r in enumerate(rows):
                if r["id"]==keep[table]:table.selectRow(i);break
    def row_id(self,table):
        rows=table.selectionModel().selectedRows()
        item=table.item(rows[0].row(),0) if rows else None
        return int(item.text()) if item else None
    def selected_id(self):
        return self.row_id(self.present_table if self.guest_tabs.currentIndex()==1 else self.invited_table)
    def add_guest(self):
        dlg=GuestDialog(self)
        if dlg.exec()!=QDialog.DialogCode.Accepted:return
        v=dlg.values()
        with connect() as c:
            key=(v['name'],v['email'],v['event'])
            match="lower(name)=lower(?) AND lower(email)=lower(?) AND lower(event)=lower(?)"
            dup=c.execute(f"SELECT 1 FROM invited_guests WHERE {match} UNION SELECT 1 FROM present_guests WHERE {match}",key+key).fetchone()
        if dup and QMessageBox.question(self,"Possible duplicate","A guest with the same name, email and event exists. Add anyway?")!=QMessageBox.StandardButton.Yes:return
        code=generate_verification_code()
        if not code:QMessageBox.critical(self,"Error","Could not generate a unique verification code.");return
        buf=BytesIO();qrcode.make(json.dumps({"tikr_token":code})).save(buf,format="PNG");encoded=base64.b64encode(buf.getvalue()).decode()
        with connect() as c:
            c.execute("INSERT INTO verification_code_table(code,expiry) VALUES(?,?)",(code,v['date']))
            guest_id=c.execute("INSERT INTO invited_guests(name,email,payment,payment_type,date,time,event,gender,status,verification_code,qr,invitations_sent) VALUES(?,?,?,?,?,?,?,?,?,?,?,0)",tuple(v[k] for k in GUEST_FIELDS)+(code,encoded)).lastrowid
        self.refresh_all();QMessageBox.information(self,"Guest added",f"Guest saved. Verification code: {code}")
        # Auto-send only when email is set up and the guest has an address.
        if self.auto_invite.isChecked() and v['email'] and self.email_configured():
            try:self.deliver(guest_id)
            except Exception as e:
                logging.exception("Automatic invitation failed")
                QMessageBox.warning(self,"Invitation not sent",f"The guest was saved, but the email failed:\n{e}")
            self.refresh_all()
    def edit_guest(self):
        gid=self.selected_id()
        if gid is None:QMessageBox.information(self,"Select a guest","Select a guest row first.");return
        table="present_guests" if self.guest_tabs.currentIndex()==1 else "invited_guests"
        with connect() as c:r=c.execute(f"SELECT * FROM {table} WHERE id=?",(gid,)).fetchone()
        if not r:return
        dlg=GuestDialog(self,r)
        if dlg.exec()!=QDialog.DialogCode.Accepted:return
        v=dlg.values()
        with connect() as c:c.execute(f"UPDATE {table} SET name=?,email=?,payment=?,payment_type=?,date=?,time=?,event=?,gender=?,status=? WHERE id=?",tuple(v[k] for k in GUEST_FIELDS)+(gid,))
        self.refresh_all()
    def delete_guest(self):
        gid=self.selected_id()
        if gid is None:QMessageBox.information(self,"Select a guest","Select a guest row first.");return
        if QMessageBox.question(self,"Delete guest","Permanently delete this guest record?")!=QMessageBox.StandardButton.Yes:return
        table="present_guests" if self.guest_tabs.currentIndex()==1 else "invited_guests"
        with connect() as c:
            c.execute(f"DELETE FROM verification_code_table WHERE code=(SELECT verification_code FROM {table} WHERE id=?)",(gid,))
            c.execute(f"DELETE FROM {table} WHERE id=?",(gid,))
        self.refresh_all()
    def invite_selected(self):
        gid=self.selected_id()
        if gid is None or self.guest_tabs.currentIndex()!=0:
            QMessageBox.information(self,"Select invited guest","Choose a row under Invited guests first.");return
        self.send_invitation(gid)
        self.refresh_all()
    def checkin_selected(self):
        gid=self.selected_id()
        if gid is None or self.guest_tabs.currentIndex()!=0:QMessageBox.information(self,"Select invited guest","Choose a row under Invited guests.");return
        if self.move_guest(gid,True):self.refresh_all()
    def checkout_selected(self):
        gid=self.selected_id()
        if gid is None or self.guest_tabs.currentIndex()!=1:QMessageBox.information(self,"Select present guest","Choose a row under Present guests.");return
        if self.move_guest(gid,False):self.refresh_all()
    def move_guest(self,gid,checkin):
        src,dst=("invited_guests","present_guests") if checkin else ("present_guests","invited_guests")
        with connect() as c:
            r=c.execute(f"SELECT * FROM {src} WHERE id=?",(gid,)).fetchone()
            if not r:return False
            cols=[x[1] for x in c.execute(f"PRAGMA table_info({dst})").fetchall()]
            vals={k:r[k] for k in r.keys() if k in cols and k!="id"}
            names=','.join(vals);marks=','.join('?' for _ in vals)
            c.execute(f"INSERT INTO {dst} ({names}) VALUES ({marks})",tuple(vals.values()));c.execute(f"DELETE FROM {src} WHERE id=?",(gid,))
        return True
    def checkin_token(self,token):
        """Check in the guest holding *token*; return their name, or None."""
        with connect() as c:r=c.execute("SELECT id,name FROM invited_guests WHERE verification_code=?",(token,)).fetchone()
        if not r or not self.move_guest(r["id"],True):return None
        return r["name"] or ""
    def open_scanner(self):
        dlg=CameraDialog(self);dlg.exec();dlg.deleteLater();self.refresh_all()
    def load_email_settings(self):
        with connect() as c:
            cr=c.execute("SELECT email_address,api_key FROM email_credentials WHERE status='default' LIMIT 1").fetchone();tr=c.execute("SELECT template FROM email_template WHERE status='default' LIMIT 1").fetchone()
        self.sender.clear();self.api.clear();self.template.clear()
        if cr:
            self.sender.setText(cr['email_address'] or "")
            try:self.api.setText(fernet.decrypt(cr['api_key'].encode()).decode())
            except Exception:self.api.clear()
        if tr:self.template.setPlainText(tr['template'])
    def save_credentials(self):
        email=self.sender.text().strip();key=self.api.text().strip()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email) or not key.startswith("SG."):
            QMessageBox.warning(self,"Invalid credentials","Enter a valid sender email and SendGrid API key.")
            return
        encrypted=fernet.encrypt(key.encode()).decode()
        with connect() as c:c.execute("UPDATE email_credentials SET status='inactive'");c.execute("INSERT INTO email_credentials(email_address,api_key,status) VALUES(?,?,'default') ON CONFLICT(email_address) DO UPDATE SET api_key=excluded.api_key,status='default'",(email,encrypted))
        QMessageBox.information(self,"Saved","SendGrid credentials saved securely on this device.")
    def save_template(self):
        value=self.template.toPlainText().strip()
        if "\n\n" not in value or not value.lower().startswith("subject:"):
            QMessageBox.warning(self,"Template format","Start with 'Subject: …', followed by a blank line and the message body.")
            return
        subject,body=value.split("\n\n",1)
        if not subject.split(":",1)[1].strip() or not body.strip():
            QMessageBox.warning(self,"Template format","Provide both an email subject and a message body.")
            return
        with connect() as c:
            c.execute("UPDATE email_template SET status='inactive'")
            c.execute("INSERT INTO email_template(template,status) VALUES(?,'default')",(value,))
        QMessageBox.information(self,"Saved","Invitation template saved.")
    def email_configured(self):
        with connect() as c:
            return bool(c.execute("SELECT 1 FROM email_credentials WHERE status='default'").fetchone() and c.execute("SELECT 1 FROM email_template WHERE status='default'").fetchone())
    def deliver(self,gid):
        """Email one invitation; raise on any failure. Returns the address."""
        with connect() as c:
            guest=c.execute("SELECT * FROM invited_guests WHERE id=?",(gid,)).fetchone();cred=c.execute("SELECT email_address,api_key FROM email_credentials WHERE status='default'").fetchone();tmpl=c.execute("SELECT template FROM email_template WHERE status='default'").fetchone()
        if not cred or not tmpl:raise RuntimeError("Set a default SendGrid sender/API key and email template first.")
        if not guest:raise RuntimeError("This guest no longer exists.")
        if not (guest['email'] or "").strip():raise RuntimeError("This guest has no email address.")
        from sendgrid import SendGridAPIClient
        from sendgrid.helpers.mail import Mail,Attachment,FileContent,FileName,FileType,Disposition
        try:api=fernet.decrypt(cred['api_key'].encode()).decode()
        except Exception:raise RuntimeError("The saved API key cannot be decrypted. Enter and save it again.") from None
        text=tmpl['template'].replace("\r\n","\n")
        if "\n\n" not in text or ":" not in text.split("\n\n",1)[0]:raise RuntimeError("The email template needs a 'Subject:' line, a blank line, then the message.")
        subject_raw,body=text.split("\n\n",1);subject=subject_raw.split(":",1)[1].strip()
        keys=("name","email","payment","payment_type","date","time","event","gender")
        vals={"{%s}"%k:"" if guest[k] is None else str(guest[k]) for k in keys};vals["{code}"]=guest['verification_code'] or ""
        pattern=re.compile("|".join(map(re.escape,vals)))
        subject=pattern.sub(lambda m:vals[m[0]],subject)
        body=pattern.sub(lambda m:html.escape(vals[m[0]]),body)
        msg=Mail(from_email=cred['email_address'],to_emails=guest['email'],subject=subject,html_content=body.replace("\n","<br>")+("<br><br><i>QR code attached.</i>" if guest['qr'] else ""))
        if guest['qr']:
            msg.attachment=Attachment(FileContent(guest['qr']),FileName("tikr-qr.png"),FileType("image/png"),Disposition("attachment"))
        client=SendGridAPIClient(api);client.client.timeout=20   # never hang forever
        response=client.send(msg)
        if response.status_code!=202:raise RuntimeError(f"SendGrid returned HTTP {response.status_code}.")
        with connect() as c:c.execute("UPDATE invited_guests SET invitations_sent=COALESCE(invitations_sent,0)+1 WHERE id=?",(gid,))
        return guest['email']
    def send_invitation(self,gid):
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:address=self.deliver(gid);error=None
        except Exception as e:logging.exception("Invitation failed");error=str(e)
        finally:QApplication.restoreOverrideCursor()
        if error:QMessageBox.warning(self,"Invitation not sent",error)
        else:QMessageBox.information(self,"Invitation sent",f"Invitation sent to {address}.")
    def send_all(self):
        if not self.email_configured():QMessageBox.warning(self,"Email not set up","Save your SendGrid sender/API key and an email template first.");return
        with connect() as c:ids=[r[0] for r in c.execute("SELECT id FROM invited_guests WHERE TRIM(COALESCE(email,''))<>'' ORDER BY id")]
        if not ids:QMessageBox.information(self,"No guests","There are no pending guests with an email address.");return
        if QMessageBox.question(self,"Send invitations",f"Attempt to send invitations to {len(ids)} pending guests?")!=QMessageBox.StandardButton.Yes:return
        progress=QProgressDialog("Sending invitations…","Cancel",0,len(ids),self);progress.setWindowModality(Qt.WindowModality.WindowModal);progress.setMinimumDuration(0)
        sent=failed=streak=0;last_error=""
        for n,gid in enumerate(ids):
            progress.setValue(n);QApplication.processEvents()
            if progress.wasCanceled():break
            try:self.deliver(gid);sent+=1;streak=0
            except Exception as e:
                logging.exception("Invitation failed");failed+=1;streak+=1;last_error=str(e)
                if streak>=3:break   # bad key, no network, etc.
        progress.close();progress.deleteLater();self.refresh_all()
        message=f"Sent {sent} of {len(ids)} invitations."
        if failed:message+=f"\n{failed} failed. Last error: {last_error}"
        if streak>=3:message+="\nStopped after 3 failures in a row."
        QMessageBox.information(self,"Completed",message)
    def export_data(self):
        fmt=self.export_format.currentText().lower();set_pref("export_file_format",fmt);folder=QFileDialog.getExistingDirectory(self,"Choose export folder",str(Path.home()))
        if not folder:return
        stamp=datetime.now().strftime("%Y%m%d_%H%M%S")
        try:
            with connect() as c:
                for table in ["invited_guests","present_guests"]:
                    rows=c.execute(f"SELECT * FROM {table}").fetchall();headers=[x[1] for x in c.execute(f"PRAGMA table_info({table})").fetchall()]
                    path=os.path.join(folder,f"{table}_{stamp}.{ 'xlsx' if fmt=='excel' else fmt }")
                    if fmt=="csv":
                        with open(path,"w",newline="",encoding="utf-8-sig") as f:
                            w=csv.writer(f);w.writerow(headers);w.writerows([[safe_cell(h,r[h]) for h in headers] for r in rows])
                    elif fmt=="json":
                        with open(path,"w",encoding="utf-8") as f:json.dump([dict(r) for r in rows],f,indent=2,ensure_ascii=False)
                    else:
                        from openpyxl import Workbook
                        wb=Workbook();ws=wb.active;ws.append(list(headers))
                        for r in rows:
                            ws.append([
                                ILLEGAL_XML.sub("", safe_cell(h, value)) if isinstance(value, str) else value
                                for h, value in zip(headers, r)
                            ])
                        wb.save(path)
            QMessageBox.information(self,"Export complete",f"Guest data exported to:\n{folder}")
        except Exception as e:QMessageBox.critical(self,"Export failed",str(e))
    def make_backup(self):
        ok,path,error=backup_db()
        if ok:QMessageBox.information(self,"Backup created",f"Database backup saved to:\n{path}")
        else:QMessageBox.critical(self,"Backup failed",error or "Unknown error")
    def save_preferences(self):
        theme=self.theme.currentText().lower()
        set_pref("default_theme",theme)
        set_pref("currency",self.currency.text().strip() or "Rs")
        set_pref("backup_mode",self.backup_mode.currentText())
        QApplication.instance().setStyleSheet(DARK_STYLE if theme=="dark" else APP_STYLE)
        QMessageBox.information(self,"Saved","Preferences saved.")
    def clear_data(self):
        kind=self.clear_kind.currentText()
        if QMessageBox.question(self,"Confirm deletion",f"Permanently delete {kind.lower()}? This cannot be undone.")!=QMessageBox.StandardButton.Yes:return
        actions={"Guest Data":["invited_guests","present_guests","verification_code_table"],"Email and API":["email_credentials"],"Email Template":["email_template"],"All Data":["invited_guests","present_guests","verification_code_table","email_credentials","email_template"]}
        with connect() as c:
            for table in actions[kind]:c.execute(f"DELETE FROM {table}")
        self.refresh_all();self.load_email_settings();QMessageBox.information(self,"Data cleared",f"{kind} cleared.")


_error_dialog_pending = False


def handle_exception(exc_type, exc, tb):
    """Log and report errors. Without this PyQt6 aborts on any slot exception."""
    global _error_dialog_pending
    details = "".join(traceback.format_exception(exc_type, exc, tb))
    logging.error("Unhandled error:\n%s", details)
    if sys.stderr:
        print(details, file=sys.stderr)
    if _error_dialog_pending or not QApplication.instance():
        return
    _error_dialog_pending = True
    message = f"{exc}\n\nDetails were written to:\n{log_file}"

    def show():
        global _error_dialog_pending
        QApplication.restoreOverrideCursor()
        try:
            QMessageBox.critical(None, "Unexpected error", message)
        finally:
            _error_dialog_pending = False

    # Deferred: opening a dialog while Qt is painting causes recursive repaints.
    QTimer.singleShot(0, show)


def run_app():
    app=QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName("Tikr")
    app.setApplicationDisplayName("Tikr | AILinkStudio")
    app.setOrganizationName("AILinkStudio")
    app.setStyle("Fusion")
    sys.excepthook=handle_exception
    result=initialize_database()
    if result.startswith("Error"):
        QMessageBox.critical(None,"Tikr cannot start",f"{result}\n\nDatabase: {db_path}");return 1
    backup_error=None
    if pref("backup_mode","auto")=="auto":
        ok,_,error=backup_db()
        if not ok:backup_error=error
    app.setStyleSheet(DARK_STYLE if pref("default_theme","light").lower()=="dark" else APP_STYLE)
    win=TikrWindow();win.show()
    if backup_error:QMessageBox.warning(win,"Startup backup failed",backup_error)
    return app.exec()
