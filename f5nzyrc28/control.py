# Copyright (C) 2026 Steph Collas (F5NZY)
# SPDX-License-Identifier: GPL-3.0-only
# Additional terms under GPLv3 section 7: see NOTICE.txt
"""Ce que font le VFO et les trois touches du RC-28."""
import time

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtNetwork import QAbstractSocket, QTcpSocket

TRANSMIT, F1, F2 = 1, 2, 4
_BUTTONS = {0x07: 0, 0x06: TRANSMIT, 0x05: F1, 0x03: F2,
            0x04: TRANSMIT | F1, 0x02: TRANSMIT | F2, 0x01: F1 | F2, 0x00: 7}
TX_LIMIT_S = 180
LONG_PRESS_MS = 600
SENSITIVITY = (50, 100, 200, 350, 500)   # pas par tour de VFO, de Low à High
AUTO_TS = {"off": 1, "low": 2, "high": 5}
TS_LIST = (1, 10, 50, 100, 500, 1000, 5000, 9000, 10000)
COUNTS_PER_TURN = 670          # environ

# Noms et ordre d'Icom (réduits à ce que Thetis sait faire), puis les ajouts F5NZY
ACTIONS = [
    ("none", "Not Use"), ("ts", "TS Fonction"), ("tsup", "TS Up"), ("tsdown", "TS Down"),
    ("onehz", "1Hz"), ("tune", "TUNE"), ("ant", "ANT"), ("moni", "MONI"), ("preamp", "P.AMP"),
    ("att", "ATT"), ("agc", "AGC"), ("nb", "NB"), ("nr", "NR"), ("comp", "COMP"), ("ssb", "SSB"),
    ("cw", "CW"), ("am", "AM"), ("fm", "FM"), ("mute", "MUTE"), ("filter", "FILTER"),
    ("anf", "NOTCH (NOTCH1)"), ("apf", "APF"), ("dualw", "DUAL-W"), ("split", "SPLIT"),
    ("swap", "M/S (A/B) Change"), ("equal", "M=S (A=B)"), ("vfo", "M/S (A/B) Select"),
    ("bandup", "Bande suivante"), ("banddown", "Bande précédente"),
    ("zerobeat", "0 Beat"), ("filtnarrow", "Filtre + étroit"),
    ("filtwide", "Filtre + large"), ("rit", "RIT"),
    ("ritzero", "RIT à zéro"), ("lock", "Verrouillage du VFO"),
]
DEFAULTS = {"f1_short": "ts", "f1_long": "split", "f2_short": "vfo", "f2_long": "apf"}
_SWITCHES = {"split": "ZZSP", "apf": "ZZAP", "mute": "ZZMA", "nr": "ZZNR", "anf": "ZZNT",
             "rit": "ZZRT", "moni": "ZZMO", "nb": "ZZNA", "comp": "ZZCP", "dualw": "ZZMU",
             "preamp": "ZZPA", "tune": "ZZTU"}
_COMMANDS = {"swap": "ZZVS2;", "bandup": "ZZBU;", "banddown": "ZZBD;", "ritzero": "ZZRC;",
             "zerobeat": "ZZZB;"}
_FILTERS = {"filter": 1, "filtnarrow": 1, "filtwide": -1}   # Thetis : 00 (large) ... 09 (étroit)
_LOCAL_LEDS = ("ts", "onehz", "vfo", "lock")
LED_ACTIONS = tuple(_SWITCHES) + _LOCAL_LEDS


def decode(data):
    """(impulsions signées, touches enfoncées) ; None si ce n'est pas un état."""
    if len(data) < 6 or data[0] == 0x02:      # 0x02 : version du micrologiciel
        return None
    buttons = _BUTTONS.get(data[5] & 0x07, 0)
    turn = data[1] if data[3] == 0x01 else -data[1] if data[3] == 0x02 else 0
    return turn, buttons


class Controller(QObject):
    changed = Signal()
    spun = Signal(int)          # impulsions brutes du VFO, pour le dessin

    def __init__(self, host="127.0.0.1", port=13013, clock=time.monotonic):
        super().__init__()
        self.host, self.port, self.clock = host, port, clock
        self.sens = 0
        self.auto_ts = "high"
        self.ts = 1000
        self.ts_used = set(TS_LIST)     # pas cochés dans les options
        self.ts_on = False
        self.one_hz = False
        self.tx_toggle = False
        self.led = {k: k.endswith("_long") for k in DEFAULTS}
        self.state = {}                 # réglages de Thetis : "ZZSP" -> "0" / "1"
        self.tuning = False
        self.invert = False
        self.keys = dict(DEFAULTS)
        self.locked = False
        self._asked = {}
        self._filter_dir = 0
        self.vfo = "A"
        self.freq = {"A": None, "B": None}
        self.rc28 = False
        self.tx = False
        self._buttons = 0
        self._rest = 0
        self._last_turn = -10.0
        self._speed = []
        self._rx = b""
        self.on_leds = lambda mask: None
        self.sock = QTcpSocket(self)
        self.sock.connected.connect(self._connected)
        self.sock.disconnected.connect(self._disconnected)
        self.sock.readyRead.connect(self._read)
        self.hold = {F1: QTimer(self, singleShot=True, interval=LONG_PRESS_MS),
                     F2: QTimer(self, singleShot=True, interval=LONG_PRESS_MS)}
        self.hold[F1].timeout.connect(lambda: self.action(self.keys["f1_long"]))
        self.hold[F2].timeout.connect(lambda: self.action(self.keys["f2_long"]))
        self.poll = QTimer(self, interval=200, timeout=self._poll)
        self.tx_guard = QTimer(self, singleShot=True, interval=TX_LIMIT_S * 1000,
                               timeout=self.stop_tx)

    # --- Thetis
    def start(self):
        self.poll.start()
        self._poll()

    @property
    def connected(self):
        return self.sock.state() == QAbstractSocket.SocketState.ConnectedState

    def reconnect(self, host, port):
        self.stop_tx()
        self.host, self.port = host, port
        self.sock.abort()
        self._disconnected()

    def send(self, text):
        if self.connected:
            self.sock.write(text.encode("ascii"))
            self.sock.flush()

    def _poll(self):
        if self.connected:
            asked = {_SWITCHES[a] for k, a in self.keys.items() if (self.led[k] or k.endswith("_short")) and a in _SWITCHES}
            if self.tuning:
                asked.add("ZZTU")
            self.send("ZZFA;ZZFB;" + "".join(c + ";" for c in sorted(asked)))
        elif self.sock.state() == QAbstractSocket.SocketState.UnconnectedState:
            self.sock.connectToHost(self.host, self.port)

    def _connected(self):
        if self._tx_lost:          # liaison coupée en émission : on repasse en réception
            self._tx_lost = False
            self.send("ZZTX0;ZZTU0;")
        self.send("ZZFA;ZZFB;")
        self.refresh()

    _tx_lost = False

    def _disconnected(self):
        if self.tx or self.tuning:
            self.tx = self.tuning = False
            self.tx_guard.stop()
            self._tx_lost = True
        self.freq = {"A": None, "B": None}
        self._rx = b""
        self._asked = {}
        self.state = {}
        self.refresh()

    def _read(self):
        self._rx += bytes(self.sock.readAll())
        *frames, self._rx = self._rx.split(b";")
        self._rx = self._rx[-64:]
        turning = self.clock() - self._last_turn < 0.6
        for f in frames:
            f = f[f.rfind(b"ZZ"):] if b"ZZ" in f else b""
            self._answer(f[:4].decode("ascii", "replace"), f[4:])
            if f[:3] == b"ZZF" and len(f) >= 15 and f[3:4] in b"AB" and f[4:].isdigit():
                vfo = f[3:4].decode()
                if turning and vfo == self.vfo and self.freq[vfo] is not None:
                    continue      # ne pas revenir en arrière pendant qu'on tourne
                self.freq[vfo] = int(f[4:])
        self.on_leds(self.leds())
        self.changed.emit()

    def _answer(self, cmd, value):
        """Réponse de Thetis : mémorisée, et utilisée si elle précède un changement."""
        if not value:
            return
        v = value.decode("ascii", "replace")
        if cmd in _SWITCHES.values() and v in ("0", "1"):
            self.state[cmd] = v
            if cmd == "ZZTU" and v == "0" and "ZZTU" not in self._asked and self.tuning:
                self.tuning = False        # TUNE arrêté depuis Thetis
                if not self.tx:
                    self.tx_guard.stop()
        asked = self._asked.pop(cmd, None)
        if asked is None or self.clock() - asked[0] > 1.0:
            return
        what = asked[1]
        if cmd == "ZZFI":
            if not v.isdigit():
                return
            n = int(v)                      # 10 et 11 : filtres VAR, on revient à F5
            if n > 9:
                new = "04"
            elif what == "filter":          # FILTER tourne en boucle
                new = "%02d" % ((n + 1) % 10)
            else:
                new = "%02d" % max(0, min(9, n + _FILTERS[what]))
        elif cmd == "ZZMD":                 # 00 LSB, 01 USB, 03 CWL, 04 CWU
            high = (self.freq[self.vfo] or 0) >= 10_000_000
            if what == "ssb":
                new = {"00": "01", "01": "00"}.get(v, "01" if high else "00")
            else:
                new = {"03": "04", "04": "03"}.get(v, "04")
        elif cmd == "ZZGT":                 # 2 SLOW, 3 MED, 4 FAST
            new = {"4": "3", "3": "2"}.get(v, "4")
        elif cmd == "ZZRX":
            if not v.isdigit():
                return
            new = "%02d" % next((db for db in (10, 20, 30) if db > int(v)), 0)
        elif cmd == "ZZOA":
            new = {"1": "2", "2": "3"}.get(v, "1")
        elif v in ("0", "1"):
            new = "0" if v == "1" else "1"
        else:
            return
        if cmd == "ZZTU":
            self.set_tune(new == "1")
            return
        if cmd in _SWITCHES.values():
            self.state[cmd] = new
        self.send("%s%s;" % (cmd, new))

    def _ask(self, cmd, what=""):
        if self.connected:
            self._asked[cmd] = (self.clock(), what)
            self.send(cmd + ";")

    @property
    def step(self):
        return 1 if self.one_hz else self.ts if self.ts_on else 10

    def active(self, name):
        if name == "ts":
            return self.ts_on
        if name == "onehz":
            return self.one_hz
        if name == "vfo":
            return self.vfo == "B"
        if name == "lock":
            return self.locked
        return self.state.get(_SWITCHES.get(name)) == "1"

    # --- fonctions des touches F1 et F2
    def action(self, name):
        if name == "ts":
            self.ts_on, self.one_hz = not self.ts_on, False
        elif name in ("tsup", "tsdown"):
            used = [h for h in TS_LIST if h in self.ts_used]
            if name == "tsup":
                self.ts = next((h for h in used if h > self.ts), used[0])
            else:
                self.ts = next((h for h in reversed(used) if h < self.ts), used[-1])
            self.ts_on, self.one_hz = True, False
        elif name == "onehz":
            self.one_hz = not self.one_hz
        elif name == "vfo":
            self.vfo = "B" if self.vfo == "A" else "A"
        elif name == "lock":
            self.locked = not self.locked
        elif name in _SWITCHES:
            self._ask(_SWITCHES[name])
        elif name in _FILTERS:
            self._ask("ZZFI", name)
        elif name in ("ssb", "cw"):
            self._ask("ZZMD", name)
        elif name in ("am", "fm"):
            self.send("ZZMD06;" if name == "am" else "ZZMD05;")
        elif name == "agc":
            self._ask("ZZGT")
        elif name == "att":
            self._ask("ZZRX")
        elif name == "ant":
            self._ask("ZZOA")
        elif name == "equal":
            self._last_turn = -10.0
            self.send("ZZVS0;" if self.vfo == "A" else "ZZVS1;")
        elif name in _COMMANDS:
            self._last_turn = -10.0        # la nouvelle fréquence doit s'afficher
            self.send(_COMMANDS[name])
        self._rest = 0
        self.refresh()

    def set_tune(self, on):
        """TUNE émet : même limite de durée que TRANSMIT."""
        if on and not self.connected:
            return
        self.tuning = on
        self.state["ZZTU"] = "1" if on else "0"
        self.send("ZZTU1;" if on else "ZZTU0;")
        if on:
            self.tx_guard.start()
        elif not self.tx:
            self.tx_guard.stop()
        self.refresh()

    def stop_tx(self):
        if self.tuning:
            self.set_tune(False)
        self.set_tx(False)

    # --- RC-28
    def set_rc28(self, present):
        self.rc28 = present
        if not present:
            self._buttons = 0
            for t in self.hold.values():
                t.stop()
            self.stop_tx()
        self.refresh()

    def report(self, data):
        d = decode(bytes(data))
        if d is None:
            return
        turn, buttons = d
        pressed, released = buttons & ~self._buttons, self._buttons & ~buttons
        self._buttons = buttons
        if released & TRANSMIT and not self.tx_toggle:
            self.set_tx(False)
        for key, name in ((F1, "f1"), (F2, "f2")):
            if pressed & key:
                self.hold[key].start()
            elif released & key and self.hold[key].isActive():     # relâché vite
                self.hold[key].stop()
                self.action(self.keys[name + "_short"])
        if pressed & TRANSMIT:
            self.set_tx(not self.tx if self.tx_toggle else True)
        if turn:
            self.spun.emit(turn)
            self.turn(turn)
        if pressed:
            self.refresh()

    def turn(self, counts):
        now = self.clock()
        if self.invert:
            counts = -counts
        if self.locked:
            return
        self._last_turn = now
        self._speed = [(t, c) for t, c in self._speed if now - t < 0.15] + [(now, abs(counts))]
        if self.step > 1 and sum(c for _, c in self._speed) > 60:   # plus de 400 impulsions/s
            factor = AUTO_TS[self.auto_ts]     # comme Icom : High ne fait que x2 dès 5 kHz
            counts *= min(factor, 2) if self.step >= 5000 else factor
        self._rest += counts
        per_step = COUNTS_PER_TURN / SENSITIVITY[self.sens]      # impulsions pour un pas
        steps = int(self._rest / per_step + (1e-9 if self._rest > 0 else -1e-9))   # vers zéro
        if not steps:
            return
        self._rest -= steps * per_step
        f = self.freq[self.vfo]
        if f is None:
            return
        step = self.step            # on se cale sur un multiple du pas
        base = f // step if steps > 0 else -(-f // step)
        f = max(0, min(999_999_999, (base + steps) * step))
        self.freq[self.vfo] = f
        self.send("ZZF%s%011d;" % (self.vfo, f))
        self.changed.emit()

    def set_tx(self, on):
        if on == self.tx or (on and not self.connected):
            return
        self.tx = on
        self.send("ZZTX1;" if on else "ZZTX0;")
        if on:
            self.tx_guard.start()
        elif not self.tuning:
            self.tx_guard.stop()
        self.refresh()

    def leds(self):
        """Voyants allumés quand le bit est à 0 : TRANSMIT, F1, F2, LINK."""
        def key_led(f):
            return any(self.led[f + k] and self.active(self.keys[f + k]) for k in ("_short", "_long"))

        lit = [self.tx or self.tuning, key_led("f1"), key_led("f2"), self.connected]
        return sum(1 << i for i, on in enumerate(lit) if not on)

    def refresh(self):
        self.on_leds(self.leds())
        self.changed.emit()
