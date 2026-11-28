"""Achievement patches for Elite AI Bridge (2.0.8).

Hexagon patches earned by flying with the Bridge. Counted on this PC only, from the
moment 2.0.8 is installed: live journal events while the Bridge runs, Bridge time
while Elite runs, and a couple of things done in the Bridge itself. Nothing is sent
anywhere. Saved in %LOCALAPPDATA%\\EliteAIBridge\\achievements.json.

Adding one later: add a row to FAMILIES and, if it needs a new count, a line in
on_event() or note(). Art: skin/patches/hex_<key>_<level>.svg (make_hex_art.py).
"""
from __future__ import annotations

import json
import threading
import time
from pathlib import Path

# key, name, metric, levels, unit (for progress), what you did (earned), what to do (locked)
# Three levels: I bronze, II silver, III gold. One level: gold.
FAMILIES = [
    # everyone gets this one, a few seconds after the Bridge first starts (Michael 2026-11-24)
    ("welcome", "WELCOME ABOARD", "welcome", [1], "",
     "TRIED SOMETHING NEW: THE BRIDGE", "Start the Bridge."),
    ("hours", "FLIGHT HOURS", "hours", [10, 100, 1000], "HOURS",
     "{n} HOURS FLOWN WITH THE BRIDGE", "Fly {n} hours with the Bridge running. It only counts while Elite runs."),
    ("docking", "DOCKINGS", "dockings", [50], "DOCKINGS",
     "{n} DOCKINGS WITH THE BRIDGE", "Dock {n} times with the Bridge running."),
    ("clearjump", "CLEAR + JUMP", "clear_jumps", [100], "CLEAR + JUMPS",
     "{n} CLEAR + JUMPS", "Use CLEAR + JUMP {n} times."),
    ("jumps", "JUMPS", "jumps", [1000], "JUMPS",
     "{n} JUMPS WITH THE BRIDGE", "Make {n} hyperspace jumps with the Bridge running."),
    ("missions", "MISSIONS", "missions", [10, 100, 500], "MISSIONS",
     "{n} MISSIONS COMPLETED", "Complete {n} missions with the Bridge running."),
    ("mining", "MINING", "mined_t", [100, 1000, 10000], "T REFINED",
     "{n} TONS REFINED", "Refine {n} tons of ore with the Bridge running."),
    ("trade", "TRADE", "trade_profit", [10_000_000, 100_000_000, 1_000_000_000], "CR PROFIT",
     "{n} CREDITS TRADE PROFIT", "Make {n} credits trade profit with the Bridge running."),
    ("colony", "FIRST COLONY", "colony_claims", [1], "CLAIMS",
     "CLAIMED A SYSTEM", "Claim a system for colonization with the Bridge running."),
    ("hauler", "COLONY HAULER", "colony_t", [10000], "T DELIVERED",
     "{n} TONS DELIVERED TO COLONY SITES", "Deliver {n} tons to colony construction sites."),
    ("decorated", "DECORATED", "decor_clicks", [1], "",
     "FOUND THE HOLIDAY DECORATIONS", "Holidays have decorations. Try clicking one."),
    ("lostcargo", "LOST CARGO", "lost_cargo", [1], "",
     "FOUND THE LOST CARGO", "A secret. Keep looking."),
    # added 2026-11-24 (Michael: "build them all")
    ("scoop", "SUN DRINKER", "scooped_t", [1000, 10000, 100000], "T SCOOPED",
     "{n} TONS OF FUEL SCOOPED", "Scoop {n} tons of fuel from stars with the Bridge running."),
    ("longhaul", "LONG HAUL", "ly", [1000, 10000, 100000], "LY",
     "{n} LIGHT YEARS TRAVELLED", "Travel {n} light years with the Bridge running."),
    ("neutron", "NEUTRON RIDER", "neutron", [1, 100, 500], "BOOSTS",
     "{n} NEUTRON STAR BOOSTS", "Boost your FSD at a neutron star {n} times."),
    ("slippery", "SLIPPERY", "escaped", [10, 50, 250], "ESCAPES",
     "ESCAPED {n} INTERDICTIONS", "Escape {n} interdictions with the Bridge running."),
    ("declare", "NOTHING TO DECLARE", "scanned", [100, 1000], "SCANS",
     "SCANNED {n} TIMES", "Get scanned {n} times. Someone always wants a look in your hold."),
    ("magpie", "MAGPIE", "mats", [1000, 10000, 50000], "MATERIALS",
     "{n} MATERIALS COLLECTED", "Collect {n} materials with the Bridge running."),
    ("notlisted", "NOT ON THE LIST", "denied", [25], "DENIALS",
     "DENIED DOCKING {n} TIMES", "Get denied docking {n} times. It happens."),
    ("sunburn", "SUNBURN", "heat", [100], "HEAT WARNINGS",
     "{n} HEAT WARNINGS", "Get {n} heat warnings. Stars are hot."),
    ("rebuy", "INSURANCE CLAIM", "died", [1], "",
     "PAID YOUR FIRST REBUY WITH THE BRIDGE RUNNING", "A secret. Hope you never find it."),
    ("bounty", "BOUNTY HUNTER", "bounties", [10, 100, 1000], "BOUNTIES",
     "{n} BOUNTIES CLAIMED", "Claim {n} bounties with the Bridge running."),
    ("carto", "CARTOGRAPHER", "explore_cr", [1_000_000, 10_000_000, 100_000_000], "CR",
     "{n} CREDITS OF EXPLORATION DATA SOLD", "Sell {n} credits of exploration data with the Bridge running."),
    ("discovery", "FIRST DISCOVERY", "discoveries", [1], "",
     "SCANNED SOMETHING NOBODY HAD BEFORE", "Scan a star or planet nobody has scanned before."),
    ("tinkerer", "TINKERER", "crafts", [10, 100, 500], "BLUEPRINTS",
     "{n} ENGINEERING BLUEPRINTS ROLLED", "Roll {n} engineering blueprints with the Bridge running."),
    ("promoted", "PROMOTED", "promotions", [1], "",
     "RANKED UP WITH THE BRIDGE RUNNING", "Rank up in anything with the Bridge running."),
    ("chatter", "CHATTERBOX", "questions", [10, 100, 1000], "QUESTIONS",
     "ASKED THE AI {n} QUESTIONS", "Ask the AI {n} questions with push to talk (AI Co-Pilot)."),
    ("graveyard", "GRAVEYARD SHIFT", "graveyard", [1], "",
     "FLEW BETWEEN 2 AND 5 AM", "Fly between 2 and 5 in the morning with the Bridge running."),
]
SECRETS = {"lostcargo", "rebuy"}             # show as ??? until found
ROMAN = ["", "I", "II", "III", "IV", "V"]
NOTES = {"decorated": "decor_clicks", "lostcargo": "lost_cargo"}   # things the screen reports


def _num(n):
    n = int(n)
    if n >= 1_000_000_000 and n % 1_000_000_000 == 0:
        return f"{n // 1_000_000_000}B"
    if n >= 1_000_000 and n % 1_000_000 == 0:
        return f"{n // 1_000_000}M"
    return f"{n:,}"


class Achievements:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.lock = threading.Lock()
        self.counts: dict = {}
        self.earned: dict = {}          # family key -> {"level": n, "at": epoch}
        self.serial = 0                 # goes up on every new level
        self.last = {}                  # the newest unlock, for the screen and the voice
        self.dirty = False
        self.saved_at = 0.0
        self.hours_mark = None
        self.started = time.monotonic()
        self._load()

    # ---------------------------------------------------------------- storage
    def _load(self):
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            self.counts = {str(k): float(v) for k, v in dict(data.get("counts") or {}).items()}
            self.earned = {str(k): dict(v) for k, v in dict(data.get("earned") or {}).items() if isinstance(v, dict)}
        except Exception:
            pass

    def save(self, force=False):
        with self.lock:
            if not self.dirty or (not force and time.time() - self.saved_at < 20):
                return
            data = {"version": 1, "counts": self.counts, "earned": self.earned}
            self.dirty = False
            self.saved_at = time.time()
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(data, indent=1), encoding="utf-8")
            tmp.replace(self.path)
        except Exception:
            pass

    # ---------------------------------------------------------------- counting
    def add(self, metric, amount=1.0):
        if not amount or amount < 0:
            return
        with self.lock:
            self.counts[metric] = float(self.counts.get(metric, 0.0)) + float(amount)
            self.dirty = True
            self._check()

    def _check(self):
        for key, name, metric, levels, _u, _did, _todo in FAMILIES:
            have = float(self.counts.get(metric, 0.0))
            level = sum(1 for t in levels if have >= t)
            old = int((self.earned.get(key) or {}).get("level", 0))
            if level > old:
                self.earned[key] = {"level": level, "at": time.time()}
                self.serial += 1
                self.last = {"key": key, "level": level, "name": self._name(key, level, len(levels)),
                             "serial": self.serial}
                self.dirty = True
                self.saved_at = 0.0      # save soon

    @staticmethod
    def _name(name_or_key, level, nlevels):
        name = next((f[1] for f in FAMILIES if f[0] == name_or_key), name_or_key)
        return name + (" " + ROMAN[level] if nlevels > 1 and level > 0 else "")

    def on_event(self, e: dict):
        """A live journal event (never the replay of old logs at startup)."""
        ev = e.get("event")
        try:
            # only fresh events: a journal re-read never counts twice
            from datetime import datetime, timezone
            ts = datetime.strptime(str(e.get("timestamp") or ""), "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
            if abs((datetime.now(timezone.utc) - ts).total_seconds()) > 180:
                return
        except Exception:
            return
        try:
            if ev == "Docked":
                self.add("dockings")
            elif ev == "FSDJump":
                self.add("jumps")
                self.add("ly", float(e.get("JumpDist") or 0))
            elif ev == "MissionCompleted":
                self.add("missions")
            elif ev == "MiningRefined":
                self.add("mined_t")
            elif ev == "MarketSell":
                count = int(e.get("Count") or 0)
                profit = int(e.get("TotalSale") or 0) - int(e.get("AvgPricePaid") or 0) * count
                if profit > 0:
                    self.add("trade_profit", profit)
            elif ev == "FuelScoop":
                self.add("scooped_t", float(e.get("Scooped") or 0))
            elif ev == "JetConeBoost":
                self.add("neutron")
            elif ev == "EscapeInterdiction":
                self.add("escaped")
            elif ev == "Scanned":
                self.add("scanned")
            elif ev == "MaterialCollected":
                self.add("mats", int(e.get("Count") or 1))
            elif ev == "DockingDenied":
                self.add("denied")
            elif ev == "HeatWarning":
                self.add("heat")
            elif ev == "Died":
                self.add("died")
            elif ev == "Bounty":
                self.add("bounties")
            elif ev in ("MultiSellExplorationData", "SellExplorationData"):
                self.add("explore_cr", int(e.get("TotalEarnings") or e.get("BaseValue") or 0))
            elif ev == "Scan" and e.get("WasDiscovered") is False:
                self.add("discoveries")
            elif ev == "EngineerCraft":
                self.add("crafts")
            elif ev == "Promotion":
                self.add("promotions")
            elif ev == "ColonisationSystemClaim":
                self.add("colony_claims")
            elif ev == "ColonisationContribution":
                t = sum(int((c or {}).get("Amount") or 0) for c in (e.get("Contributions") or []) if isinstance(c, dict))
                self.add("colony_t", t)
        except Exception:
            pass

    def tick(self, elite_running: bool):
        """Called often (each snapshot). Bridge hours only grow while Elite runs."""
        now = time.monotonic()
        last, self.hours_mark = self.hours_mark, now
        # WELCOME ABOARD: a little after startup, so the screen is up to show it
        if not self.counts.get("welcome") and now - self.started > 20:
            self.add("welcome")
            self.save(force=True)
        if elite_running and last is not None:
            dt = now - last
            if 0 < dt <= 10:                       # a long gap is a sleep or a stall: don't count it
                self.add("hours", dt / 3600.0)
            if 2 <= time.localtime().tm_hour < 5 and not self.counts.get("graveyard"):
                self.add("graveyard")
        self.save()

    def note(self, key):
        metric = NOTES.get(str(key or ""))
        if metric:
            with self.lock:
                if self.counts.get(metric, 0) >= 1:
                    return
            self.add(metric)
            self.save(force=True)

    # ---------------------------------------------------------------- for the screen
    def snapshot(self):
        out = []
        with self.lock:
            for key, name, metric, levels, unit, did, todo in FAMILIES:
                have = float(self.counts.get(metric, 0.0))
                level = int((self.earned.get(key) or {}).get("level", 0))
                n = len(levels)
                nxt = levels[level] if level < n else None
                shown = max(1, level)
                secret = key in SECRETS and level == 0
                if level > 0:
                    how = did.format(n=_num(levels[level - 1]))
                    if nxt is not None:
                        how += f" // NEXT: {ROMAN[level + 1]} AT {_num(nxt)}{(' ' + unit) if unit else ''}"
                else:
                    how = todo.format(n=_num(levels[0]))
                if nxt is not None and unit and not secret:
                    how += f" ({_num(int(have))} SO FAR)"
                tier = "gold" if n == 1 else (["silver", "gold"] if n == 2 else ["bronze", "silver", "gold"])[min(shown, n) - 1]
                out.append({
                    "key": "ach_" + key, "family": key, "kind": "achievement",
                    "name": "???" if secret else self._name(key, level, n) if level else name,
                    "level": level, "levels": n,
                    "art": "hex_secret_gold.svg" if secret else f"hex_{key}_{tier}.svg",
                    "how": how, "earned": level > 0,
                })
            return {"patches": out, "unlockSerial": self.serial, "last": dict(self.last),
                    "earnedCount": sum(1 for p in out if p["earned"])}
