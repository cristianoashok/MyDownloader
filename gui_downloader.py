"""MyDownloader - IDM-style download manager window (PySide6, or PySide2 on Windows 7).

Run:  python gui_downloader.py
Needs: pip install PySide6 yt-dlp requests
The download engine is in engine.py and the download list / Chrome listener in manager.py.
"""
import os
import sys
import subprocess

from qt_compat import QtCore, QtGui, QtSvg, QtWidgets, QAction, LEGACY, run, enable_high_dpi

Qt, QObject, Signal, QTimer, QDateTime, QSize, QRectF, QByteArray, QFileInfo = (
    QtCore.Qt, QtCore.QObject, QtCore.Signal, QtCore.QTimer, QtCore.QDateTime, QtCore.QSize,
    QtCore.QRectF, QtCore.QByteArray, QtCore.QFileInfo)
QIcon, QPixmap, QPainter, QColor, QGuiApplication, QPalette, QFont, QKeySequence = (
    QtGui.QIcon, QtGui.QPixmap, QtGui.QPainter, QtGui.QColor, QtGui.QGuiApplication, QtGui.QPalette,
    QtGui.QFont, QtGui.QKeySequence)
QSvgRenderer = QtSvg.QSvgRenderer
_W = QtWidgets
(QApplication, QMainWindow, QWidget, QDialog, QToolBar, QSplitter, QTreeWidget, QTreeWidgetItem,
 QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView, QPlainTextEdit, QLabel,
 QVBoxLayout, QHBoxLayout, QGridLayout, QFormLayout, QLineEdit, QPushButton, QComboBox,
 QCheckBox, QSpinBox, QGroupBox, QFileDialog, QMessageBox, QMenu, QSystemTrayIcon,
 QStyledItemDelegate, QStyle, QStyleOptionViewItem, QFileIconProvider, QDialogButtonBox,
 QFrame, QSizePolicy, QProgressBar) = (
    _W.QApplication, _W.QMainWindow, _W.QWidget, _W.QDialog, _W.QToolBar, _W.QSplitter, _W.QTreeWidget,
    _W.QTreeWidgetItem, _W.QTableWidget, _W.QTableWidgetItem, _W.QHeaderView, _W.QAbstractItemView,
    _W.QPlainTextEdit, _W.QLabel, _W.QVBoxLayout, _W.QHBoxLayout, _W.QGridLayout, _W.QFormLayout,
    _W.QLineEdit, _W.QPushButton, _W.QComboBox, _W.QCheckBox, _W.QSpinBox, _W.QGroupBox, _W.QFileDialog,
    _W.QMessageBox, _W.QMenu, _W.QSystemTrayIcon, _W.QStyledItemDelegate, _W.QStyle,
    _W.QStyleOptionViewItem, _W.QFileIconProvider, _W.QDialogButtonBox, _W.QFrame, _W.QSizePolicy,
    _W.QProgressBar)

from engine import (human_size, human_time, find_aria2c, find_ffmpeg, find_deno, CATEGORIES, categorize,
                    app_folders)
from manager import DownloadManager, EXTENSION_PORT

APP_NAME = "MyDownloader"
ACCENT = "#0d9488"   # teal

# ============================================================
# ICONS (small inline SVGs, so the app needs no image files)
# ============================================================
_SVG = {
    'add': '<circle cx="12" cy="12" r="9"/><path d="M12 8v8M8 12h8"/>',
    'resume': '<path d="M8 5.5v13l10-6.5z" fill="{c}"/>',
    'stop': '<rect x="6.5" y="6.5" width="11" height="11" rx="1.5" fill="{c}"/>',
    'stopall': '<rect x="3" y="7" width="8" height="10" rx="1.2" fill="{c}"/>'
               '<rect x="13" y="7" width="8" height="10" rx="1.2" fill="{c}"/>',
    'delete': '<path d="M4 7h16M9 7V4.5h6V7M6.5 7l1 13h9l1-13M10 11v6M14 11v6"/>',
    'clean': '<path d="M4 7h16M9 7V4.5h6V7M6.5 7l1 13h9l1-13"/><path d="M9.5 13.5l2 2 3.5-4"/>',
    'folder': '<path d="M3 6.5A1.5 1.5 0 0 1 4.5 5H9l2 2.5h8.5A1.5 1.5 0 0 1 21 9v9.5a1.5 1.5 0 0 1'
              '-1.5 1.5h-15A1.5 1.5 0 0 1 3 18.5z"/>',
    'options': '<path d="M4 7h10M18 7h2M4 17h4M12 17h8"/><circle cx="16" cy="7" r="2"/>'
               '<circle cx="10" cy="17" r="2"/>',
    'all': '<path d="M12 4v11M7.5 10.5 12 15l4.5-4.5M5 19.5h14"/>',
    'file': '<path d="M6.5 3h7.5l4.5 4.5V20a1 1 0 0 1-1 1h-11a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1z" fill="{c}" '
            'fill-opacity=".14"/><path d="M14 3v4.5h4.5"/>',
    'unfinished': '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>',
    'pause': '<rect x="6.5" y="5.5" width="3.8" height="13" rx="1" fill="{c}"/>'
             '<rect x="13.7" y="5.5" width="3.8" height="13" rx="1" fill="{c}"/>',
    'downloading': '<path d="M12 4v10M8 10l4 4 4-4"/><path d="M5 19h14"/>',
    'failed': '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.8v5M12 16.2h.01"/>',
    'search': '<circle cx="11" cy="11" r="6"/><path d="M20 20l-4.6-4.6"/>',
    'more': '<circle cx="5.5" cy="12" r="1.3" fill="{c}"/><circle cx="12" cy="12" r="1.3" fill="{c}"/>'
            '<circle cx="18.5" cy="12" r="1.3" fill="{c}"/>',
    'plus': '<path d="M12 5v14M5 12h14"/>',
    'tag': '<path d="M4 6.5V4h2.5M4 4l7.5 7.5M13 20l7-7-7-7H6v7z"/>',
    'finished': '<circle cx="12" cy="12" r="8.5"/><path d="M8.5 12.3l2.4 2.4 4.6-5"/>',
}


def svg_icon(name, color=None, size=24):
    color = color or T['icon']
    body = _SVG[name].replace('{c}', color)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{color}" '
           f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{body}</svg>')
    renderer = QSvgRenderer(QByteArray(svg.encode()))
    icon = QIcon()
    for s in (size, size * 2):
        pm = QPixmap(s, s)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        renderer.render(p)
        p.end()
        icon.addPixmap(pm)
    return icon


_app_icon = None

# The app icon (also used to make icon.ico / icon.png and the extension icons):
# a teal tile with a bold arrow landing on a tray.
APP_ICON_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">'
    '<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">'
    '<stop offset="0" stop-color="#2dd4bf"/><stop offset="1" stop-color="#0f766e"/></linearGradient></defs>'
    '<rect x="8" y="8" width="240" height="240" rx="58" fill="url(#g)"/>'
    '<path d="M128 52v96" stroke="#fff" stroke-width="26" stroke-linecap="round"/>'
    '<path d="M84 110l44 44 44-44" fill="none" stroke="#fff" stroke-width="26" stroke-linecap="round" '
    'stroke-linejoin="round"/>'
    '<path d="M64 166v18a16 16 0 0 0 16 16h96a16 16 0 0 0 16-16v-18" fill="none" stroke="#ffffff" '
    'stroke-opacity=".78" stroke-width="18" stroke-linecap="round" stroke-linejoin="round"/></svg>')


def app_icon():
    """The app icon from icon.ico / icon.png next to the app; a drawn fallback if missing."""
    global _app_icon
    if _app_icon is not None:
        return _app_icon
    for folder in app_folders():
        for name in ('icon.ico', 'icon.png'):
            p = os.path.join(folder, name)
            if os.path.isfile(p):
                icon = QIcon(p)
                if not icon.isNull():
                    _app_icon = icon
                    return icon
    svg = APP_ICON_SVG
    renderer = QSvgRenderer(QByteArray(svg.encode()))
    icon = QIcon()
    for s in (16, 24, 32, 48, 64, 128):
        pm = QPixmap(s, s)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        renderer.render(p)
        p.end()
        icon.addPixmap(pm)
    _app_icon = icon
    return icon


_icon_provider = None
_CAT_COLORS = {'Video': '#7c4dff', 'Music': '#d81b60', 'Programs': '#1f6feb',
               'Compressed': '#d98a00', 'Documents': '#c62828', 'General': '#607080'}
_cat_icons = {}


def file_icon(path):
    """The real Windows icon once the file exists; a colored icon per category until then."""
    global _icon_provider
    if os.path.isfile(path):
        if _icon_provider is None:
            _icon_provider = QFileIconProvider()
        icon = _icon_provider.icon(QFileInfo(path))
        if not icon.isNull() and icon.availableSizes():
            return icon
    cat = categorize(path)
    if cat not in _cat_icons:
        _cat_icons[cat] = svg_icon('file', _CAT_COLORS.get(cat, '#607080'))
    return _cat_icons[cat]


def open_path(path):
    """Open a file or folder with the system default app."""
    if not os.path.exists(path):
        return False
    if sys.platform.startswith('win'):
        os.startfile(path)                                   # noqa: only exists on Windows
    elif sys.platform == 'darwin':
        subprocess.Popen(['open', path])
    else:
        subprocess.Popen(['xdg-open', path])
    return True


def show_in_folder(path):
    """Open the folder and select the file (Windows), or just open the folder."""
    if sys.platform.startswith('win') and os.path.exists(path):
        subprocess.Popen(['explorer', '/select,', os.path.normpath(path)])
    else:
        open_path(os.path.dirname(path) if os.path.isfile(path) else path)


# ============================================================
# THREAD BRIDGE: manager callbacks arrive on worker threads; signals move them to the UI thread
# ============================================================
class Bridge(QObject):
    log = Signal(str)
    added = Signal(object)
    removed = Signal(str)
    ask = Signal(object)
    busy = Signal(str)


# ============================================================
# TABLE PIECES
# ============================================================
COLS = ["File Name", "Size", "Status", "Time Left", "Transfer Rate", "Date Added"]
C_NAME, C_SIZE, C_STATUS, C_LEFT, C_RATE, C_DATE = range(6)
ROLE_ID = Qt.UserRole
ROLE_SORT = Qt.UserRole + 1
ROLE_PROGRESS = Qt.UserRole + 2
ROLE_STATE = Qt.UserRole + 3
ROLE_RETRY = Qt.UserRole + 4


class SortItem(QTableWidgetItem):
    """Sorts by a hidden number (bytes, seconds, date) instead of the text shown."""
    def __lt__(self, other):
        a, b = self.data(ROLE_SORT), other.data(ROLE_SORT)
        if a is not None and b is not None:
            return a < b
        return super().__lt__(other)


class StatusDelegate(QStyledItemDelegate):
    """Status column: a slim progress bar with the percentage beside it while downloading,
    otherwise a colored dot and the status text."""

    def paint(self, painter, option, index):
        state = index.data(ROLE_STATE)
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        text = opt.text
        opt.text = ''
        # Draw the cell background with the table's own (stylesheet) style, so selection,
        # hover and row lines match the other columns
        style = option.widget.style() if option.widget else QApplication.style()
        style.drawControl(QStyle.CE_ItemViewItem, opt, painter, option.widget)

        r = QRectF(option.rect).adjusted(10, 0, -10, 0)
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        fg = index.data(Qt.ForegroundRole)
        pen_color = fg.color() if hasattr(fg, 'color') else QColor(T['text'])
        if state in ('Downloading', 'Paused'):
            pct = max(0, min(100, int(index.data(ROLE_PROGRESS) or 0)))
            label_w = 92 if state == 'Paused' else 40
            bar = QRectF(r.left(), r.center().y() - 3, max(20.0, r.width() - label_w - 8), 6)
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(T['track']))
            painter.drawRoundedRect(bar, 3, 3)
            if pct:
                fill = QRectF(bar)
                fill.setWidth(bar.width() * pct / 100)
                painter.setBrush(QColor(T['accent'] if state == 'Downloading' else T['paused']))
                painter.drawRoundedRect(fill, 3, 3)
            painter.setPen(QColor(T['muted'] if state == 'Paused' else T['text']))
            painter.drawText(QRectF(bar.right() + 8, r.top(), label_w, r.height()),
                             Qt.AlignVCenter | Qt.AlignLeft, text)
        else:
            dot = {'Completed': T['ok'], 'Error': T['err'], 'Queued': T['paused']}.get(state, T['paused'])
            if index.data(ROLE_RETRY):
                dot = T['warn']
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(dot))
            painter.drawEllipse(QRectF(r.left(), r.center().y() - 4, 8, 8))
            painter.setPen(pen_color)
            painter.drawText(QRectF(r.left() + 16, r.top(), r.width() - 16, r.height()),
                             Qt.AlignVCenter | Qt.AlignLeft, text)
        painter.restore()


# ============================================================
# DIALOGS
# ============================================================
class AddUrlDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Add URL")
        self.setMinimumWidth(520)
        lay = QVBoxLayout(self)

        lay.addWidget(QLabel("Address (file link or video page):"))
        self.url = QLineEdit()
        self.url.setPlaceholderText("https://")
        clip = QGuiApplication.clipboard().text().strip()
        if clip.startswith(('http://', 'https://')) and '\n' not in clip:
            self.url.setText(clip)
            self.url.selectAll()
        lay.addWidget(self.url)

        self.adv = QGroupBox("Use referer and cookies (for links that need a login)")
        self.adv.setCheckable(True)
        self.adv.setChecked(False)
        form = QFormLayout(self.adv)
        self.referer = QLineEdit()
        self.referer.setPlaceholderText("Page the link came from (optional)")
        self.cookie = QLineEdit()
        self.cookie.setPlaceholderText("name=value; name2=value2 (optional)")
        form.addRow("Referer:", self.referer)
        form.addRow("Cookie:", self.cookie)
        lay.addWidget(self.adv)

        btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btns.button(QDialogButtonBox.Ok).setText("OK")
        btns.accepted.connect(self._ok)
        btns.rejected.connect(self.reject)
        lay.addWidget(btns)

    def _ok(self):
        if not self.url.text().strip().startswith(('http://', 'https://')):
            QMessageBox.warning(self, "Add URL", "Please enter a link that starts with http:// or https://")
            return
        self.accept()

    def values(self):
        extra = {}
        if self.adv.isChecked():
            if self.referer.text().strip():
                extra['referer'] = self.referer.text().strip()
            if self.cookie.text().strip():
                extra['cookie'] = self.cookie.text().strip()
        return self.url.text().strip(), extra


class DownloadInfoDialog(QDialog):
    """IDM's 'Download File Info': confirm name, folder and category before starting."""
    def __init__(self, pending, mgr, on_done):
        super().__init__(None)                      # top-level, so it shows even when the app is in the tray
        self.pending, self.mgr, self.on_done = pending, mgr, on_done
        self.setWindowTitle("Download File Info")
        self.setWindowIcon(app_icon())
        self.setWindowFlag(Qt.WindowStaysOnTopHint, True)
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.setMinimumWidth(600)

        lay = QVBoxLayout(self)
        lay.setSpacing(10)

        top = QHBoxLayout()
        icon = QLabel()
        icon.setPixmap(file_icon(pending.filename).pixmap(44, 44))
        icon.setContentsMargins(0, 2, 8, 0)
        icon.setAlignment(Qt.AlignTop)
        top.addWidget(icon)

        grid = QGridLayout()
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(8)
        grid.setColumnStretch(1, 1)

        grid.addWidget(QLabel("URL:"), 0, 0)
        url = QLineEdit(pending.url)
        url.setReadOnly(True)
        url.setCursorPosition(0)
        grid.addWidget(url, 0, 1, 1, 2)

        grid.addWidget(QLabel("Category:"), 1, 0)
        self.category = QComboBox()
        self.category.addItems(['General'] + list(CATEGORIES))
        self.category.setCurrentText(categorize(pending.filename))
        self.category.currentTextChanged.connect(self._category_changed)
        grid.addWidget(self.category, 1, 1)

        grid.addWidget(QLabel("Save As:"), 2, 0)
        start_path = mgr.unique_path(os.path.join(mgr.folder_for(pending.filename), pending.filename))
        self.path = QLineEdit(start_path)
        grid.addWidget(self.path, 2, 1)
        browse = QPushButton("Browse…")
        browse.setToolTip("Choose folder and file name")
        browse.clicked.connect(self._browse)
        grid.addWidget(browse, 2, 2)

        self.details = QLabel()
        self.details.setObjectName("muted")
        grid.addWidget(self.details, 3, 1, 1, 2)
        top.addLayout(grid, 1)
        lay.addLayout(top)

        # The download is already running quietly in the background (pre-download);
        # the dialog only keeps the size line up to date once the server reports it.
        self.confirmed = False
        self._update_details()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._update_details)
        self.timer.start(1000)

        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setObjectName("rule")
        lay.addWidget(line)

        btns = QHBoxLayout()
        later = QPushButton("Download Later")
        later.clicked.connect(lambda: self._finish(start=False))
        start = QPushButton("Start Download")
        start.setDefault(True)
        start.setObjectName("primary")
        start.clicked.connect(lambda: self._finish(start=True))
        cancel = QPushButton("Cancel")
        cancel.clicked.connect(self.reject)
        btns.addWidget(later)
        btns.addStretch(1)
        btns.addWidget(start)
        btns.addWidget(cancel)
        lay.addLayout(btns)

    def _update_details(self):
        p, t = self.pending, self.pending.task
        size = (t.total_size if t else 0) or p.size
        info = []
        if p.quality:
            info.append(f"Quality: {p.quality}")
        info.append(f"Size: {human_size(size) or 'Unknown'}")
        if p.source:
            info.append(f"From: {p.source}")
        self.details.setText("     ".join(info))

    def reject(self):
        if not self.confirmed:
            self.mgr.discard_pending(self.pending)     # Cancel / close: stop and delete the partial file
        self.timer.stop()
        super().reject()

    def _category_changed(self, cat):
        name = os.path.basename(self.path.text().strip()) or self.pending.filename
        self.path.setText(os.path.join(self.mgr.folder_for(name, cat), name))

    def _browse(self):
        path, _ = QFileDialog.getSaveFileName(self, "Save As", self.path.text().strip())
        if path:
            self.path.setText(os.path.normpath(path))

    def _finish(self, start):
        path = self.path.text().strip()
        if not path or not os.path.basename(path):
            QMessageBox.warning(self, "Save As", "Please choose where to save the file.")
            return
        path = self.mgr.unique_path(os.path.abspath(os.path.expanduser(path)))
        self.confirmed = True
        self.timer.stop()
        self.on_done(self.pending, path, start)
        self.accept()

    def showEvent(self, e):
        super().showEvent(e)
        self.raise_()
        self.activateWindow()


class ProgressWindow(QDialog):
    """IDM-style window for one download: opens when the download starts, updates live,
    and turns into a "Download complete" panel when it finishes. Closing it only hides
    the window; the download keeps going."""

    def __init__(self, task, mgr, on_closed):
        super().__init__(None)
        self.task, self.mgr, self.on_closed = task, mgr, on_closed
        self.setWindowIcon(app_icon())
        self.setWindowFlags(Qt.Window | Qt.WindowCloseButtonHint | Qt.WindowMinimizeButtonHint)
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.setMinimumWidth(520)
        self._state = None

        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 18, 20, 16)
        lay.setSpacing(10)

        head = QHBoxLayout()
        head.setSpacing(12)
        self.icon = QLabel()
        self.icon.setPixmap(file_icon(task.display_path).pixmap(36, 36))
        self.icon.setAlignment(Qt.AlignTop)
        head.addWidget(self.icon)
        names = QVBoxLayout()
        names.setSpacing(2)
        self.name = QLabel()
        self.name.setObjectName("title")
        self.name.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.url = QLabel()
        self.url.setObjectName("muted")
        self.url.setTextInteractionFlags(Qt.TextSelectableByMouse)
        names.addWidget(self.name)
        names.addWidget(self.url)
        head.addLayout(names, 1)
        lay.addLayout(head)

        self.bar = QProgressBar()
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(8)
        self.bar.setRange(0, 100)
        lay.addWidget(self.bar)

        grid = QGridLayout()
        grid.setHorizontalSpacing(18)
        grid.setVerticalSpacing(6)
        self.vals = {}
        for i, key in enumerate(("Status", "Downloaded", "Speed", "Time left", "Size", "Saved to")):
            k = QLabel(key)
            k.setObjectName("muted")
            v = QLabel()
            v.setTextInteractionFlags(Qt.TextSelectableByMouse)
            if key == "Saved to":
                v.setWordWrap(True)
                grid.addWidget(k, 3, 0)
                grid.addWidget(v, 3, 1, 1, 3)
            else:
                grid.addWidget(k, i // 2, (i % 2) * 2)
                grid.addWidget(v, i // 2, (i % 2) * 2 + 1)
            self.vals[key] = v
        grid.setColumnStretch(1, 1)
        grid.setColumnStretch(3, 1)
        lay.addLayout(grid)

        rule = QFrame()
        rule.setFrameShape(QFrame.HLine)
        rule.setObjectName("rule")
        lay.addWidget(rule)

        btns = QHBoxLayout()
        self.b_folder = QPushButton("Open folder")
        self.b_folder.clicked.connect(self._open_folder)
        self.b_cancel = QPushButton("Cancel download")
        self.b_cancel.setObjectName("danger")
        self.b_cancel.clicked.connect(self._cancel)
        self.b_pause = QPushButton("Pause")
        self.b_pause.clicked.connect(self._pause_resume)
        self.b_open = QPushButton("Open file")
        self.b_open.setObjectName("primary")
        self.b_open.clicked.connect(self._open_file)
        self.b_close = QPushButton("Close")
        self.b_close.clicked.connect(self.close)
        for b in (self.b_folder, self.b_cancel, self.b_pause, self.b_open, self.b_close):
            b.setAutoDefault(False)          # only "Open file" is highlighted, and only when done
        btns.addWidget(self.b_folder)
        btns.addWidget(self.b_cancel)
        btns.addStretch(1)
        btns.addWidget(self.b_pause)
        btns.addWidget(self.b_open)
        btns.addWidget(self.b_close)
        lay.addLayout(btns)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_view)
        self.timer.start(500)
        self.update_view()
        self.adjustSize()

    def update_view(self):
        t = self.task
        if t.task_id not in self.mgr.tasks:          # deleted from the list
            self.close()
            return
        st = t.status
        pct = t.current_progress
        self.name.setText(t.display_name)
        self.url.setText(t.url if len(t.url) < 90 else t.url[:60] + "…" + t.url[-25:])
        self.url.setToolTip(t.url)
        self.bar.setValue(pct)
        done = st == 'Completed'
        if self.bar.property('done') != done:
            self.bar.setProperty('done', done)
            self.bar.style().unpolish(self.bar)
            self.bar.style().polish(self.bar)

        if st == 'Error' and t.retryable:
            status = "Waiting for network"
        elif st == 'Error':
            status = t.error or "Failed"
        elif st == 'Downloading':
            status = "Receiving data…" if t.downloaded else "Connecting…"
        else:
            status = {'Completed': "Download complete", 'Paused': "Paused", 'Queued': "Waiting to start"}.get(st, st)
        size = t.total_size
        self.vals["Status"].setText(status)
        self.vals["Status"].setToolTip(t.error if st == 'Error' else "")
        self.vals["Downloaded"].setText(
            (human_size(t.downloaded) or "0 B") + (f"  ({pct}%)" if size else ""))
        self.vals["Speed"].setText(f"{human_size(t.speed)}/s" if st == 'Downloading' and t.speed else "–")
        self.vals["Time left"].setText(human_time(t.eta) if st == 'Downloading' and t.eta is not None else "–")
        self.vals["Size"].setText(human_size(size) or "Unknown")
        self.vals["Saved to"].setText(t.display_path)
        self.setWindowTitle(f"{pct}% · {t.display_name}" if not done else f"Complete · {t.display_name}")

        if st != self._state:
            self._state = st
            running = st in ('Downloading', 'Queued')
            self.b_pause.setVisible(not done)
            self.b_pause.setText("Pause" if running else "Resume")
            self.b_cancel.setVisible(not done)
            self.b_open.setVisible(done)
            self.b_close.setText("Close" if done else "Hide")
            self.b_close.setToolTip("" if done else "Hide this window. The download keeps going.")
            if done:
                self.icon.setPixmap(file_icon(t.display_path).pixmap(36, 36))
                self.b_open.setDefault(True)
                self.b_open.setFocus()
                self.raise_()

    def _pause_resume(self):
        if self.task.status in ('Downloading', 'Queued'):
            self.task.pause()
        else:
            self.task.resume()
        self._state = None
        self.update_view()

    def _cancel(self):
        if QMessageBox.question(self, "Cancel download",
                                f"Stop downloading “{self.task.display_name}” and delete the partial file?",
                                QMessageBox.Yes | QMessageBox.No, QMessageBox.No) == QMessageBox.Yes:
            self.mgr.delete(self.task.task_id, delete_file=True)
            self.close()

    def _open_file(self):
        if open_path(self.task.display_path):
            self.close()
        else:
            QMessageBox.information(self, "Open file", "The file was moved or deleted.")

    def _open_folder(self):
        p = self.task.display_path
        show_in_folder(p if os.path.exists(p) else os.path.dirname(p))

    def closeEvent(self, e):
        self.timer.stop()
        self.on_closed(self.task.task_id)
        super().closeEvent(e)


class OptionsDialog(QDialog):
    def __init__(self, mgr, parent=None):
        super().__init__(parent)
        self.mgr = mgr
        s = mgr.settings
        self.setWindowTitle("Settings")
        self.setMinimumWidth(560)
        lay = QVBoxLayout(self)

        g1 = QGroupBox("Saving files")
        f1 = QFormLayout(g1)
        row = QHBoxLayout()
        self.save_dir = QLineEdit(s['save_dir'])
        b = QPushButton("Browse…")
        b.clicked.connect(self._browse)
        row.addWidget(self.save_dir, 1)
        row.addWidget(b)
        f1.addRow("Default folder:", row)
        self.use_cat = QCheckBox("Sort into category folders (Video, Music, Programs, …)")
        self.use_cat.setChecked(s['use_categories'])
        f1.addRow("", self.use_cat)
        self.ask = QCheckBox("Show the Download File Info dialog before starting")
        self.ask.setChecked(s['ask_before_download'])
        f1.addRow("", self.ask)
        self.pre = QCheckBox("Start downloading while that dialog is open (like IDM)")
        self.pre.setChecked(s.get('predownload', True))
        self.pre.setEnabled(self.ask.isChecked())
        self.ask.toggled.connect(self.pre.setEnabled)
        f1.addRow("", self.pre)
        lay.addWidget(g1)

        g2 = QGroupBox("Connection")
        f2 = QFormLayout(g2)
        self.conns = QSpinBox()
        self.conns.setRange(1, 16)
        self.conns.setValue(int(s['connections']))
        f2.addRow("Connections per download:", self.conns)
        self.limit = QSpinBox()
        self.limit.setRange(0, 1_000_000)
        self.limit.setSingleStep(100)
        self.limit.setSuffix(" KB/s")
        self.limit.setSpecialValueText("Unlimited")
        self.limit.setValue(int(s['speed_limit_kb']))
        f2.addRow("Speed limit:", self.limit)
        self.cookies = QComboBox()
        self.cookies.addItems(["None", "Chrome", "Edge", "Firefox", "Brave", "Opera"])
        self.cookies.setCurrentText(s.get('cookie_browser', 'None'))
        self.cookies.setToolTip("Only for links added by hand. Downloads from the Chrome extension "
                                "already include cookies.")
        f2.addRow("Cookies from browser:", self.cookies)
        lay.addWidget(g2)

        ga = QGroupBox("Appearance")
        fa = QFormLayout(ga)
        self.theme = QComboBox()
        self.theme.addItem("System default (follows Windows)", 'system')
        self.theme.addItem("Light", 'light')
        self.theme.addItem("Dark", 'dark')
        self.theme.setCurrentIndex(max(0, self.theme.findData(s.get('theme', 'system'))))
        fa.addRow("Theme:", self.theme)
        lay.addWidget(ga)

        g3 = QGroupBox("Behavior")
        f3 = QVBoxLayout(g3)
        self.tray = QCheckBox("Keep running in the system tray when the window is closed")
        self.tray.setChecked(s['close_to_tray'])
        self.notify = QCheckBox("Notify me when a download finishes")
        self.notify.setChecked(s['notify_complete'])
        self.progress_win = QCheckBox("Show a progress window when a download starts (like IDM)")
        self.progress_win.setChecked(s.get('show_progress_window', True))
        self.logging = QCheckBox("Activity log (for troubleshooting): record and show it in the window")
        self.logging.setChecked(s.get('logging', False))
        f3.addWidget(self.tray)
        f3.addWidget(self.notify)
        f3.addWidget(self.progress_win)
        f3.addWidget(self.logging)
        lay.addWidget(g3)

        g4 = QGroupBox("Status")
        f4 = QFormLayout(g4)
        f4.addRow("Chrome extension:", QLabel(
            f"Listening on 127.0.0.1:{EXTENSION_PORT}" if mgr.server_ok else "Not listening (port in use?)"))
        f4.addRow("aria2c:", QLabel(find_aria2c() or "Not found (place aria2c.exe next to the app)"))
        f4.addRow("ffmpeg:", QLabel(find_ffmpeg() or "Not found (place ffmpeg.exe next to the app)"))
        f4.addRow("Deno (YouTube):", QLabel(find_deno() or "Not found (place deno.exe next to the app)"))
        lay.addWidget(g4)

        btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btns.accepted.connect(self._save)
        btns.rejected.connect(self.reject)
        lay.addWidget(btns)

    def _browse(self):
        d = QFileDialog.getExistingDirectory(self, "Default download folder", self.save_dir.text())
        if d:
            self.save_dir.setText(os.path.normpath(d))

    def _save(self):
        self.mgr.save_settings({
            'save_dir': self.save_dir.text().strip() or self.mgr.settings['save_dir'],
            'use_categories': self.use_cat.isChecked(),
            'ask_before_download': self.ask.isChecked(),
            'connections': self.conns.value(),
            'speed_limit_kb': self.limit.value(),
            'cookie_browser': self.cookies.currentText(),
            'close_to_tray': self.tray.isChecked(),
            'notify_complete': self.notify.isChecked(),
            'logging': self.logging.isChecked(),
            'predownload': self.pre.isChecked(),
            'theme': self.theme.currentData(),
            'show_progress_window': self.progress_win.isChecked(),
        })
        apply_theme(self.theme.currentData(), self.parent())
        self.accept()


# ============================================================
# MAIN WINDOW
# ============================================================
class MainWindow(QMainWindow):
    def __init__(self, mgr):
        super().__init__()
        self.mgr = mgr
        self.rows = {}               # task_id -> [items per column]
        self.last_status = {}        # task_id -> status, to spot finished downloads
        self.open_dialogs = []
        self.progress_windows = {}   # task_id -> ProgressWindow
        self.loading = True          # don't pop progress windows for downloads restored at startup
        self.quitting = False
        self.tray_hint_shown = False

        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(app_icon())
        self.resize(1180, 680)

        self._build_actions()
        self._build_body()
        self._build_toolbar()
        self._build_statusbar()
        self._build_tray()

        # Manager -> window (through signals, because callbacks come from worker threads)
        self.bridge = Bridge()
        self.bridge.log.connect(self._append_log)
        self.bridge.added.connect(self._add_row)
        self.bridge.removed.connect(self._remove_row)
        self.bridge.ask.connect(self._ask)
        self.bridge.busy.connect(self._busy)
        mgr.on_log = self.bridge.log.emit
        mgr.on_task_added = self.bridge.added.emit
        mgr.on_task_removed = self.bridge.removed.emit
        mgr.on_ask = self.bridge.ask.emit
        mgr.on_busy = self.bridge.busy.emit

        for task in mgr.tasks.values():
            self._add_row(task)
            self.last_status[task.task_id] = task.status
        self.loading = False

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(500)
        self._update_actions()

    # ---------------- Building the window ----------------
    def _build_actions(self):
        def act(text, icon, slot, shortcut=None, tip=None):
            a = QAction(svg_icon(icon), text, self)
            a.triggered.connect(slot)
            if shortcut:
                a.setShortcut(QKeySequence(shortcut))
            a.setToolTip(tip or text)
            return a
        self.a_add = act("Add URL", 'plus', self.add_url, "Ctrl+N", "Add a download link (Ctrl+N)")
        self.a_resume = act("Resume", 'resume', self.resume_selected, "Ctrl+R", "Resume selected (Ctrl+R)")
        self.a_stop = act("Pause", 'pause', self.stop_selected, "Ctrl+P", "Pause selected (Ctrl+P)")
        self.a_stopall = act("Pause all", 'stopall', self.mgr.pause_all, None, "Pause all downloads")
        self.a_delete = act("Delete", 'delete', self.delete_selected, "Del", "Delete selected (Del)")
        self.a_clean = act("Clear completed", 'clean', self.delete_completed, None,
                           "Remove finished downloads from the list (asks whether to keep the files)")
        self.a_folder = act("Open download folder", 'folder', self.open_folder, None, "Open the download folder")
        self.a_options = act("Settings", 'options', self.show_options, "Ctrl+,", "Settings (Ctrl+,)")
        self.a_progress = act("Show progress", 'downloading', self.show_progress_selected, None,
                              "Show the progress window")
        for a in (self.a_add, self.a_resume, self.a_stop, self.a_delete, self.a_options):
            self.addAction(a)          # keyboard shortcuts work without a menu bar
        self._paint_action_icons()

    def _paint_action_icons(self):
        for a, name in ((self.a_delete, 'delete'), (self.a_clean, 'clean'), (self.a_folder, 'folder'),
                        (self.a_options, 'options'), (self.a_resume, 'resume'), (self.a_stop, 'pause'),
                        (self.a_stopall, 'stopall'), (self.a_progress, 'downloading')):
            a.setIcon(svg_icon(name))
        self.a_add.setIcon(svg_icon('plus', T['on_accent']))
        if hasattr(self, 'add_btn'):
            self.add_btn.setIcon(svg_icon('plus', T['on_accent']))
        if hasattr(self, 'more_btn'):
            self.more_btn.setIcon(svg_icon('more'))
            self.search.setPlaceholderText("Search downloads")
            self.search_icon.setIcon(svg_icon('search', T['muted']))

    def theme_changed(self):
        """Called after switching light/dark: repaint icons and rows that draw their own colors."""
        self._paint_action_icons()
        self._paint_sidebar_icons()
        self.refresh()

    def _build_toolbar(self):
        tb = QToolBar("Main")
        tb.setObjectName("main")
        tb.setMovable(False)
        tb.setFloatable(False)
        tb.setIconSize(QSize(18, 18))
        tb.setToolButtonStyle(Qt.ToolButtonIconOnly)
        tb.setContextMenuPolicy(Qt.PreventContextMenu)

        add = self.add_btn = QPushButton("  Add URL")
        add.setObjectName("primary")
        add.setToolTip(self.a_add.toolTip())
        add.clicked.connect(self.add_url)
        add.setCursor(Qt.PointingHandCursor)
        tb.addWidget(add)
        tb.addSeparator()
        for a in (self.a_resume, self.a_stop, self.a_stopall):
            tb.addAction(a)
        tb.addSeparator()
        for a in (self.a_delete, self.a_clean):
            tb.addAction(a)

        spacer = QWidget()
        spacer.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        tb.addWidget(spacer)

        self.search = QLineEdit()
        self.search.setObjectName("search")
        self.search.setClearButtonEnabled(True)
        self.search.setFixedWidth(240)
        self.search.setAccessibleName("Search downloads")
        self.search_icon = self.search.addAction(svg_icon('search'), QLineEdit.LeadingPosition)
        self.search.textChanged.connect(lambda *_: self._apply_filter())
        tb.addWidget(self.search)
        tb.addSeparator()
        tb.addAction(self.a_folder)
        tb.addAction(self.a_options)

        more = QMenu(self)
        self.a_log = QAction("Activity log", self, checkable=True,
                             checked=bool(self.mgr.settings.get('logging', False)))
        self.a_log.toggled.connect(self.set_logging)
        more.addAction(self.a_log)
        more.addSeparator()
        exit_a = more.addAction("Exit MyDownloader")
        exit_a.triggered.connect(self.quit_app)
        self.more_btn = QtWidgets.QToolButton()
        self.more_btn.setToolTip("More")
        self.more_btn.setAccessibleName("More")
        self.more_btn.setMenu(more)
        self.more_btn.setPopupMode(QtWidgets.QToolButton.InstantPopup)
        tb.addWidget(self.more_btn)
        for w in tb.findChildren(QtWidgets.QToolButton):
            w.setCursor(Qt.PointingHandCursor)
        self.addToolBar(tb)
        self._paint_action_icons()

    def _build_body(self):
        self.sidebar = QTreeWidget()
        self.sidebar.setObjectName("nav")
        self.sidebar.setHeaderHidden(True)
        self.sidebar.setColumnCount(2)
        self.sidebar.setRootIsDecorated(False)
        self.sidebar.setIndentation(0)
        self.sidebar.setMinimumWidth(190)
        self.sidebar.setMaximumWidth(260)
        self.sidebar.setIconSize(QSize(16, 16))
        self.sidebar.header().setStretchLastSection(False)
        self.sidebar.header().setSectionResizeMode(0, QHeaderView.Stretch)
        self.sidebar.header().setSectionResizeMode(1, QHeaderView.Fixed)
        self.sidebar.header().resizeSection(1, 40)
        self.nav = {}

        def nav_item(text, key, icon):
            it = QTreeWidgetItem([text, ""])
            it.setData(0, ROLE_ID, key)
            it.setTextAlignment(1, Qt.AlignRight | Qt.AlignVCenter)
            it.setData(0, ROLE_SORT, icon)
            self.nav[key] = it
            return it

        def heading(text):
            it = QTreeWidgetItem([text.upper(), ""])
            it.setFlags(Qt.NoItemFlags)
            f = it.font(0)
            f.setPointSizeF(max(7.5, f.pointSizeF() - 1.5))
            f.setBold(True)
            it.setFont(0, f)
            it.setData(0, ROLE_STATE, 'heading')
            return it

        items = [nav_item("All downloads", ('all', None), 'all'),
                 nav_item("Downloading", ('downloading', None), 'downloading'),
                 nav_item("Completed", ('finished', None), 'finished'),
                 nav_item("Unfinished", ('unfinished', None), 'unfinished'),
                 nav_item("Failed", ('failed', None), 'failed'),
                 heading("Categories")]
        for cat in list(CATEGORIES) + ['General']:
            items.append(nav_item(cat, ('cat', cat), 'tag'))
        self.sidebar.addTopLevelItems(items)
        self.sidebar.setCurrentItem(items[0])
        self.sidebar.currentItemChanged.connect(lambda *_: self._apply_filter())
        self._paint_sidebar_icons()

        self.table = QTableWidget(0, len(COLS))
        self.table.setHorizontalHeaderLabels(COLS)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setShowGrid(False)
        self.table.setAlternatingRowColors(False)
        self.table.setWordWrap(False)
        self.table.setMouseTracking(True)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(38)
        self.table.setIconSize(QSize(18, 18))
        self.table.setItemDelegateForColumn(C_STATUS, StatusDelegate(self.table))
        # Every column can be resized by dragging the line between headers; widths are remembered
        h = self.table.horizontalHeader()
        h.setHighlightSections(False)
        h.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        h.setSectionResizeMode(QHeaderView.Interactive)
        h.setStretchLastSection(True)
        h.setMinimumSectionSize(50)
        widths = self.mgr.settings.get('column_widths') or []
        defaults = [360, 90, 170, 95, 105, 160]
        for col, w in enumerate(defaults):
            ok = col < len(widths) and isinstance(widths[col], int) and widths[col] >= 50
            self.table.setColumnWidth(col, widths[col] if ok else w)
        self.table.setTextElideMode(Qt.ElideMiddle)        # "Anonymity - Ma…(1080p).mp4"
        self.table.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        h.sectionDoubleClicked.connect(lambda col: self.table.resizeColumnToContents(col))
        self.table.setSortingEnabled(True)
        self.table.sortByColumn(C_DATE, Qt.DescendingOrder)
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._context_menu)
        self.table.itemSelectionChanged.connect(self._update_actions)
        self.table.cellDoubleClicked.connect(self._double_click)

        self.empty_hint = QLabel("No downloads yet\n\nClick Add URL, or download something in Chrome.",
                                 self.table.viewport())
        self.empty_hint.setAlignment(Qt.AlignCenter)
        self.empty_hint.setObjectName("hint")

        self.log_box = QPlainTextEdit()
        self.log_box.setReadOnly(True)
        self.log_box.setMaximumBlockCount(2000)
        self.log_box.setObjectName("log")

        right = QSplitter(Qt.Vertical)
        right.addWidget(self.table)
        right.addWidget(self.log_box)
        right.setStretchFactor(0, 4)
        right.setStretchFactor(1, 1)
        right.setSizes([480, 140])
        self.log_box.setVisible(bool(self.mgr.settings.get('logging', False)))

        main = QSplitter(Qt.Horizontal)
        main.addWidget(self.sidebar)
        main.addWidget(right)
        main.setStretchFactor(1, 1)
        main.setSizes([210, 970])
        main.setHandleWidth(1)
        self.setCentralWidget(main)

    def _build_statusbar(self):
        sb = self.statusBar()
        self.busy_label = QLabel("")
        self.speed_label = QLabel("")
        self.speed_label.setMinimumWidth(230)
        self.speed_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.ext_label = QLabel("")
        self._update_status_label()
        sb.addWidget(self.busy_label, 1)
        sb.addPermanentWidget(self.speed_label)
        sb.addPermanentWidget(self.ext_label)

    def _update_status_label(self):
        tools = [("aria2c", find_aria2c()), ("ffmpeg", find_ffmpeg())]
        if not LEGACY:      # Deno doesn't exist for Windows 7 / 32-bit, so don't nag about it
            tools.append(("deno", find_deno()))
        missing = [n for n, ok in tools if not ok]
        ext = "● Chrome connected" if self.mgr.server_ok else "○ Chrome not connected"
        self.ext_label.setText(ext + ("   ·   Missing: " + ", ".join(missing) if missing else ""))
        self.ext_label.setToolTip("\n".join(f"{n}: {'found' if ok else 'not found'}" for n, ok in tools))

    def _build_tray(self):
        self.tray = None
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        self.tray = QSystemTrayIcon(app_icon(), self)
        self.tray.setToolTip(APP_NAME)
        menu = QMenu()
        show = menu.addAction("Show MyDownloader")
        show.triggered.connect(self.show_window)
        menu.addAction(self.a_add)
        menu.addAction(self.a_stopall)
        menu.addSeparator()
        quit_a = menu.addAction("Exit")
        quit_a.triggered.connect(self.quit_app)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(
            lambda reason: self.show_window() if reason in (QSystemTrayIcon.Trigger,
                                                           QSystemTrayIcon.DoubleClick) else None)
        self.tray.show()

    # ---------------- Rows ----------------
    def _add_row(self, task):
        if task.task_id in self.rows:
            return
        self.table.setSortingEnabled(False)
        row = self.table.rowCount()
        self.table.insertRow(row)
        items = [SortItem() for _ in COLS]
        items[C_NAME].setData(ROLE_ID, task.task_id)
        items[C_NAME].setIcon(file_icon(task.display_path))
        for col in (C_SIZE, C_LEFT, C_RATE):
            items[col].setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
        for col, it in enumerate(items):
            self.table.setItem(row, col, it)
        self.rows[task.task_id] = items
        self._fill_row(task, items)
        self.table.setSortingEnabled(True)
        self._apply_filter()
        # Like IDM: a new download that starts right away gets its own progress window
        if not self.loading and task.status in ('Downloading', 'Queued'):
            self.open_progress(task)

    def _remove_row(self, task_id):
        items = self.rows.pop(task_id, None)
        self.last_status.pop(task_id, None)
        if items:
            self.table.removeRow(items[0].row())
        self._apply_filter()

    def _fill_row(self, task, items):
        st = task.status
        items[C_NAME].setText(task.display_name)
        items[C_NAME].setData(ROLE_SORT, task.display_name.lower())
        items[C_NAME].setToolTip(f"{task.display_path}\n{task.url}")

        items[C_SIZE].setText(human_size(task.total_size))
        items[C_SIZE].setData(ROLE_SORT, task.total_size or 0)

        s = items[C_STATUS]
        s.setData(ROLE_STATE, st)
        s.setData(ROLE_PROGRESS, task.current_progress)
        if st == 'Downloading':
            text = f"{task.current_progress}%"
        elif st == 'Paused':
            text = f"{task.current_progress}% · Paused" if task.current_progress else "Paused"
        elif st == 'Completed':
            text = "Complete"
        elif st == 'Error' and task.retryable:
            text = "Waiting for network"
        else:
            text = st
        s.setText(text)
        s.setData(ROLE_RETRY, bool(st == 'Error' and task.retryable))
        s.setData(ROLE_SORT, {'Downloading': 0, 'Queued': 1, 'Paused': 2, 'Error': 3,
                              'Completed': 4}.get(st, 5) * 1000 - task.current_progress)
        color = {'Error': T['err'], 'Completed': T['ok']}.get(st, T['text'])
        if st == 'Error' and task.retryable:
            color = T['muted']
        s.setForeground(QColor(color))
        s.setToolTip(task.error if st == 'Error' and task.error else "")

        active = st == 'Downloading'
        items[C_LEFT].setText(human_time(task.eta) if active else '')
        items[C_LEFT].setData(ROLE_SORT, task.eta if active and task.eta is not None else 10 ** 9)
        items[C_RATE].setText(f"{human_size(task.speed)}/s" if active and task.speed else '')
        items[C_RATE].setData(ROLE_SORT, task.speed if active else 0)

        dt = QDateTime.fromSecsSinceEpoch(int(task.date_added))
        items[C_DATE].setText(dt.toString("MMM d, yyyy · h:mm AP"))
        for col in (C_SIZE, C_LEFT, C_RATE, C_DATE):
            items[col].setForeground(QColor(T['muted']))
        items[C_DATE].setData(ROLE_SORT, task.date_added)

    def refresh(self):
        """Update every row twice a second (cheaper and smoother than a signal per byte)."""
        self.table.setSortingEnabled(False)
        total_speed = 0
        active = 0
        for tid, items in list(self.rows.items()):
            task = self.mgr.tasks.get(tid)
            if not task:
                continue
            self._fill_row(task, items)
            if task.status == 'Downloading':
                total_speed += task.speed or 0
                active += 1
            prev = self.last_status.get(tid)
            if prev != task.status:
                self.last_status[tid] = task.status
                if prev == 'Downloading':
                    self._finished_notice(task)
                if task.status == 'Completed':
                    items[C_NAME].setIcon(file_icon(task.display_path))
        self.table.setSortingEnabled(True)
        speed = f" · {human_size(total_speed)}/s" if total_speed > 0 else ""
        self.speed_label.setText(f"↓ {active} downloading{speed}" if active else "")
        self._update_counts()
        if self.tray:
            self.tray.setToolTip(f"{APP_NAME}\n" + (f"{active} downloading{speed}" if active else "Idle"))
        self._apply_filter()
        self._update_actions()

    def _finished_notice(self, task):
        if not self.tray or not self.mgr.settings.get('notify_complete', True):
            return
        if task.status == 'Completed':
            self.tray.showMessage("Download complete", task.display_name, QSystemTrayIcon.Information, 4000)
        elif task.status == 'Error' and not task.retryable:
            self.tray.showMessage("Download failed", f"{task.display_name}\n{task.error[:120]}",
                                  QSystemTrayIcon.Warning, 6000)

    @staticmethod
    def _matches(task, mode, cat):
        return (mode == 'all'
                or (mode == 'cat' and task.category == cat)
                or (mode == 'downloading' and task.status in ('Downloading', 'Queued'))
                or (mode == 'unfinished' and task.status != 'Completed')
                or (mode == 'finished' and task.status == 'Completed')
                or (mode == 'failed' and task.status == 'Error' and not task.retryable))

    def _update_counts(self):
        tasks = list(self.mgr.tasks.values())
        for (mode, cat), it in self.nav.items():
            n = sum(1 for t in tasks if not t.awaiting and self._matches(t, mode, cat))
            it.setText(1, str(n) if n else "")

    def _paint_sidebar_icons(self):
        colors = {'failed': T['err'], 'finished': T['ok'], 'downloading': T['accent']}
        for (mode, cat), it in self.nav.items():
            it.setIcon(0, svg_icon(it.data(0, ROLE_SORT), colors.get(mode, T['muted'])))
            it.setForeground(1, QColor(T['faint']))
        for i in range(self.sidebar.topLevelItemCount()):
            it = self.sidebar.topLevelItem(i)
            if it.data(0, ROLE_STATE) == 'heading':
                it.setForeground(0, QColor(T['faint']))

    def _apply_filter(self):
        cur = self.sidebar.currentItem()
        mode, cat = (cur.data(0, ROLE_ID) or ('all', None)) if cur else ('all', None)
        query = self.search.text().strip().lower() if hasattr(self, 'search') else ''
        visible = 0
        for tid, items in self.rows.items():
            task = self.mgr.tasks.get(tid)
            if not task:
                continue
            show = self._matches(task, mode, cat) and (not query or query in task.display_name.lower())
            self.table.setRowHidden(items[0].row(), not show)
            visible += show
        if not self.rows:
            self.empty_hint.setText("No downloads yet\n\nClick Add URL, or download something in Chrome.")
        else:
            self.empty_hint.setText("Nothing matches your search." if query else "Nothing here yet.")
        self.empty_hint.setVisible(visible == 0)
        self.empty_hint.resize(self.table.viewport().size())

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.empty_hint.resize(self.table.viewport().size())

    # ---------------- Selection helpers ----------------
    def selected_tasks(self):
        ids = []
        for idx in self.table.selectionModel().selectedRows(C_NAME):
            tid = self.table.item(idx.row(), C_NAME).data(ROLE_ID)
            if tid in self.mgr.tasks:
                ids.append(self.mgr.tasks[tid])
        return ids

    def _update_actions(self):
        sel = self.selected_tasks()
        self.a_resume.setEnabled(any(t.status in ('Paused', 'Queued', 'Error') for t in sel))
        self.a_stop.setEnabled(any(t.status in ('Downloading', 'Queued') for t in sel))
        self.a_delete.setEnabled(bool(sel))
        self.a_stopall.setEnabled(any(t.status == 'Downloading' for t in self.mgr.tasks.values()))
        self.a_clean.setEnabled(any(t.status == 'Completed' for t in self.mgr.tasks.values()))

    # ---------------- Progress windows ----------------
    def open_progress(self, task, force=False):
        if not force and not self.mgr.settings.get('show_progress_window', True):
            return
        w = self.progress_windows.get(task.task_id)
        if w is None:
            w = ProgressWindow(task, self.mgr, lambda tid: self.progress_windows.pop(tid, None))
            self.progress_windows[task.task_id] = w
            # Cascade new windows a little so several downloads don't stack exactly
            n = len(self.progress_windows) - 1
            scr = QGuiApplication.primaryScreen().availableGeometry()
            w.adjustSize()
            w.move(scr.center().x() - w.width() // 2 + 28 * (n % 6),
                   scr.center().y() - w.height() // 2 + 28 * (n % 6))
        w.show()
        w.raise_()
        w.activateWindow()

    def show_progress_selected(self):
        for t in self.selected_tasks()[:5]:
            self.open_progress(t, force=True)

    # ---------------- Actions ----------------
    def add_url(self):
        self.show_window()
        dlg = AddUrlDialog(self)
        if run(dlg) == QDialog.Accepted:
            url, extra = dlg.values()
            self.mgr.log(f"[ADD URL] {url}")
            self.mgr.submit(url, extra, source='Add URL')

    def resume_selected(self):
        for t in self.selected_tasks():
            t.resume()
            self.open_progress(t)
        self.refresh()

    def stop_selected(self):
        for t in self.selected_tasks():
            t.pause()
        self.refresh()

    def ask_delete(self, tasks, title="Delete"):
        """Two choices, like IDM: remove only from the list, or also delete the file from disk.
        Returns 'list', 'file' or None (cancelled)."""
        box = QMessageBox(self)
        box.setWindowTitle(title)
        box.setIcon(QMessageBox.Question)
        if len(tasks) == 1:
            box.setText(f"What do you want to do with “{tasks[0].display_name}”?")
        else:
            box.setText(f"What do you want to do with these {len(tasks)} downloads?")
        box.setInformativeText("Remove from List keeps the file on your disk.\n"
                               "Delete File Too also deletes the downloaded file (and any partial data).")
        b_file = box.addButton("Delete File Too", QMessageBox.DestructiveRole)
        b_file.setStyleSheet(f"color: {T['err']}; font-weight: 600;")
        b_list = box.addButton("Remove from List", QMessageBox.AcceptRole)
        box.addButton(QMessageBox.Cancel)
        box.setDefaultButton(b_list)
        run(box)
        clicked = box.clickedButton()
        return 'file' if clicked is b_file else 'list' if clicked is b_list else None

    def _delete_tasks(self, tasks, choice):
        failed = []
        for t in tasks:
            failed += self.mgr.delete(t.task_id, delete_file=(choice == 'file'))
        if failed:
            QMessageBox.warning(self, "Delete", "These files could not be deleted (they may be open in "
                                "another program):\n\n" + "\n".join(failed[:10]))

    def delete_selected(self):
        tasks = self.selected_tasks()
        if tasks:
            choice = self.ask_delete(tasks)
            if choice:
                self._delete_tasks(tasks, choice)

    def delete_completed(self):
        done = [t for t in self.mgr.tasks.values() if t.status == 'Completed']
        if done:
            choice = self.ask_delete(done, "Delete Completed")
            if choice:
                self._delete_tasks(done, choice)

    def open_folder(self):
        sel = self.selected_tasks()
        if sel:
            t = sel[0]
            show_in_folder(t.display_path if os.path.exists(t.display_path) else os.path.dirname(t.display_path))
        else:
            os.makedirs(self.mgr.settings['save_dir'], exist_ok=True)
            open_path(self.mgr.settings['save_dir'])

    def show_options(self):
        if run(OptionsDialog(self.mgr, self)) == QDialog.Accepted:
            on = bool(self.mgr.settings.get('logging'))
            self.log_box.setVisible(on)
            self.a_log.blockSignals(True)
            self.a_log.setChecked(on)
            self.a_log.blockSignals(False)

    def set_logging(self, on):
        """Turn the activity log on/off: when off nothing is recorded and the panel is hidden."""
        self.mgr.save_settings({'logging': bool(on)})
        self.log_box.setVisible(bool(on))
        if not on:
            self.log_box.clear()
        else:
            self.mgr.log("[LOG] Activity log turned on")

    def _double_click(self, row, _col):
        tid = self.table.item(row, C_NAME).data(ROLE_ID)
        task = self.mgr.tasks.get(tid)
        if not task:
            return
        if task.status == 'Completed':
            if not open_path(task.output_path):
                QMessageBox.information(self, "Open", "The file was moved or deleted.")
        else:
            # Double-clicking an unfinished download shows its progress window (like IDM)
            if task.status in ('Paused', 'Error'):
                task.resume()
            self.open_progress(task, force=True)

    def _context_menu(self, pos):
        tasks = self.selected_tasks()
        if not tasks:
            return
        t = tasks[0]
        m = QMenu(self)
        if t.status == 'Completed':
            m.addAction("Open", lambda: open_path(t.output_path))
        else:
            m.addAction(self.a_progress)
        m.addAction(svg_icon('folder'), "Open folder",
                    lambda: show_in_folder(t.display_path if os.path.exists(t.display_path)
                                           else os.path.dirname(t.display_path)))
        m.addSeparator()
        if any(x.status in ('Paused', 'Queued', 'Error') for x in tasks):
            m.addAction(self.a_resume)
        if any(x.status in ('Downloading', 'Queued') for x in tasks):
            m.addAction(self.a_stop)
        m.addSeparator()
        m.addAction("Copy link", lambda: QGuiApplication.clipboard().setText(t.url))
        if t.error:
            m.addAction("Show error", lambda: QMessageBox.warning(self, "Download error", t.error))
        m.addSeparator()
        m.addAction(self.a_delete)
        run(m, self.table.viewport().mapToGlobal(pos))

    # ---------------- Manager events ----------------
    def _append_log(self, line):
        self.log_box.appendPlainText(line)

    def _busy(self, text):
        self.busy_label.setText(text)

    def _ask(self, pending):
        dlg = DownloadInfoDialog(pending, self.mgr, self._pending_done)
        self.open_dialogs.append(dlg)
        dlg.finished.connect(lambda _r, d=dlg: self.open_dialogs.remove(d) if d in self.open_dialogs else None)
        dlg.show()

    def _pending_done(self, pending, path, start):
        self.mgr.add_pending(pending, path, start=start)

    # ---------------- Window / tray ----------------
    def show_window(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def closeEvent(self, e):
        if not self.quitting and self.tray and self.mgr.settings.get('close_to_tray', True):
            e.ignore()
            self.save_layout()
            self.hide()
            if not self.tray_hint_shown:
                self.tray_hint_shown = True
                self.tray.showMessage(APP_NAME, "Still running here, so Chrome downloads keep working. "
                                      "Right-click the icon to exit.", QSystemTrayIcon.Information, 4000)
            return
        self.save_layout()
        self.mgr.shutdown()
        e.accept()
        QApplication.quit()

    def save_layout(self):
        self.mgr.save_settings({'column_widths': [self.table.columnWidth(c) for c in range(len(COLS))]})

    def quit_app(self):
        self.quitting = True
        self.close()


# ============================================================
# THEMES (light / dark). T always holds the colors of the active theme.
# ============================================================
THEMES = {
    'light': dict(bg='#f6f7f9', surface='#ffffff', alt='#fafbfc', text='#0f172a', muted='#5b6675',
                  faint='#8a94a3', border='#e3e7ec', border2='#cfd6de', hover='#f1f4f7', press='#e6ebf0',
                  sel='#def5f1', seltext='#042f2e', navsel='#e6f6f4', disabled='#a3acb8', icon='#334155',
                  track='#e2e8f0', ok='#15803d', err='#b91c1c', warn='#b45309', paused='#94a3b8',
                  accent=ACCENT, accent_hover='#0f766e', on_accent='#ffffff', readonly='#f6f7f9',
                  folder='#d9a520', focus='#0d9488'),
    'dark': dict(bg='#111315', surface='#181b1e', alt='#1b1e22', text='#e7eaee', muted='#a0a8b3',
                 faint='#6b7480', border='#262a2f', border2='#363c43', hover='#21252a', press='#2a2f35',
                 sel='#134e4a', seltext='#ffffff', navsel='#16302e', disabled='#5a626c', icon='#cdd4dc',
                 track='#2a3036', ok='#4ade80', err='#f87171', warn='#fbbf24', paused='#6b7480',
                 accent='#2dd4bf', accent_hover='#5eead4', on_accent='#042f2e', readonly='#15181b',
                 folder='#e0b13a', focus='#2dd4bf'),
}
T = dict(THEMES['light'])

UI_FONT = '"Segoe UI Variable Text", "Segoe UI", Inter, "Helvetica Neue", Arial, sans-serif'


def build_style():
    c = T
    return f"""
* {{ font-family: {UI_FONT}; }}
QMainWindow, QDialog {{ background: {c['bg']}; color: {c['text']}; }}
QLabel, QCheckBox, QRadioButton {{ color: {c['text']}; }}
QLabel#muted {{ color: {c['muted']}; }}
QLabel#title {{ font-size: 15px; font-weight: 600; }}
QLabel#hint {{ color: {c['faint']}; font-size: 13px; }}
QFrame#rule {{ color: {c['border']}; background: {c['border']}; max-height: 1px; border: 0; }}

QToolBar#main {{ background: {c['surface']}; border: 0; border-bottom: 1px solid {c['border']};
    padding: 8px 12px; spacing: 4px; }}
QToolBar#main QToolButton {{ color: {c['text']}; padding: 6px; border-radius: 6px; min-width: 22px;
    min-height: 22px; }}
QToolBar#main QToolButton:hover {{ background: {c['hover']}; }}
QToolBar#main QToolButton:pressed {{ background: {c['press']}; }}
QToolBar#main QToolButton:focus {{ outline: 0; border: 2px solid {c['focus']}; padding: 4px; }}
QToolBar#main QToolButton::menu-indicator {{ image: none; width: 0; }}
QToolBar::separator {{ background: {c['border']}; width: 1px; margin: 6px 8px; }}
QLineEdit#search {{ background: {c['bg']}; border: 1px solid {c['border']}; border-radius: 8px;
    padding: 5px 6px; }}
QLineEdit#search:focus {{ border-color: {c['focus']}; background: {c['surface']}; }}

QTreeWidget#nav {{ background: {c['bg']}; border: 0; border-right: 1px solid {c['border']}; padding: 10px 8px;
    outline: 0; color: {c['text']}; }}
QTreeWidget#nav::item {{ padding: 6px 6px; border: 0; }}
QTreeWidget#nav::item:hover {{ background: {c['hover']}; }}
QTreeWidget#nav::item:selected {{ background: {c['navsel']}; color: {c['seltext'] if c.get('mode') == 'dark' else c['accent_hover']}; }}
QTreeWidget#nav::item:disabled {{ padding-top: 14px; }}

QTableWidget {{ background: {c['surface']}; border: 0; outline: 0; color: {c['text']};
    selection-background-color: {c['sel']}; selection-color: {c['seltext']}; gridline-color: transparent; }}
QTableWidget::item {{ border-bottom: 1px solid {c['border']}; padding-left: 8px; }}
QTableWidget::item:hover {{ background: {c['hover']}; }}
QTableWidget::item:selected {{ background: {c['sel']}; color: {c['seltext']}; }}
QHeaderView::section {{ background: {c['surface']}; color: {c['muted']}; border: 0;
    border-bottom: 1px solid {c['border']}; padding: 8px 8px; font-weight: 600; font-size: 12px; }}
QHeaderView::section:hover {{ color: {c['text']}; }}
QTableCornerButton::section {{ background: {c['surface']}; border: 0; }}

QPlainTextEdit#log {{ background: #0d0f11; color: #9be3b0; border: 0; border-top: 1px solid {c['border']};
    font-family: Consolas, "Cascadia Mono", monospace; font-size: 9pt; padding: 6px; }}
QStatusBar {{ background: {c['surface']}; border-top: 1px solid {c['border']}; color: {c['muted']}; min-height: 26px; }}
QStatusBar::item {{ border: 0; }}
QStatusBar QLabel {{ padding: 0 10px; color: {c['muted']}; font-size: 12px; }}
QSplitter::handle {{ background: {c['border']}; }}

QGroupBox {{ font-weight: 600; border: 1px solid {c['border']}; border-radius: 10px; margin-top: 14px;
    padding: 14px 12px 10px 12px; background: {c['surface']}; color: {c['text']}; }}
QGroupBox::title {{ subcontrol-origin: margin; left: 12px; padding: 0 4px; color: {c['text']}; }}
QLineEdit {{ background: {c['surface']}; color: {c['text']}; border: 1px solid {c['border2']}; border-radius: 6px;
    padding: 6px 8px; min-height: 18px; selection-background-color: {c['accent']}; selection-color: {c['on_accent']}; }}
QLineEdit:focus {{ border-color: {c['focus']}; }}
QLineEdit[readOnly="true"] {{ background: {c['readonly']}; color: {c['muted']}; }}
QComboBox, QSpinBox {{ min-height: 26px; padding-left: 6px; }}
QPushButton {{ background: {c['surface']}; color: {c['text']}; border: 1px solid {c['border2']}; border-radius: 6px;
    padding: 7px 16px; min-height: 18px; }}
QPushButton:hover {{ background: {c['hover']}; }}
QPushButton:pressed {{ background: {c['press']}; }}
QPushButton:focus {{ border-color: {c['focus']}; }}
QPushButton#primary, QPushButton:default {{ background: {c['accent']}; color: {c['on_accent']};
    border-color: {c['accent']}; font-weight: 600; }}
QPushButton#primary:hover, QPushButton:default:hover {{ background: {c['accent_hover']};
    border-color: {c['accent_hover']}; }}
QPushButton#danger {{ color: {c['err']}; }}
QToolBar#main QPushButton#primary {{ padding: 6px 14px; }}
QProgressBar {{ background: {c['track']}; border: 0; border-radius: 4px; }}
QProgressBar::chunk {{ background: {c['accent']}; border-radius: 4px; }}
QProgressBar[done="true"]::chunk {{ background: {c['ok']}; }}
QMenu {{ background: {c['surface']}; color: {c['text']}; border: 1px solid {c['border2']}; border-radius: 8px;
    padding: 4px; }}
QMenu::item {{ padding: 7px 24px 7px 28px; border-radius: 5px; }}
QMenu::item:selected {{ background: {c['hover']}; color: {c['text']}; }}
QMenu::item:disabled {{ color: {c['disabled']}; }}
QMenu::separator {{ height: 1px; background: {c['border']}; margin: 4px 6px; }}
QToolTip {{ background: {c['surface']}; color: {c['text']}; border: 1px solid {c['border2']}; padding: 5px 7px;
    border-radius: 6px; }}
QScrollBar:vertical {{ background: transparent; width: 11px; margin: 0; }}
QScrollBar::handle:vertical {{ background: {c['border2']}; border-radius: 4px; min-height: 30px; margin: 2px; }}
QScrollBar:horizontal {{ background: transparent; height: 11px; margin: 0; }}
QScrollBar::handle:horizontal {{ background: {c['border2']}; border-radius: 4px; min-width: 30px; margin: 2px; }}
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{ background: none; border: 0; }}
"""


def build_palette():
    """A complete palette, so Windows' own light/dark setting can't leave white-on-white text."""
    c = T
    pal = QPalette()
    roles = {
        QPalette.Window: c['bg'], QPalette.WindowText: c['text'], QPalette.Base: c['surface'],
        QPalette.AlternateBase: c['alt'], QPalette.Text: c['text'], QPalette.Button: c['surface'],
        QPalette.ButtonText: c['text'], QPalette.BrightText: '#ffffff', QPalette.ToolTipBase: c['surface'],
        QPalette.ToolTipText: c['text'], QPalette.Highlight: c['sel'], QPalette.HighlightedText: c['seltext'],
        QPalette.PlaceholderText: c['faint'], QPalette.Link: c['accent'], QPalette.Light: c['surface'],
        QPalette.Midlight: c['hover'], QPalette.Mid: c['border2'], QPalette.Dark: c['paused'],
        QPalette.Shadow: '#000000',
    }
    for role, col in roles.items():
        pal.setColor(QPalette.All, role, QColor(col))
    for role in (QPalette.WindowText, QPalette.Text, QPalette.ButtonText):
        pal.setColor(QPalette.Disabled, role, QColor(c['disabled']))
    return pal


def system_is_dark():
    try:
        return QGuiApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark
    except AttributeError:                      # Qt older than 6.5
        return False


def apply_theme(choice, window=None):
    """choice: 'system', 'light' or 'dark'. Also switches the Windows title bar color."""
    app = QApplication.instance()
    hints = QGuiApplication.styleHints()
    try:
        hints.setColorScheme({'light': Qt.ColorScheme.Light, 'dark': Qt.ColorScheme.Dark}
                             .get(choice, Qt.ColorScheme.Unknown))
    except AttributeError:                      # Qt older than 6.8
        pass
    mode = choice if choice in ('light', 'dark') else ('dark' if system_is_dark() else 'light')
    T.clear()
    T.update(THEMES[mode])
    T['mode'] = mode
    app.setPalette(build_palette())
    app.setStyleSheet(build_style())
    if window is not None:
        window.theme_changed()


def main():
    if sys.platform.startswith('win'):
        # Lets Windows show our icon on the taskbar instead of the Python one
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("MyDownloader.App")
        except Exception:
            pass
    enable_high_dpi()
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setStyle("Fusion")
    app.setWindowIcon(app_icon())
    app.setQuitOnLastWindowClosed(False)          # keep running in the tray

    mgr = DownloadManager()
    apply_theme(mgr.settings.get('theme', 'system'))
    win = MainWindow(mgr)
    # Follow Windows when it switches between light and dark (theme = "System default")
    try:
        QGuiApplication.styleHints().colorSchemeChanged.connect(
            lambda *_: mgr.settings.get('theme', 'system') == 'system' and apply_theme('system', win))
    except AttributeError:
        pass
    mgr.start_extension_server()
    mgr.start_watchdog()
    win._update_status_label()
    if not mgr.server_ok:
        QMessageBox.warning(win, APP_NAME, f"Another copy of {APP_NAME} seems to be running "
                            f"(port {EXTENSION_PORT} is busy).\nThe Chrome extension will talk to that one.")
    win.show()
    sys.exit(run(app))


if __name__ == "__main__":
    main()
