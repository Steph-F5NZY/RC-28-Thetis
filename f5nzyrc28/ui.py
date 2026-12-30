# Copyright (C) 2026 Steph Collas (F5NZY)
# SPDX-License-Identifier: GPL-3.0-only
# Additional terms under GPLv3 section 7: see NOTICE.txt
"""Fenêtre et menu de RC-28 pour Thetis."""
import os
import sys

from PySide6.QtCore import QEvent, QLocale, QObject, QPoint, QPointF, QSettings, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QPainter, QPalette, QPen
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QScrollArea,
                               QFormLayout, QGroupBox, QHBoxLayout, QLabel, QLineEdit,
                               QPushButton, QRadioButton, QGridLayout, QSlider, QSpinBox, QVBoxLayout, QWidget)

from . import __version__
from . import winshell
from .control import ACTIONS, COUNTS_PER_TURN, DEFAULTS, LED_ACTIONS, SENSITIVITY, TS_LIST, Controller
from .hidwin import RC28Device
from .i18n import LANGUAGES, default_language, language, set_language, tr

# Les champs numériques et les listes gardent le style « Fusion » : leurs flèches restent visibles.
QSS = """
QPushButton#gear{background:transparent;border:0;color:#9a9386;font-size:18px;padding:0}
QPushButton#gear:hover{color:#e8e2d5}
QLabel#key{border:1px solid #3a3530;border-radius:8px;padding:6px}
QPushButton#tx{background:transparent;border:1px solid #3a3530;border-radius:8px;padding:10px}
QPushButton#tx[lit="true"]{border-color:#ff6b6b}
QSlider::groove:horizontal{height:4px;background:#3a3530;border-radius:2px}
QSlider::sub-page:horizontal{background:#ff9d2e;border-radius:2px}
QSlider::handle:horizontal{width:14px;margin:-6px 0;border-radius:7px;background:#e8e2d5}
"""
GREEN, GREY, RED, ORANGE = "#6fdc8c", "#9a9386", "#ff6b6b", "#ff9d2e"


def set_theme(app):
    app.setStyle("Fusion")
    pal = app.palette()
    for role, colour in (("Window", "#151312"), ("WindowText", "#e8e2d5"), ("Base", "#0c0b0a"),
                         ("Text", "#e8e2d5"), ("Button", "#332e2a"), ("ButtonText", "#e8e2d5"),
                         ("Highlight", ORANGE), ("HighlightedText", "#111111")):
        pal.setColor(getattr(QPalette.ColorRole, role), QColor(colour))
    app.setPalette(pal)
    app.setStyleSheet(QSS)


def fmt(f, hz=False):
    if f is None:
        return "—.———.——"
    if hz:
        return "%d.%03d.%03d" % (f // 1_000_000, f // 1000 % 1000, f % 1000)
    return "%d.%03d.%02d" % (f // 1_000_000, f // 1000 % 1000, f % 1000 // 10)


def step_text(hz):
    return "%d kHz" % (hz // 1000) if hz >= 1000 else "%d Hz" % hz


def nearest_step(hz, used):
    """Le pas coché le plus proche de hz."""
    return min(sorted(used), key=lambda h: abs(h - hz))


def load(ctl, s):
    set_language(s.value("lang", "", str) or default_language(QLocale.system().name()))
    ctl.host = s.value("host", "127.0.0.1", str)
    ctl.port = s.value("port", 13013, int)
    ctl.sens = max(0, min(len(SENSITIVITY) - 1, s.value("sens", 0, int)))
    auto = s.value("auto_ts", "high", str)
    ctl.auto_ts = auto if auto in ("off", "low", "high") else "high"
    saved = s.value("ts_used", "", str).split(",")
    ctl.ts_used = {h for h in TS_LIST if str(h) in saved} or set(TS_LIST)
    ts = s.value("ts", 1000, int)
    ctl.ts = nearest_step(ts, ctl.ts_used)
    ctl.tx_toggle = s.value("tx_toggle", False, bool)
    ctl.invert = s.value("invert", False, bool)
    known = dict(ACTIONS)
    for key, default in DEFAULTS.items():
        value = s.value(key, default, str)
        ctl.keys[key] = value if value in known else default
        ctl.led[key] = s.value("led_" + key, key.endswith("_long"), bool)


class PortBox(QSpinBox):
    """Port CAT : saisie au clavier seulement (ni flèches, ni molette)."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.setButtonSymbols(QSpinBox.ButtonSymbols.NoButtons)

    def stepBy(self, steps):
        pass


SHORT = {"none": "—", "ts": "TS", "vfo": "A/B", "swap": "A↔B", "equal": "A=B", "anf": "NOTCH",
         "tsup": "TS +", "tsdown": "TS −", "bandup": "Bande +", "banddown": "Bande −",
         "zerobeat": "0 Beat", "filtnarrow": "Filtre −", "filtwide": "Filtre +", "rit": "RIT",
         "ritzero": "RIT 0", "lock": "Verrou"}


class Knob(QWidget):
    """Le VFO dessiné : il tourne avec celui du RC-28."""

    def __init__(self):
        super().__init__()
        self.angle = 0.0
        self.setFixedSize(136, 136)

    def spin(self, counts):
        self.angle = (self.angle + counts * 360 / COUNTS_PER_TURN) % 360
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.translate(68, 68)
        p.setPen(QPen(QColor("#4a433c"), 1))
        for _ in range(96):                     # la couronne graduée, fixe
            p.drawLine(QPointF(0, -61), QPointF(0, -66))
            p.rotate(360 / 96)
        p.setPen(QPen(QColor("#5a524b"), 1))
        p.setBrush(QColor("#1b1917"))
        p.drawEllipse(QPointF(0, 0), 56, 56)
        p.setPen(QPen(QColor("#2a2623"), 1))
        p.drawEllipse(QPointF(0, 0), 47, 47)
        p.rotate(self.angle)
        p.setPen(QPen(QColor("#8a8176"), 1))
        p.setBrush(QColor("#100e0d"))
        p.drawEllipse(QPointF(0, -37), 8, 8)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(ORANGE))
        p.drawEllipse(QPointF(0, -37), 1.8, 1.8)
        p.end()


class KeyLamp(QLabel):
    """Touche F-1 / F-2 à l'écran : témoin orange quand la première fonction est active."""

    def __init__(self, name):
        super().__init__(alignment=Qt.AlignmentFlag.AlignCenter, objectName="key")
        self.name, self.lit = name, False
        self.setTextFormat(Qt.TextFormat.RichText)

    def show_key(self, lit, text):
        self.lit = lit
        self.setText('<span style="color:%s">●</span> %s<br><span style="font-size:11px;color:%s">%s</span>'
                     % (ORANGE if lit else "#3a3530", self.name, GREY, text))


class TxButton(QPushButton):
    """TRANSMIT à l'écran : témoin rouge en émission, au clic comme au RC-28."""

    def __init__(self, ctl):
        super().__init__(objectName="tx")
        self.ctl, self.lit, self.holding = ctl, False, False
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)          # pas d'émission au clavier
        row = QHBoxLayout(self)
        self.label = QLabel(alignment=Qt.AlignmentFlag.AlignCenter)
        self.label.setTextFormat(Qt.TextFormat.RichText)
        self.label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        row.addWidget(self.label)
        row.setContentsMargins(0, 0, 0, 0)
        self.setMinimumHeight(40)
        self.pressed.connect(self.down_)
        self.released.connect(self.up_)
        self.show_tx(False)

    def down_(self):
        c = self.ctl
        if c.tuning:                      # un clic pendant TUNE l'arrête
            c.stop_tx()
        elif c.tx_toggle:
            c.set_tx(not c.tx)
        else:
            self.holding = True
            c.set_tx(True)

    def up_(self):
        if self.holding:
            self.holding = False
            self.ctl.set_tx(False)

    def show_tx(self, lit):
        self.lit = lit
        self.label.setText('<span style="color:%s">●</span> TRANSMIT' % (RED if lit else "#3a3530"))
        if self.property("lit") != lit:
            self.setProperty("lit", lit)
            self.style().unpolish(self)
            self.style().polish(self)


class Bridge(QObject):
    report = Signal(bytes)
    state = Signal(bool)


class Options(QDialog):
    def __init__(self, ctl, settings, parent=None):
        super().__init__(parent)
        self.ctl, self.settings = ctl, settings
        self.setWindowTitle("Options")
        outer = QVBoxLayout(self)          # réglages défilants, OK / Annuler toujours visibles
        body = QWidget()
        v = QVBoxLayout(body)
        v.setContentsMargins(0, 0, 0, 0)
        box = QGroupBox("Dial Sensitivity")
        row = QHBoxLayout(box)
        self.sens = QSlider(Qt.Orientation.Horizontal, minimum=0, maximum=len(SENSITIVITY) - 1,
                            value=ctl.sens, pageStep=1)
        self.sens.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.sens.setTickInterval(1)
        row.addWidget(QLabel("Low"))
        row.addWidget(self.sens)
        row.addWidget(QLabel("High"))
        v.addWidget(box)

        box = QGroupBox("Auto TS")
        row = QHBoxLayout(box)
        self.auto = {}
        for code, text in (("off", "OFF"), ("low", "ON ( Low )"), ("high", "ON ( High )")):
            self.auto[code] = QRadioButton(text, checked=ctl.auto_ts == code)
            row.addWidget(self.auto[code])
        v.addWidget(box)

        box = QGroupBox("Function Button")
        column = QVBoxLayout(box)
        self.keys, self.led = {}, {}
        for key, name in (("f1", "F-1"), ("f2", "F-2")):
            group = QGroupBox(name)
            grid = QGridLayout(group)
            grid.addWidget(QLabel("LED"), 0, 2, Qt.AlignmentFlag.AlignCenter)
            for row_, (suffix, label) in enumerate((("_short", "Push"), ("_long", "Hold down")), 1):
                combo = QComboBox(minimumWidth=230, maxVisibleItems=12)
                for code, text in ACTIONS:
                    combo.addItem(tr(text), code)
                combo.setCurrentIndex(combo.findData(ctl.keys[key + suffix]))
                led = QCheckBox(checked=ctl.led[key + suffix])
                led.setEnabled(ctl.keys[key + suffix] in LED_ACTIONS)
                combo.currentIndexChanged.connect(
                    lambda _, c=combo, box_=led: box_.setEnabled(c.currentData() in LED_ACTIONS))
                self.keys[key + suffix], self.led[key + suffix] = combo, led
                grid.addWidget(QLabel(label), row_, 0)
                grid.addWidget(combo, row_, 1)
                grid.addWidget(led, row_, 2, Qt.AlignmentFlag.AlignCenter)
            column.addWidget(group)
        v.addWidget(box)

        box = QGroupBox("TRANSMIT Button")
        row = QHBoxLayout(box)
        self.toggle = QRadioButton("Push to toggle", checked=ctl.tx_toggle)
        self.hold_tx = QRadioButton("Hold down to transmit", checked=not ctl.tx_toggle)
        row.addWidget(self.toggle)
        row.addWidget(self.hold_tx)
        v.addWidget(box)

        box = QGroupBox("VFO")
        form = QFormLayout(box)
        self.ts = QComboBox()
        form.addRow(tr("Pas de TS Fonction"), self.ts)
        grid = QGridLayout()
        self.used = {}
        for i, hz in enumerate(TS_LIST):
            self.used[hz] = QCheckBox(step_text(hz), checked=hz in ctl.ts_used)
            grid.addWidget(self.used[hz], i // 5, i % 5)
        form.addRow(QLabel(tr("Pas à utiliser")))
        form.addRow(grid)
        self.fill_steps(ctl.ts)
        for box_ in self.used.values():
            box_.toggled.connect(self.steps_changed)
        self.invert = QCheckBox(tr("Inverser le sens du VFO"), checked=ctl.invert)
        form.addRow(self.invert)
        v.addWidget(box)

        box = QGroupBox("Thetis")
        form = QFormLayout(box)
        self.host = QLineEdit(ctl.host)
        self.port = PortBox(minimum=1, maximum=65535, value=ctl.port)
        form.addRow(tr("Adresse"), self.host)
        form.addRow(tr("Port CAT TCP"), self.port)
        v.addWidget(box)

        box = QGroupBox(tr("Fenêtre"))
        form = QFormLayout(box)
        self.on_top = QCheckBox(tr("Toujours au premier plan"), checked=settings.value("on_top", False, bool))
        form.addRow(self.on_top)
        v.addWidget(box)

        box = QGroupBox("Langue / Language")
        row = QHBoxLayout(box)
        self.lang = QComboBox()
        for code, text in LANGUAGES:
            self.lang.addItem(text, code)
        self.lang.setCurrentIndex(self.lang.findData(language()))
        row.addWidget(self.lang)
        v.addWidget(box)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(tr("Annuler"))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        scroll = QScrollArea(widgetResizable=True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setWidget(body)
        outer.addWidget(scroll)
        outer.addWidget(buttons)
        size, screen = body.sizeHint(), QApplication.primaryScreen().availableGeometry()
        margins = outer.contentsMargins()
        height = size.height() + buttons.sizeHint().height() + margins.top() + margins.bottom() + outer.spacing() + 4
        width = size.width() + margins.left() + margins.right() + scroll.verticalScrollBar().sizeHint().width()
        self.resize(width, min(height, screen.height() - 60))

    def used_steps(self):
        return [hz for hz, box in self.used.items() if box.isChecked()]

    def fill_steps(self, wanted):
        """La liste ne propose que les pas cochés."""
        used = self.used_steps()
        self.ts.clear()
        for hz in used:
            self.ts.addItem(step_text(hz), hz)
        self.ts.setCurrentIndex(self.ts.findData(nearest_step(wanted, used)))

    def steps_changed(self):
        if not self.used_steps():          # au moins un pas reste coché
            self.sender().setChecked(True)
            return
        self.fill_steps(self.ts.currentData())

    def accept(self):
        s, c = self.settings, self.ctl
        for key, combo in self.keys.items():
            c.keys[key] = combo.currentData()
            c.led[key] = self.led[key].isChecked()
            s.setValue(key, c.keys[key])
            s.setValue("led_" + key, c.led[key])
        c.sens = self.sens.value()
        c.auto_ts = next(code for code, b in self.auto.items() if b.isChecked())
        c.ts, c.invert = self.ts.currentData(), self.invert.isChecked()
        c.ts_used = set(self.used_steps())
        s.setValue("ts_used", ",".join(map(str, self.used_steps())))
        if c.tx_toggle != self.toggle.isChecked():
            c.stop_tx()
            c.tx_toggle = self.toggle.isChecked()
        for name, value in (("sens", c.sens), ("auto_ts", c.auto_ts), ("ts", c.ts),
                            ("invert", c.invert), ("tx_toggle", c.tx_toggle)):
            s.setValue(name, value)
        s.setValue("on_top", self.on_top.isChecked())
        set_language(self.lang.currentData())
        s.setValue("lang", language())
        host, port = self.host.text().strip() or "127.0.0.1", self.port.value()
        s.setValue("host", host)
        s.setValue("port", port)
        if (host, port) != (c.host, c.port):
            c.reconnect(host, port)
        super().accept()


class Window(QWidget):
    def __init__(self, ctl, settings):
        super().__init__()
        self.ctl, self.settings = ctl, settings
        load(ctl, settings)
        v = QVBoxLayout(self)
        v.setContentsMargins(10, 4, 10, 10)
        top = QHBoxLayout()
        top.addStretch()
        self.gear = QPushButton("⚙", objectName="gear", toolTip="Options")
        self.gear.setFixedSize(26, 26)
        self.gear.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.gear.clicked.connect(self.open_options)
        top.addWidget(self.gear)
        v.addLayout(top)
        self.freq = QLabel(alignment=Qt.AlignmentFlag.AlignCenter)
        self.info = QLabel(alignment=Qt.AlignmentFlag.AlignCenter)
        self.info.setTextFormat(Qt.TextFormat.RichText)
        self.rc28_lbl = QLabel(alignment=Qt.AlignmentFlag.AlignCenter)
        self.knob = Knob()
        ctl.spun.connect(self.knob.spin)
        for w in (self.freq, self.info):
            v.addWidget(w)
        v.addSpacing(8)
        v.addWidget(self.knob, alignment=Qt.AlignmentFlag.AlignCenter)
        v.addSpacing(4)
        v.addWidget(self.rc28_lbl)
        keys = QHBoxLayout()
        keys.setSpacing(10)
        self.lamps = {"f1": KeyLamp("F-1"), "f2": KeyLamp("F-2")}
        for lamp in self.lamps.values():
            keys.addWidget(lamp, 1)
        v.addLayout(keys)
        v.addSpacing(4)
        self.tx_button = TxButton(ctl)
        v.addWidget(self.tx_button)
        self.setMinimumWidth(320)
        self.apply_on_top()
        pos = settings.value("pos")
        if isinstance(pos, QPoint) and any(sc.availableGeometry().contains(pos + QPoint(40, 10))
                                           for sc in QApplication.screens()):
            self.move(pos)
        ctl.changed.connect(self.show_state)
        self.show_state()

    def apply_on_top(self):
        on = self.settings.value("on_top", False, bool)
        if on != bool(self.windowFlags() & Qt.WindowType.WindowStaysOnTopHint):
            shown = self.isVisible()
            self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, on)
            if shown:
                self.show()
                mark_window(self)

    def open_options(self):
        dlg = Options(self.ctl, self.settings, self)
        if dlg.exec():
            self.apply_on_top()
            self.ctl.refresh()

    def remember(self):
        self.settings.setValue("pos", self.pos())
        self.settings.setValue("ts", self.ctl.ts)

    def changeEvent(self, event):
        # fenêtre quittée pendant un appui maintenu : le relâchement peut se perdre
        if event.type() == QEvent.Type.ActivationChange and not self.isActiveWindow():
            button = getattr(self, "tx_button", None)
            if button is not None:
                button.up_()
        super().changeEvent(event)

    def closeEvent(self, event):
        self.remember()
        super().closeEvent(event)

    def show_state(self):
        c = self.ctl
        self.setWindowTitle("%s v%s" % (tr("RC-28 pour Thetis"), __version__))
        self.freq.setText(fmt(c.freq[c.vfo], c.step == 1))
        self.freq.setStyleSheet("font-size:34px;font-weight:bold;color:%s" % ORANGE)
        tx = ' &nbsp;<span style="color:%s">● TX</span>' % RED if c.tx or c.tuning else ""
        self.info.setText(tr("VFO %s · pas %s%s") % (c.vfo, step_text(c.step), tx))
        self.rc28_lbl.setText(tr("● RC-28 %s") % tr("connecté" if c.rc28 else "absent"))
        self.rc28_lbl.setStyleSheet("color:%s" % (GREEN if c.rc28 else GREY))
        self.tx_button.show_tx(c.tx or c.tuning)
        names = dict(ACTIONS)
        for key, lamp in self.lamps.items():
            short, long_ = (tr(SHORT.get(c.keys[key + k], names[c.keys[key + k]])) for k in ("_short", "_long"))
            lamp.show_key(c.active(c.keys[key + "_short"]), "%s · %s" % (short, long_))


def build(settings):
    ctl = Controller()
    win = Window(ctl, settings)
    return ctl, win


def own_identity():
    """Pour que Windows ne range pas la fenêtre avec Python dans la barre des tâches."""
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(winshell.APP_ID)


def app_icon():
    return QIcon(os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), "rc28.ico"))


def mark_window(win):
    """Sous Windows : l'épinglage doit relancer RC-28_Thetis.exe, avec son icône."""
    if sys.platform == "win32":
        try:
            winshell.mark_window(int(win.winId()), os.path.dirname(os.path.abspath(sys.argv[0])))
        except Exception:
            pass                       # l'application marche sans cela


def main():
    if sys.argv[1:2] == ["--raccourcis"]:          # appelé par l'installeur
        winshell.mark_shortcuts(sys.argv[2:])
        return
    own_identity()
    app = QApplication(sys.argv)
    app.setWindowIcon(app_icon())
    set_theme(app)
    # clé des réglages inchangée depuis les versions précédentes
    ctl, win = build(QSettings("F5NZY", "F5NZY RC28"))
    bridge = Bridge()
    bridge.report.connect(ctl.report)
    bridge.state.connect(ctl.set_rc28)
    dev = RC28Device(bridge.report.emit, bridge.state.emit)
    ctl.on_leds = dev.set_leds

    def quit_():
        win.remember()
        ctl.stop_tx()
        ctl.sock.waitForBytesWritten(300)
        ctl.on_leds = lambda mask: None
        dev.stop()
        dev.join(1.5)

    app.aboutToQuit.connect(quit_)
    dev.start()
    ctl.start()
    mark_window(win)
    win.show()
    sys.exit(app.exec())
