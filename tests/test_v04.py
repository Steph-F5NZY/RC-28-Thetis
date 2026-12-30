# Copyright (C) 2026 Steph Collas (F5NZY)
# SPDX-License-Identifier: GPL-3.0-only
# Additional terms under GPLv3 section 7: see NOTICE.txt
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication
from f5nzyrc28 import control as C
from f5nzyrc28.ui import Options, build, set_theme

app = QApplication.instance() or QApplication([])
OUT = os.environ.get("RC28_SHOTS") or tempfile.mkdtemp()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Fake(C.Controller):
    """Contrôleur avec une fausse liaison : on note ce qui part vers Thetis."""
    connected = True

    def __init__(self):
        self.now, self.out = 0.0, []
        super().__init__(clock=lambda: self.now)
        self.freq = {"A": 14_025_000, "B": 7_010_000}

    def send(self, t):
        self.out.append(t)


def turn(c, counts):
    for _ in range(counts // 10):
        c.now += 1
        c.turn(10)


def test_sensitivity_and_steps():
    for sens, steps in enumerate(C.SENSITIVITY):
        c = Fake(); c.sens = sens; turn(c, 670)
        assert abs(c.freq["A"] - 14_025_000 - steps * 10) <= 10
    c = Fake(); c.action("ts"); assert c.step == 1000; turn(c, 140)
    assert c.freq["A"] == 14_035_000
    c.action("onehz"); assert c.step == 1
    c.action("tsup"); assert c.step == 5000


def test_toggles_modes_and_leds():
    c = Fake(); c.action("split"); c._answer("ZZSP", b"0")
    assert c.out[-1] == "ZZSP1;" and c.active("split") and not c.leds() & 2
    for name, reply, sent in (("ssb", ("ZZMD", b"01"), "ZZMD00;"), ("cw", ("ZZMD", b"01"), "ZZMD04;"),
                              ("agc", ("ZZGT", b"4"), "ZZGT3;"), ("att", ("ZZRX", b"30"), "ZZRX00;"),
                              ("ant", ("ZZOA", b"3"), "ZZOA1;"), ("filter", ("ZZFI", b"09"), "ZZFI00;"),
                              ("filtnarrow", ("ZZFI", b"09"), "ZZFI09;")):
        c.action(name); c._answer(*reply); assert c.out[-1] == sent, (name, c.out[-1])


def test_transmit_modes_and_tune():
    press, rest = bytes([1, 0, 0, 0, 0, 6]), bytes([1, 0, 0, 0, 0, 7])
    c = Fake(); c.report(press); c.report(rest); assert not c.tx
    c.tx_toggle = True; c.report(press); c.report(rest); assert c.tx
    c.report(press); assert not c.tx
    c.action("tune"); c._answer("ZZTU", b"0"); assert c.tuning and c.tx_guard.isActive()
    c.set_rc28(False); assert not c.tuning and c.out[-1] == "ZZTU0;"


def test_ui():
    set_theme(app)
    s = QSettings(os.path.join(tempfile.mkdtemp(), "t.ini"), QSettings.Format.IniFormat)
    s.setValue("lang", "fr")
    ctl, win = build(s)
    d = Options(ctl, s, win)
    d.sens.setValue(3); d.toggle.setChecked(True); d.accept()
    assert ctl.sens == 3 and ctl.tx_toggle
    s.clear(); ctl, win = build(s)
    Options(ctl, s, win).grab().save(OUT + "/options.png")


def test_auto_ts_like_icom():
    for ts, auto, factor in ((1000, "high", 5), (5000, "high", 2), (9000, "low", 2), (1000, "off", 1)):
        c = Fake(); c.ts, c.ts_on, c.auto_ts = ts, True, auto
        c.now = 1.0
        for _ in range(7):
            c.turn(10)          # 70 impulsions d'un coup : rotation rapide
        fast = 6 * 10 + 10 * factor     # le 7e paquet dépasse le seuil
        assert c.freq["A"] == (14_025_000 // ts) * ts + int(fast / 13.4) * ts, (ts, auto)


def test_window_knob_and_lamps():
    set_theme(app)
    s = QSettings(os.path.join(tempfile.mkdtemp(), "t.ini"), QSettings.Format.IniFormat)
    s.setValue("lang", "fr")
    ctl, win = build(s)
    ctl.report(bytes([1, 67, 0, 1, 0, 7]))
    assert round(win.knob.angle) == 36
    ctl.report(bytes([1, 67, 0, 2, 0, 7]))
    assert round(win.knob.angle) % 360 == 0
    assert not win.lamps["f1"].lit
    ctl.action("ts")
    assert win.lamps["f1"].lit and not win.lamps["f2"].lit
    ctl.action("vfo")
    assert win.lamps["f2"].lit
    ctl.rc28, ctl.freq = True, {"A": 14_025_000, "B": 14_030_000}
    ctl.report(bytes([1, 80, 0, 1, 0, 7]))
    ctl.vfo, ctl.freq["A"] = "A", 14_025_000
    ctl.refresh()
    win.grab().save(OUT + "/window.png")


def test_window_icon():
    from f5nzyrc28.ui import app_icon
    old = sys.argv[0]
    sys.argv[0] = os.path.join(ROOT, "f5nzyrc28.pyw")
    try:
        assert not app_icon().pixmap(32, 32).isNull()
    finally:
        sys.argv[0] = old


def test_v09_steps_used():
    assert C.TS_LIST == (1, 10, 50, 100, 500, 1000, 5000, 9000, 10000)
    c = Fake(); c.ts_used = {10, 50, 1000}
    seen = []
    for _ in range(4):
        c.action("tsup"); seen.append(c.ts)
    assert seen == [10, 50, 1000, 10]
    c.action("tsdown"); assert c.ts == 1000
    c.ts_used = {1}; c.action("tsup"); assert c.step == 1
    for _ in range(7):
        c.turn(10)                       # rotation rapide : pas d'accélération à 1 Hz
    assert c.freq["A"] == 14_025_000 + int(70 / 13.4)


def test_v09_options():
    set_theme(app)
    s = QSettings(os.path.join(tempfile.mkdtemp(), "t.ini"), QSettings.Format.IniFormat)
    s.setValue("lang", "fr")
    ctl, win = build(s)
    assert ctl.ts_used == set(C.TS_LIST)
    d = Options(ctl, s, win)
    d.used[1000].setChecked(False)
    assert d.ts.findData(1000) < 0 and d.ts.currentData() == 500
    for hz in C.TS_LIST:
        d.used[hz].setChecked(False)
    assert d.used_steps() == [10000]     # le dernier reste coché
    d.used[1].setChecked(True); d.accept()
    assert ctl.ts_used == {1, 10000} and ctl.ts == 10000
    ctl2, _ = build(s)
    assert ctl2.ts_used == {1, 10000} and ctl2.ts == 10000
    ctl.freq["A"], ctl.ts, ctl.ts_on = 14_025_003, 1, True
    ctl.refresh()
    assert win.freq.text() == "14.025.003"
    Options(ctl, s, win).grab().save(OUT + "/options9.png")


def test_v09_names_and_window_properties():
    from f5nzyrc28 import winshell
    names = dict(C.ACTIONS)
    assert names["ts"] == "TS Fonction" and not any("F5NZY" in n for n in names.values())
    props = winshell.properties("dossier")
    assert [p for p, _ in props] == [2, 4, 3, 5] and props[-1][1] == "F5NZY.RC28"


def test_v10_transmit_button():
    set_theme(app)
    s = QSettings(os.path.join(tempfile.mkdtemp(), "t.ini"), QSettings.Format.IniFormat)
    s.setValue("lang", "fr")
    ctl, win = build(s)
    assert win.windowTitle() == "RC-28 pour Thetis v0.15"
    b, sent = win.tx_button, []
    ctl.send = sent.append
    b.down_(); assert not ctl.tx and not b.lit          # Thetis absent : rien ne part
    original = type(ctl).connected
    type(ctl).connected = property(lambda self: True)
    ctl.tx_toggle = False
    b.pressed.emit(); assert ctl.tx and b.lit and sent[-1] == "ZZTX1;" and ctl.tx_guard.isActive()
    b.released.emit(); assert not ctl.tx and not b.lit and sent[-1] == "ZZTX0;"
    ctl.tx_toggle = True
    b.pressed.emit(); b.released.emit(); assert ctl.tx and b.lit
    b.pressed.emit(); b.released.emit(); assert not ctl.tx
    ctl.set_tune(True); assert b.lit
    b.pressed.emit(); b.released.emit(); assert not ctl.tuning and not ctl.tx and not b.lit
    ctl.report(bytes([1, 0, 0, 0, 0, 6])); assert b.lit          # TRANSMIT du RC-28
    ctl.stop_tx(); ctl.refresh()
    win.grab().save(OUT + "/window10.png")
    type(ctl).connected = original


def winshell_name():
    from f5nzyrc28 import winshell
    return dict(winshell.properties("x"))[4]


def test_v11_languages():
    from f5nzyrc28 import i18n
    assert i18n.default_language("fr_FR") == "fr" and i18n.default_language("de_DE") == "en"
    set_theme(app)
    s = QSettings(os.path.join(tempfile.mkdtemp(), "t.ini"), QSettings.Format.IniFormat)
    s.setValue("lang", "fr")
    ctl, win = build(s)
    d = Options(ctl, s, win)
    assert d.keys["f1_short"].currentText() == "TS Fonction"
    d.lang.setCurrentIndex(d.lang.findData("en")); d.accept(); ctl.refresh()
    assert win.windowTitle() == "RC-28 for Thetis v0.15"
    assert winshell_name() == "RC-28 for Thetis"
    assert s.value("lang") == "en" and "step" in win.info.text() and "not found" in win.rc28_lbl.text()
    d = Options(ctl, s, win)
    assert d.keys["f1_short"].currentText() == "TS Function" and d.keys["f1_short"].currentData() == "ts"
    d.grab().save(OUT + "/options_en.png")
    win.grab().save(OUT + "/window_en.png")
    i18n.set_language("fr")
