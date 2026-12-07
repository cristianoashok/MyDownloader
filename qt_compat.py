"""Qt compatibility layer.

The normal build uses PySide6 (Qt 6, Windows 10/11, 64-bit).
The legacy build uses PySide2 (Qt 5.15), the last Qt that runs on Windows 7 and
has 32-bit wheels (for Python 3.8). Everything else imports Qt from here.
"""
try:
    from PySide6 import QtCore, QtGui, QtSvg, QtWidgets
    from PySide6.QtGui import QAction
    QT6 = True
except ImportError:                                   # Windows 7 / 32-bit build
    from PySide2 import QtCore, QtGui, QtSvg, QtWidgets
    from PySide2.QtWidgets import QAction
    QT6 = False

LEGACY = not QT6     # True on the Windows 7 / 32-bit build


def run(obj, *args):
    """Run a dialog, menu or application event loop: exec() on Qt 6, exec_() on Qt 5."""
    fn = getattr(obj, 'exec', None) or getattr(obj, 'exec_')
    return fn(*args)


def enable_high_dpi():
    """Call before creating the QApplication."""
    Qt = QtCore.Qt
    if not QT6:
        # Qt 5 needs these switched on; Qt 6 always does it
        QtWidgets.QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
        QtWidgets.QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    if hasattr(Qt, 'HighDpiScaleFactorRoundingPolicy'):
        QtGui.QGuiApplication.setHighDpiScaleFactorRoundingPolicy(
            Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
