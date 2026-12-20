"""bHaptics vest support (Lab v139): talks to bHaptics Player on this PC.

Uses the Player's local WebSocket (127.0.0.1:15881/v2/feedbacks); no account or key needed.
Every effect is drawn on bHaptics' standard vest layout, 20 points front and 20 back
(4 across, 5 down, index 0 to 19), and the Player maps that onto whichever vest is
connected: TactSuit Air (16 motors), TactSuit Pro (32), X16, X40. So the same effects
work on every model.

Optional by design: if the Player isn't running or no vest is paired, nothing happens.
Standard library only.
"""
from __future__ import annotations

import base64
import json
import os
import socket
import struct
import threading
import time

HOST, PORT = "127.0.0.1", 15881
PATH = "/v2/feedbacks?app_id=com.coredynamicsdev.eliteaibridge&app_name=Elite%20AI%20Bridge"


class _WS:
    def __init__(self, timeout=2.0):
        self.s = socket.create_connection((HOST, PORT), timeout=timeout)
        key = base64.b64encode(os.urandom(16)).decode()
        self.s.sendall((f"GET {PATH} HTTP/1.1\r\nHost: {HOST}:{PORT}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                        f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
        head = b""
        while b"\r\n\r\n" not in head:
            chunk = self.s.recv(1024)
            if not chunk:
                break
            head += chunk
        if b" 101 " not in head.split(b"\r\n", 1)[0]:
            raise ConnectionError("bHaptics Player refused the connection")
        self.buf = head.split(b"\r\n\r\n", 1)[1] if b"\r\n\r\n" in head else b""

    def send(self, text: str) -> None:
        data = text.encode()
        hdr = bytearray([0x81])
        n = len(data)
        if n < 126:
            hdr.append(0x80 | n)
        elif n < 65536:
            hdr.append(0x80 | 126); hdr += struct.pack(">H", n)
        else:
            hdr.append(0x80 | 127); hdr += struct.pack(">Q", n)
        mask = os.urandom(4)
        self.s.sendall(bytes(hdr) + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))

    def read_messages(self, wait=0.4) -> list[str]:
        self.s.settimeout(wait)
        try:
            while True:
                chunk = self.s.recv(65536)
                if not chunk:
                    break
                self.buf += chunk
        except (socket.timeout, OSError):
            pass
        out = []
        while len(self.buf) >= 2:
            n = self.buf[1] & 0x7F
            p = 2
            if n == 126:
                if len(self.buf) < 4:
                    break
                n = struct.unpack(">H", self.buf[2:4])[0]; p = 4
            elif n == 127:
                if len(self.buf) < 10:
                    break
                n = struct.unpack(">Q", self.buf[2:10])[0]; p = 10
            if len(self.buf) < p + n:
                break
            out.append(self.buf[p:p + n].decode(errors="replace"))
            self.buf = self.buf[p + n:]
        return out

    def close(self) -> None:
        try:
            self.s.close()
        except OSError:
            pass


# v159: STRENGTH 10-100 % (VEST SETUP slider). Saved in haptics.json as "strength".
_strength = {"v": None}


def get_strength() -> int:
    if _strength["v"] is None:
        _strength["v"] = 100
        try:
            with open(_SETTINGS_PATH(), encoding="utf-8") as f:
                v = int(json.load(f).get("strength", 100))
            _strength["v"] = max(10, min(100, v))
        except Exception:
            pass
    return _strength["v"]


def set_strength(value) -> int:
    try:
        v = max(10, min(100, int(round(float(str(value).strip())))))
    except Exception:
        return get_strength()
    _strength["v"] = v
    try:
        _save_setting("strength", v)
    except Exception:
        pass
    return v


def _SETTINGS_PATH():
    return os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "EliteAIBridge", "haptics.json")


def _frame(position: str, points, ms: int, key: str) -> str:
    k = get_strength() / 100.0                  # v159: STRENGTH slider scales every buzz (effects, sound, test)
    frame = {"Position": position, "PathPoints": [],
             "DotPoints": [{"Index": int(i), "Intensity": max(1, int(round(v * k)))} for i, v in points if v > 0],
             "DurationMillis": int(ms)}
    subs = [{"Type": "frame", "Key": key, "Frame": frame}]
    subs += _mirror(position, frame["DotPoints"], int(ms), key)
    return json.dumps({"Register": [], "Submit": subs})


# v160: every other bHaptics device copies the vest. The left half of the vest (columns 0-1) drives the left
# sleeve / hand / foot / glove, the right half the right ones, the visor gets the strongest point softened.
# The vest layout (20 + 20) is mapped by bHaptics Player onto X16, X40, Air and Pro. Devices that aren't
# connected are ignored by the Player. Motor counts from bHaptics' SDK docs (extra indexes cover older models).
OTHER_DEVICES = {
    "ForearmL": ("L", 6), "ForearmR": ("R", 6),       # TactSleeve 3 motors, older Tactosy for Arms 6
    "HandL": ("L", 3), "HandR": ("R", 3),             # Tactosy for Hands
    "FootL": ("L", 3), "FootR": ("R", 3),             # Tactosy for Feet
    "GloveL": ("L", 8), "GloveR": ("R", 8),           # TactGlove
    "Head": ("H", 6),                                 # TactVisor 4 motors, older Tactal 6
}
HEAD_SOFTEN = 0.5


def _mirror(position, dots, ms, key):
    if not str(position).startswith("Vest") or not dots:
        return []
    left = max([d["Intensity"] for d in dots if d["Index"] % 4 < 2] or [0])
    right = max([d["Intensity"] for d in dots if d["Index"] % 4 >= 2] or [0])
    out = []
    for pos, (side, n) in OTHER_DEVICES.items():
        v = left if side == "L" else right if side == "R" else int(max(left, right) * HEAD_SOFTEN)
        if v < 1:
            continue
        out.append({"Type": "frame", "Key": f"{key}_{position}_{pos}",
                    "Frame": {"Position": pos, "PathPoints": [], "DotPoints": [{"Index": i, "Intensity": v} for i in range(n)],
                              "DurationMillis": ms}})
    return out


# v171: Setup > DEVICES status line. A short look at bHaptics Player (connect, read what it reports, close),
# run on a background thread when the page asks; the page shows the cached answer.
_pstat = {"running": None, "positions": [], "checked": 0.0, "busy": False}
_POSITION_NAMES = {"vest": "VEST", "forearml": "LEFT SLEEVE", "forearmr": "RIGHT SLEEVE", "head": "VISOR",
                   "handl": "LEFT HAND", "handr": "RIGHT HAND", "footl": "LEFT FOOT", "footr": "RIGHT FOOT",
                   "glovel": "LEFT GLOVE", "glover": "RIGHT GLOVE"}


def _probe():
    try:
        ws = _WS(timeout=1.0)
    except Exception:
        _pstat.update(running=False, positions=[], checked=time.monotonic(), busy=False)
        return
    positions = []
    try:
        for m in ws.read_messages(0.6):
            try:
                d = json.loads(m)
            except ValueError:
                continue
            if "ConnectedPositions" in d:
                positions = [str(p) for p in d.get("ConnectedPositions") or [] if str(p)]
    finally:
        try:
            ws.close()
        except Exception:
            pass
    names = []
    for p in positions:
        n = _POSITION_NAMES.get(p.lower(), p.upper())
        if n not in names:
            names.append(n)
    _pstat.update(running=True, positions=names, checked=time.monotonic(), busy=False)


def probe_async() -> None:
    if _pstat["busy"] or time.monotonic() - _pstat["checked"] < 3.0:
        return
    _pstat["busy"] = True
    threading.Thread(target=_probe, name="VestProbe", daemon=True).start()


def player_status() -> dict:
    r = _pstat["running"]
    return {"state": "UNKNOWN" if r is None else ("RUNNING" if r else "NOT FOUND"), "devices": list(_pstat["positions"])}


def vest_test(log=None) -> dict:
    """Play the vest test: front, back, left / right, three pulses. Returns what happened."""
    say = log or (lambda m: None)
    try:
        ws = _WS()
    except Exception as e:
        return {"ok": False, "reason": "player", "detail": str(e)}
    try:
        vests = None
        for m in ws.read_messages(0.8):
            try:
                d = json.loads(m)
                if "ConnectedPositions" in d:
                    vests = len([p for p in d.get("ConnectedPositions") or [] if str(p)])   # v160: any bHaptics device
            except ValueError:
                pass
        if vests == 0:
            return {"ok": False, "reason": "no_vest", "detail": "bHaptics Player is running but no bHaptics device is connected"}
        for row in range(5):
            ws.send(_frame("VestFront", [(row * 4 + c, 100) for c in range(4)], 250, "eab_test_front")); time.sleep(0.35)
        for row in range(5):
            ws.send(_frame("VestBack", [(row * 4 + c, 100) for c in range(4)], 250, "eab_test_back")); time.sleep(0.35)
        for cols in ((0, 1), (2, 3)):
            pts = [(r * 4 + c, 100) for r in range(5) for c in cols]
            ws.send(_frame("VestFront", pts, 300, "eab_test_side_f")); ws.send(_frame("VestBack", pts, 300, "eab_test_side_b")); time.sleep(0.6)
        allp = [(i, 80) for i in range(20)]
        for _ in range(3):
            ws.send(_frame("VestFront", allp, 150, "eab_test_all_f")); ws.send(_frame("VestBack", allp, 150, "eab_test_all_b")); time.sleep(0.4)
        return {"ok": True, "vests": vests}
    except Exception as e:
        return {"ok": False, "reason": "send", "detail": str(e)}
    finally:
        ws.close()


_busy = threading.Lock()


def vest_test_async(done) -> bool:
    """Run vest_test on a background thread and call done(result). False if a test is already running."""
    if not _busy.acquire(blocking=False):
        return False

    def run():
        try:
            res = vest_test()
        finally:
            _busy.release()
        try:
            done(res)
        except Exception:
            pass

    threading.Thread(target=run, name="VestTest", daemon=True).start()
    return True


# ---------------------------------------------------------------------------
# Lab v140: game effects. Each effect is a list of steps (delay_ms, position, points, ms) on the
# standard layout (index = row * 4 + col, rows 0 top .. 4 bottom, cols 0 left .. 3 right as worn).
# "Both" plays the same points front and back.
# ---------------------------------------------------------------------------
def _row(r, v=100):
    return [(r * 4 + c, v) for c in range(4)]


def _all(v=100):
    return [(i, v) for i in range(20)]


def _fsd_step(level):
    """One second of FSD charge (v141): a sweep up the back, stronger at each level 1..5.
    The Bridge repeats it every second for as long as the FSD is charging."""
    v = 30 + (level - 1) * 17
    return [(0 if r == 4 else 190, "VestBack", _row(r, v) + _row(min(4, r + 1), v // 2), 220) for r in (4, 3, 2, 1, 0)]


def _boost():
    """Boost (v166,  "highly focus on a clockwise circle"; the v165 four corners rolled back): one
    dot runs clockwise round the outer ring of the back (top left, across the top, down the right, back
    along the bottom, up the left, as worn) at full strength with a short trail, three times round.
    About 2.1 s, no tail (game sound carries on)."""
    ring = [(0, 0), (0, 1), (0, 2), (0, 3), (1, 3), (2, 3), (3, 3), (4, 3), (4, 2), (4, 1), (4, 0), (3, 0), (2, 0), (1, 0)]
    idx = [r * 4 + c for r, c in ring]
    steps = []
    n = len(idx)
    for k in range(n * 3):
        pts = [(idx[k % n], 100)]
        if k >= 1:
            pts.append((idx[(k - 1) % n], 70))
        if k >= 2:
            pts.append((idx[(k - 2) % n], 40))
        steps.append((0 if k == 0 else 50, "VestBack", pts, 120))
    return steps


EFFECTS = {
    "hull_hit":       [(0, "VestFront", _all(100), 180), (0, "VestBack", _all(60), 120), (220, "VestFront", _row(1, 70) + _row(2, 70), 120)],
    "hull_hit_heavy": [(0, "Both", _all(100), 260), (300, "Both", _all(100), 220), (260, "VestFront", _row(2, 80), 160)],
    "shields_down":   [(0, "Both", _row(0, 90), 90)] + [(80, "Both", _row(r, 90), 90) for r in range(1, 5)],
    "shields_up":     [(0, "Both", _row(4, 60), 80)] + [(70, "Both", _row(r, 60), 80) for r in (3, 2, 1, 0)],
    "interdiction":   [(0, "VestFront", _row(1, 100) + _row(2, 100), 140), (220, "VestFront", _row(1, 70) + _row(2, 70), 120)],
    "under_attack":   [(0, "VestFront", [(4, 80), (8, 80)], 100), (140, "VestFront", [(7, 80), (11, 80)], 100)],
    "fsd_charge_1":   _fsd_step(1),
    "fsd_charge_2":   _fsd_step(2),
    "fsd_charge_3":   _fsd_step(3),
    "fsd_charge_4":   _fsd_step(4),
    "fsd_charge_5":   _fsd_step(5),
    "jump":           [(0, "Both", _all(70), 220), (240, "VestBack", _row(3, 35) + _row(4, 35), 180)],      # v144: softer, shorter
    "witchspace":     [(0, "VestBack", _row(2, 12) + _row(3, 12), 300)],                                    # v144: faint, every few s
    "supercruise":    [(0, "VestBack", _row(4, 80) + _row(3, 80), 150), (150, "VestBack", _row(2, 80) + _row(1, 80), 150), (150, "VestBack", _row(0, 80), 200)],
    "boost":          _boost(),
    "arrival":        [(0, "VestFront", _all(100), 250), (0, "VestBack", _all(70), 200), (300, "VestFront", _row(2, 80) + _row(3, 80), 220), (260, "Both", _row(4, 50), 300)],
    "drop":           [(0, "VestFront", _row(0, 90) + _row(1, 90), 160), (150, "VestFront", _row(2, 80) + _row(3, 80), 160), (150, "VestFront", _row(4, 60), 200)],
    "voice_beep":     [(0, "VestFront", [(5, 45), (6, 45)], 80)],
    "launch":         [(0, "Both", _row(4, 90), 140), (160, "Both", _row(4, 90), 140),                   # v145: clamps let go
                       (260, "Both", _row(3, 70), 150), (130, "Both", _row(2, 60), 150), (130, "Both", _row(1, 50), 150), (130, "Both", _row(0, 40), 220)],
    # v147: auto launch and planet arrival
    # v165 : Auto Launch gets a hard start jolt, then the pad moving under you until the clamps let go
    # (Elite takes 40 to 80 s at big stations): a low hum with a clunk now and then, then a lift rumble.
    "auto_launch":    [(0, "Both", _all(90), 200), (240, "VestBack", _row(3, 80) + _row(4, 80), 220)],
    "pad_move":       [(0, "Both", _all(18), 760)],
    "pad_clunk":      [(0, "Both", _all(18), 760), (150, "VestBack", _row(4, 60) + _row(3, 45), 160)],
    "lift_rumble":    [(0, "Both", _row(3, 30) + _row(4, 30), 760), (0, "VestFront", _all(18), 760)],
    "orbital_cruise": [(0, "VestBack", _row(4, 40), 250), (200, "VestBack", _row(3, 50) + _row(4, 30), 250), (200, "VestBack", _row(2, 55) + _row(3, 35), 250),
                       (220, "VestFront", _row(1, 45) + _row(2, 45), 400)],
    "leave_body":     [(0, "VestBack", _row(2, 45), 180), (160, "VestBack", _row(1, 40), 180), (160, "VestBack", _row(0, 35), 220)],
    "glide_start":    [(0, "Both", _all(70), 260), (280, "VestFront", _row(0, 60) + _row(1, 60), 220)],
    # v162: a low hum over the whole vest while gliding, a touch stronger as you get lower, with a light
    # buffet now and then (frames run 760 ms, sent every 700 ms, so the hum never drops out)
    "glide":          [(0, "Both", _all(20), 760)],
    "glide_2":        [(0, "Both", _all(26), 760)],
    "glide_3":        [(0, "Both", _all(32), 760)],
    "glide_buffet":   [(0, "Both", _all(26), 760), (180, "VestFront", [(5, 45), (6, 45), (9, 40), (10, 40)], 140),
                       (240, "VestBack", [(5, 40), (6, 40)], 140)],
    "glide_end":      [(0, "VestFront", _row(2, 55) + _row(3, 55), 200), (200, "Both", _row(4, 40), 250)],
    "settlement":     [(0, "VestFront", [(13, 55), (14, 55)], 110), (220, "VestFront", [(13, 55), (14, 55)], 110)],
    "touchdown":      [(0, "Both", _row(4, 100) + _row(3, 70), 220), (240, "Both", _row(4, 45), 260)],
    # v148: supercruise overcharge
    # v163: a quick kick the moment the FSD key is pressed, before the drive's own sound builds
    "fsd_kick":       [(0, "Both", _all(55), 120), (150, "VestFront", _row(2, 70) + _row(3, 70), 150)],
    "sco_start":      [(0, "VestBack", _all(60), 200), (180, "VestBack", _all(85), 220), (200, "Both", _all(100), 300),
                       (320, "VestBack", _row(4, 90) + _row(3, 90), 150), (130, "VestBack", _row(2, 90) + _row(1, 90), 150), (130, "VestBack", _row(0, 90), 200)],
    "sco":            [(0, "VestBack", _row(4, 70) + _row(3, 70), 180), (170, "VestBack", _row(2, 75) + _row(1, 75), 180), (170, "VestBack", _row(0, 80), 200),
                       (0, "VestFront", _row(0, 30) + _row(1, 30), 300)],
    "sco_end":        [(0, "VestBack", _all(50), 300), (300, "VestBack", _row(3, 25) + _row(4, 25), 300)],
    # v151: what each level feels like, played when you pick it
    "preview_low":    [(0, "Both", _all(80), 220)],                                  # v159: same strength,
    "preview_med":    [(0, "Both", _all(80), 220), (320, "Both", _all(80), 220)],    # 1 / 2 / 3 buzzes
    "preview_high":   [(0, "Both", _all(80), 220), (320, "Both", _all(80), 220), (320, "Both", _all(80), 220)],
    "preview_strength": [(0, "Both", _all(100), 400)],                               # v159: STRENGTH slider
    "docking_granted": [(0, "VestFront", [(9, 80), (10, 80)], 90), (180, "VestFront", [(9, 80), (10, 80)], 90)],
    "docked":         [(0, "Both", _row(4, 60), 200)],
}


# v149: repeating background effects. They never cut into a one-off effect; one-offs always cut in.
AMBIENT = {"witchspace", "sco", "interdiction"}     # v162: the glide hum plays with game sound on too
HUM = {"glide", "glide_2", "glide_3", "glide_buffet", "pad_move", "pad_clunk", "lift_rumble",
       "fsd_charge_1", "fsd_charge_2", "fsd_charge_3", "fsd_charge_4", "fsd_charge_5"}   # v165: charge build-up kept under sound   # v162: background like AMBIENT, but kept when sound is on
BACKGROUND = AMBIENT | HUM


class _Player:
    """One background thread keeps a connection to bHaptics Player and plays effects.
    v149: no queue. A new effect starts at once and stops whatever was playing, so the vest stays
    in step with the game (a long effect used to make the next one wait seconds). A repeating
    background effect is dropped if a one-off effect is still playing.
    If the Player isn't there it waits 15 s before trying again, so the game loop never waits."""

    def __init__(self):
        self.cv = threading.Condition()
        self.pending = None
        self.current = None
        self.ws = None
        self.retry_at = 0.0
        self.enabled = True
        self.vest = None
        threading.Thread(target=self._loop, name="VestEffects", daemon=True).start()

    def play(self, name: str) -> None:
        if not self.enabled or name not in EFFECTS:
            return
        with self.cv:
            if name in BACKGROUND and self.current is not None and self.current not in BACKGROUND:
                return
            self.pending = name
            self.cv.notify()

    def _connect(self) -> bool:
        if self.ws is not None:
            return True
        if time.monotonic() < self.retry_at:
            return False
        try:
            self.ws = _WS(timeout=1.0)
            for m in self.ws.read_messages(0.3):
                try:
                    d = json.loads(m)
                    if "ConnectedPositions" in d:
                        self.vest = any(str(p).lower().startswith("vest") for p in d.get("ConnectedPositions") or [])
                except ValueError:
                    pass
            return True
        except Exception:
            self.ws = None
            self.retry_at = time.monotonic() + 15.0
            return False

    def _send(self, position, points, ms, key):
        targets = ("VestFront", "VestBack") if position == "Both" else (position,)
        for p in targets:
            self.ws.send(_frame(p, points, ms, key + ("_front" if p == "VestFront" else "_back")))

    def _wait(self, seconds) -> bool:
        """Sleep, but return True at once if a new effect arrived (cut in)."""
        end = time.monotonic() + seconds
        with self.cv:
            while self.pending is None:
                left = end - time.monotonic()
                if left <= 0:
                    return False
                self.cv.wait(left)
            return True

    def _loop(self):
        while True:
            with self.cv:
                while self.pending is None:
                    self.cv.wait()
                name, self.pending = self.pending, None
                self.current = name
            try:
                if not self._connect():
                    continue
                for delay, position, points, ms in EFFECTS[name]:
                    if delay and self._wait(delay / 1000.0):
                        break
                    self._send(position, points, ms, "eab_" + name)
                else:
                    last_ms = EFFECTS[name][-1][3] if EFFECTS[name] else 0
                    self._wait(last_ms / 1000.0)        # let the last step finish before "current" clears
                self.ws.read_messages(0.01)
            except Exception:
                try:
                    self.ws.close()
                except Exception:
                    pass
                self.ws = None
            finally:
                with self.cv:
                    if self.current == name:
                        self.current = None


_player = None


def play(name: str) -> None:
    """Play a named effect on the vest if bHaptics Player is running. Never blocks."""
    global _player
    try:
        if _player is None:
            _player = _Player()
        _player.play(name)
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Lab v143: vibration level, like the talk level. Saved in %LOCALAPPDATA%\EliteAIBridge\haptics.json.
# ---------------------------------------------------------------------------
LEVELS = ("OFF", "LOW", "MED", "HIGH")          # v143b names (were QUIET / BALANCED / TALKATIVE)
_OLD_NAMES = {"QUIET": "LOW", "BALANCED": "MED", "TALKATIVE": "HIGH"}
# lowest level that plays each effect
EFFECT_LEVEL = {
    "hull_hit_heavy": "LOW", "interdiction": "LOW", "jump": "LOW", "arrival": "LOW", "docking_granted": "LOW",
    "fsd_charge_1": "MED", "fsd_charge_2": "MED", "fsd_charge_3": "MED", "fsd_charge_4": "MED",
    "fsd_charge_5": "MED", "boost": "MED", "shields_down": "MED", "shields_up": "MED",
    "supercruise": "MED", "witchspace": "MED", "launch": "MED", "auto_launch": "LOW", "pad_move": "MED", "pad_clunk": "MED", "lift_rumble": "MED", "orbital_cruise": "MED", "leave_body": "HIGH", "glide_start": "LOW", "glide": "MED", "glide_2": "MED", "glide_3": "MED", "glide_buffet": "MED", "glide_end": "MED", "settlement": "HIGH", "touchdown": "LOW", "sco_start": "LOW", "fsd_kick": "LOW", "sco": "MED", "sco_end": "MED", "drop": "MED", "docked": "MED",
    "hull_hit": "HIGH", "under_attack": "HIGH", "voice_beep": "HIGH",
}
_SETTINGS = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "EliteAIBridge", "haptics.json")
_level = None


def get_level() -> str:
    global _level
    if _level is None:
        _level = "MED"                                  # v154: the VEST switch is what starts OFF now
        try:
            with open(_SETTINGS, encoding="utf-8") as f:
                v = str(json.load(f).get("level", "OFF")).upper()
            v = _OLD_NAMES.get(v, v)
            if v in LEVELS and v != "OFF":
                _level = v
        except Exception:
            pass
    return _level


def set_level(level: str) -> str:
    global _level
    v = str(level or "").upper()
    v = _OLD_NAMES.get(v, v)
    if v not in LEVELS:
        return get_level()
    _level = v
    try:
        os.makedirs(os.path.dirname(_SETTINGS), exist_ok=True)
        _save_setting("level", v)              # v153: keep sound settings when the level changes
    except Exception:
        pass
    return v


def _save_setting(key, value) -> None:
    data = {}
    try:
        with open(_SETTINGS, encoding="utf-8") as f:
            data = json.load(f) or {}
    except Exception:
        data = {}
    data[key] = value
    os.makedirs(os.path.dirname(_SETTINGS), exist_ok=True)
    with open(_SETTINGS, "w", encoding="utf-8") as f:
        json.dump(data, f)


# v153: SOUND SENSITIVITY 1-5. Higher = quieter sounds also shake the vest. 3 is the v152 setting.
SENS_THRESHOLD = {1: 32.0, 2: 25.0, 3: 18.0, 4: 12.0, 5: 7.0}
_sens = {"v": None}


def get_sensitivity() -> int:
    if _sens["v"] is None:
        _sens["v"] = 3
        try:
            with open(_SETTINGS, encoding="utf-8") as f:
                v = int(json.load(f).get("sens", 3))
            if v in SENS_THRESHOLD:
                _sens["v"] = v
        except Exception:
            pass
    return _sens["v"]


def set_sensitivity(value) -> int:
    try:
        v = int(str(value).strip())
    except Exception:
        return get_sensitivity()
    if v not in SENS_THRESHOLD:
        return get_sensitivity()
    _sens["v"] = v
    try:
        _save_setting("sens", v)
    except Exception:
        pass
    return v


# v154: one VEST switch (Setup > Controls). Off = nothing plays and nothing listens. Starts OFF.
_enabled = {"v": None}


def get_enabled() -> bool:
    if _enabled["v"] is None:
        _enabled["v"] = False
        try:
            with open(_SETTINGS, encoding="utf-8") as f:
                data = json.load(f) or {}
            if "enabled" in data:
                _enabled["v"] = bool(data.get("enabled"))
            else:                                       # before v154: a level other than OFF meant on
                old = _OLD_NAMES.get(str(data.get("level", "OFF")).upper(), str(data.get("level", "OFF")).upper())
                _enabled["v"] = old in LEVELS and old != "OFF"
        except Exception:
            pass
    return _enabled["v"]


def set_enabled(on) -> bool:
    v = on if isinstance(on, bool) else str(on).strip().lower() in ("1", "true", "on", "yes")
    _enabled["v"] = v
    try:
        _save_setting("enabled", v)
    except Exception:
        pass
    if v and get_sound_mode() != "OFF":
        _start_listener()
    return v


def sound_wanted() -> bool:
    return get_enabled() and get_sound_mode() != "OFF"


def allowed(name: str) -> bool:
    if not get_enabled():
        return False
    lvl = get_level()
    need = EFFECT_LEVEL.get(name, "MED")
    return LEVELS.index(lvl) >= LEVELS.index(need) and lvl != "OFF"


_play_any = play


def play(name: str) -> None:            # noqa: F811  (level-aware wrapper around the v140 play)
    if allowed(name):
        _play_any(name)


# ---------------------------------------------------------------------------
# Lab v150: SOUND. The vest follows what Windows is playing (Elite, its music, your music), the
# way bHaptics Player's Audio-to-Haptics does, but the Bridge decides when:
#   OFF     never
#   ACTION  only during boost, FSD charge, jump / witch space, overcharge, launch, glide
#   ALWAYS  all the time
# Never while the Bridge is speaking. Deep sound (engines, FSD, bass) counts most.
# Uses Windows' own playback capture (WASAPI loopback) through sounddevice; no admin rights.
# ---------------------------------------------------------------------------
SOUND_MODES = ("OFF", "ACTION", "ALWAYS")
_sound = {"mode": None, "open_until": 0.0, "pause_until": 0.0, "status": "not started", "device": ""}


def get_sound_mode() -> str:
    if _sound["mode"] is None:
        _sound["mode"] = "ACTION"                       # v167: ACTION until you choose (the vest switch starts OFF)
        try:
            with open(_SETTINGS, encoding="utf-8") as f:
                v = str(json.load(f).get("sound", "ACTION")).upper()
            if v in SOUND_MODES:
                _sound["mode"] = v
        except Exception:
            pass
    return _sound["mode"]


def set_sound_mode(mode: str) -> str:
    v = str(mode or "").upper()
    if v not in SOUND_MODES:
        return get_sound_mode()
    _sound["mode"] = v
    try:
        data = {}
        try:
            with open(_SETTINGS, encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            pass
        data["level"] = get_level()
        data["sound"] = v
        os.makedirs(os.path.dirname(_SETTINGS), exist_ok=True)
        with open(_SETTINGS, "w", encoding="utf-8") as f:
            json.dump(data, f)
    except Exception:
        pass
    if v != "OFF" and get_enabled():
        _start_listener()
    return v


def sound_open(seconds: float) -> None:
    """ACTION mode: listen for the next `seconds` (boost, charge, jump...)."""
    _sound["open_until"] = max(_sound["open_until"], time.monotonic() + float(seconds))


def sound_pause(seconds: float) -> None:
    """The Bridge is speaking: don't let her voice shake the vest."""
    _sound["pause_until"] = max(_sound["pause_until"], time.monotonic() + float(seconds))


def sound_active() -> bool:
    m = get_sound_mode()
    if m == "OFF" or not get_enabled() or time.monotonic() < _sound["pause_until"]:
        return False
    return m == "ALWAYS" or time.monotonic() < _sound["open_until"]


def sound_working() -> bool:
    return _sound["status"] == "listening"


_listener_started = False


def _start_listener():
    global _listener_started
    if _listener_started:
        return
    _listener_started = True
    threading.Thread(target=_listen, name="VestSound", daemon=True).start()


def _find_loopback(sd):
    """The loopback input of the default Windows playback device (PortAudio lists it as an input
    named '... [Loopback]'). Returns (index, info) or (None, None)."""
    try:
        default_out = sd.query_devices(kind="output")
        out_name = str(default_out.get("name", ""))
    except Exception:
        out_name = ""
    best = None
    for i, d in enumerate(sd.query_devices()):
        name = str(d.get("name", ""))
        if d.get("max_input_channels", 0) > 0 and "loopback" in name.lower():
            try:
                api = sd.query_hostapis(d["hostapi"])["name"]
            except Exception:
                api = ""
            if "wasapi" not in api.lower():
                continue
            if best is None or (out_name and out_name.split(" (")[0] in name):
                best = (i, d)
    return best if best else (None, None)


def _listen():
    """v152: record what Windows plays with the bundled SoundCard (WASAPI loopback). Falls back to
    sounddevice's loopback devices if SoundCard can't start (v150 path; sounddevice's Windows build
    usually has none)."""
    try:
        import numpy as np
    except Exception as e:
        _sound["status"] = f"numpy missing ({e})"
        return
    sr = 48000
    win = np.hanning(1024).astype("float32")
    lo_bins = max(2, int(150.0 * 1024 / sr))                  # up to about 150 Hz: rumble and bass
    mid_bins = max(lo_bins + 1, int(1000.0 * 1024 / sr))      # 150 Hz to 1 kHz counts a little
    state = {"env": 0.0, "peak": 0.002, "last_send": 0.0}
    ws_holder = {"ws": None, "retry": 0.0}

    pan = {"p": 0.5}                                          # v153: 0 = all left, 1 = all right

    def send(level):
        if ws_holder["ws"] is None:
            if time.monotonic() < ws_holder["retry"]:
                return
            try:
                ws_holder["ws"] = _WS(timeout=1.0)
            except Exception:
                ws_holder["retry"] = time.monotonic() + 15.0
                return
        try:
            p = pan["p"]                                      # v153: follow the game's left / right
            side = lambda i: min(1.0, 2.0 * ((1.0 - p) if (i % 4) < 2 else p))
            back = [(i, int(level * (1.0 if i >= 8 else 0.7) * side(i))) for i in range(20)]
            front = [(i, int(level * (0.6 if i >= 8 else 0.4) * side(i))) for i in range(20)]
            back = [(i, v) for i, v in back if v >= 1]
            front = [(i, v) for i, v in front if v >= 1]
            if back:
                ws_holder["ws"].send(_frame("VestBack", back, 90, "eab_sound_back"))
            if front:
                ws_holder["ws"].send(_frame("VestFront", front, 90, "eab_sound_front"))
        except Exception:
            try:
                ws_holder["ws"].close()
            except Exception:
                pass
            ws_holder["ws"] = None

    def process(block):
        try:
            if block.ndim > 1 and block.shape[1] >= 2:          # v153: left / right balance of the deep sound
                lo_l = float(np.sqrt(np.sum(np.abs(np.fft.rfft(block[:1024, 0] * win[:len(block[:1024, 0])] if len(block) >= 1024 else np.resize(block[:, 0], 1024) * win))[:mid_bins] ** 2)))
                lo_r = float(np.sqrt(np.sum(np.abs(np.fft.rfft(block[:1024, 1] * win[:len(block[:1024, 1])] if len(block) >= 1024 else np.resize(block[:, 1], 1024) * win))[:mid_bins] ** 2)))
                if lo_l + lo_r > 1e-6:
                    pan["p"] = pan["p"] * 0.8 + 0.2 * (lo_r / (lo_l + lo_r))
                    _sound["balance"] = f"L {int(round(100 * (1 - pan['p'])))}% R {int(round(100 * pan['p']))}%"
            x = block.mean(axis=1) if block.ndim > 1 else block
            if len(x) != 1024:
                x = np.resize(x, 1024)
            spec = np.abs(np.fft.rfft(x * win))                 # deep sound counts most
            low = float(np.sqrt(np.sum(spec[:lo_bins] ** 2))) / 1024
            rest = float(np.sqrt(np.sum(spec[lo_bins:mid_bins] ** 2))) / 1024
            rms = low + 0.3 * rest
            env = max(rms, state["env"] * 0.85)               # fast attack, quick release
            state["env"] = env
            state["peak"] = max(env, state["peak"] * 0.9995, 0.0005)   # loudness follows the volume
            now = time.monotonic()
            if now - state["last_send"] < 0.075 or not sound_active():
                return
            level = (env / state["peak"]) ** 1.6 * 100.0
            if level < SENS_THRESHOLD.get(get_sensitivity(), 18.0):   # quiet parts: nothing (v153 sensitivity)
                return
            state["last_send"] = now
            send(min(100.0, level))
        except Exception:
            pass

    # 1) bundled SoundCard
    sc_error = ""
    try:
        import warnings
        warnings.filterwarnings("ignore", module="soundcard")
        import soundcard as sc
        spk = sc.default_speaker()
        mic = sc.get_microphone(id=str(spk.name), include_loopback=True)
        _sound["device"] = str(spk.name)
        with mic.recorder(samplerate=sr, channels=2, blocksize=1024) as rec:
            _sound["status"] = "listening"
            while sound_wanted():
                process(rec.record(numframes=1024))
        _sound["status"] = "stopped"
        _end_listener()
        return
    except Exception as e:
        sc_error = f"{type(e).__name__}: {e}"
    # 2) sounddevice loopback (rarely available)
    try:
        import sounddevice as sd
        idx, info = _find_loopback(sd)
        if idx is None:
            raise RuntimeError("no loopback input")
        _sound["device"] = str(info.get("name", ""))
        ch = max(1, min(2, int(info.get("max_input_channels") or 2)))
        with sd.InputStream(device=idx, channels=ch, samplerate=int(info.get("default_samplerate") or sr), blocksize=1024,
                            dtype="float32", callback=lambda indata, frames, t, status: process(indata)):
            _sound["status"] = "listening"
            while sound_wanted():
                time.sleep(1.0)
        _sound["status"] = "stopped"
    except Exception as e:
        _sound["status"] = f"no Windows playback capture ({sc_error or e})"
    _end_listener()


def _end_listener():
    global _listener_started
    _listener_started = False


_play_lvl = play


def play(name: str) -> None:            # noqa: F811  (v150: sound replaces the timed background effects)
    if name in AMBIENT and sound_wanted() and sound_working():
        return
    _play_lvl(name)


def preview(level: str) -> None:
    """v151: let the pilot feel what LOW / MED / HIGH means (plays whatever the level setting)."""
    name = {"LOW": "preview_low", "MED": "preview_med", "HIGH": "preview_high", "STRENGTH": "preview_strength"}.get(str(level or "").upper())
    if name:
        try:
            _play_any(name)
        except Exception:
            pass
