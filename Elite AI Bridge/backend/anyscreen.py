"""ANY SCREEN: the Bridge's command deck in a browser on another device on your home network.

A second, separate web server (the Bridge's own 127.0.0.1 server is untouched). OFF by default.

Safety rules (see claude/any-screen-plan.md):
- Only private home-network (and loopback) addresses may connect; everything else is refused.
- A device pairs once with a 6-digit code (changes every 5 minutes and after every pairing) and then
  carries a long random cookie. Only a hash of that cookie is stored. FORGET / FORGET ALL / OFF end it.
- Remote devices can only send a short list of flight, navigation and combat keys. Never settings,
  API keys, files, control binding or shutdown. Keys are passed to the Bridge's own /command endpoint,
  so they go through exactly the same checks as a key pressed on the desktop.
- Only flight, navigation and combat state is sent to the device (no AI, setup, voice or file paths).
- The Host header must be an IP address or localhost (stops DNS-rebinding pages), and a browser POST
  must come from the same origin.
"""
from __future__ import annotations

import hashlib
import hmac
import ipaddress
import json
import os
import secrets
import socket
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable

ANYSCREEN_VERSION = "1"
DEFAULT_PORT = 8642
CODE_LIFETIME_S = 300.0
COOKIE_NAME = "eab_any"
COOKIE_MAX_AGE = 400 * 24 * 3600
MAX_DEVICES = 12
MAX_STREAMS = 8
LIVE_INTERVAL_S = 0.25
LIVE_HEARTBEAT_S = 5.0     # v126: was 15 s (the deck calls the link lost after 20 s without a word)
PAIR_FAILS_PER_IP = 5            # wrong codes from one address ...
PAIR_FAIL_WINDOW_S = 600.0       # ... within 10 minutes blocks that address for the window
PAIR_FAILS_ROTATE = 20           # this many wrong codes in total makes a new code
KEY_BURST = 10                   # keys per device ...
KEY_BURST_WINDOW_S = 2.0         # ... per 2 seconds (CANCEL is never limited)
LAYOUT_MAX_BYTES = 8192

# command -> allowed extra fields {name: max length}. The Bridge's own /command checks the values again.
# v146: optional fields a phone command may carry (passed through only when present and clean)
REMOTE_OPTIONAL = {"nav_plot": {"station": 120, "purpose": 80}}

REMOTE_COMMANDS: dict[str, dict[str, int]] = {
    # flight deck
    "dock": {}, "launch": {}, "clear": {}, "cancel": {}, "deck_boost": {},
    "station_refuel": {}, "station_repair": {}, "station_rearm": {},
    # navigation
    "nav_plot": {"destination": 160}, "nav_memory_plot": {"slot": 32},
    # combat
    "combat_best_target": {}, "combat_powerplant": {}, "combat_toggle_subsystem": {},
    "combat_toggle_pips": {}, "combat_egress": {}, "combat_firegroup_next": {},
    "combat_fighter_1": {}, "combat_fighter_2": {}, "combat_fighter_recall": {},
    "combat_wing_target_1": {}, "combat_wing_target_2": {}, "combat_wing_target_3": {},
    "combat_navlock_1": {}, "combat_navlock_2": {}, "combat_navlock_3": {},
    # colony (v126): DELIVER and the supply search behind NEXT STEP (plots use nav_plot)
    "colony_deliver": {}, "colonization_supply_search": {"commodity": 180, "quantity": 20},
    # trade (v132): FIND BEST TRADE and picking a row from its list (the engine checks the numbers)
    "trade_best_search": {"max_start_ly": 8, "max_leg_ly": 8, "max_ls": 8, "min_runs": 8},
    "trade_best_use_index": {"index": 4},
}

# state sent to devices: exact keys and key prefixes; anything else stays on the PC
STATE_KEYS = {
    "connected", "bridgeState", "bridgeMessage", "bridgeLevel", "gameState", "system", "station",
    "destination", "commander", "pilotPlace", "pips", "cargo", "cargoUsed", "cargoCapacity",
    "recentEvents", "eliteTelemetryState", "eliteControlsReady", "eliteControlReason", "controlOwner",
    "commandOutcome", "serviceOutcome", "egressPhase", "integrationVersion", "backendVersion",
    # v131: TRADE page (named keys only; the big best/route/market lists stay on the PC)
    "tradeCommodity", "tradeBuySystem", "tradeBuyStation", "tradeSellSystem", "tradeSellStation",
    "tradeEstimatedProfitCycle", "tradePlannedCargo", "tradeLoopEnabled", "tradeLoopStatus",
    "tradeRunTargetCycles", "tradeRunCompletedCycles", "tradeTripProfit", "tradeTripCycles",
    "tradeTripTons", "tradeLedgerRows", "tradeStolenAboard",
    # v132: best trades list (a short list of dicts) and the market where you're docked
    "tradeBestRows", "tradeBestBusy", "tradeBestStatus", "tradeMarketStation", "tradeMarketSystem",
    "tradeMarketBuy", "tradeMarketSell", "tradeMarketStock", "tradeMarketDemand",
}
STATE_PREFIXES = ("ship", "fsd", "nav", "route", "combat", "nextStar", "hull", "fuel", "shield",
                  "gear", "hardpoints", "alert", "scoop", "docking", "colonization")   # v126: colonization
STATE_DENY_PARTS = ("dir", "path", "file", "api", "token", "secret", "password")

LAYOUT_IDS = {"simple", "split", "command", "grid", "fulldeck", "colony", "flying", "combat", "route", "trade"}   # v126 colony, v128 setups
EFFECTS = {"on", "low", "off"}          # v102: each device's EFFECTS, kept here (not in the browser)
ORIENTATIONS = {"landscape", "portrait"}

STATIC_TYPES = {
    ".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8", ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".webp": "image/webp",
    ".ttf": "font/ttf", ".woff2": "font/woff2", ".ico": "image/x-icon",
}


class _QuietServer(ThreadingHTTPServer):
    """A phone dropping off Wi-Fi mid-request is normal; don't print tracebacks for it."""
    daemon_threads = True

    def handle_error(self, request, client_address):
        return


def filter_state(snap: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k, v in (snap or {}).items():
        low = k.lower()
        if any(p in low for p in STATE_DENY_PARTS):
            continue
        if k in STATE_KEYS or k.startswith(STATE_PREFIXES):
            out[k] = v
    return out


def address_allowed(addr: str) -> bool:
    """Home-network or loopback addresses only."""
    try:
        ip = ipaddress.ip_address((addr or "").split("%", 1)[0])
    except ValueError:
        return False
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    if ip.is_loopback:
        return True
    if isinstance(ip, ipaddress.IPv4Address):
        if ip in ipaddress.ip_network("100.64.0.0/10"):   # carrier-grade NAT / mesh VPNs: not "home"
            return False
        return ip.is_private and not ip.is_multicast and not ip.is_unspecified
    return ip.is_private and not ip.is_multicast  # IPv6 unique-local / link-local


def host_header_ok(host: str) -> bool:
    """Host must be an IP literal or localhost (a DNS name pointing at the PC is refused)."""
    h = (host or "").strip()
    if not h:
        return False
    if h.startswith("["):
        name = h[1:].split("]", 1)[0]
    else:
        name = h.rsplit(":", 1)[0] if h.count(":") == 1 else h
    if name.lower() == "localhost":
        return True
    try:
        ipaddress.ip_address(name)
        return True
    except ValueError:
        return False


def lan_addresses() -> list[str]:
    """Candidate home-network IPv4 addresses of this PC, best first."""
    found: list[str] = []
    try:  # the adapter that carries the default route (no packet is sent)
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect(("192.0.2.1", 9))
            found.append(s.getsockname()[0])
        finally:
            s.close()
    except OSError:
        pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            found.append(info[4][0])
    except OSError:
        pass
    seen: list[str] = []
    for a in found:
        if a not in seen and address_allowed(a) and not a.startswith("127."):
            seen.append(a)

    def rank(a: str) -> int:
        if a.startswith("192.168."):
            return 0
        if a.startswith("10."):
            return 1
        return 2  # 172.16-31: often Hyper-V / WSL / Docker, so last
    keep_first = seen[:1] if seen and rank(seen[0]) < 2 else []
    rest = sorted([a for a in seen if a not in keep_first], key=rank)
    return keep_first + rest


def device_name(user_agent: str) -> str:
    ua = user_agent or ""
    dev = ("IPAD" if "iPad" in ua else "IPHONE" if "iPhone" in ua else "ANDROID" if "Android" in ua
           else "MAC" if "Macintosh" in ua else "WINDOWS PC" if "Windows" in ua else "LINUX" if "Linux" in ua
           else "DEVICE")
    br = ("EDGE" if "Edg/" in ua else "FIREFOX" if "Firefox/" in ua else "CHROME" if ("Chrome/" in ua or "CriOS" in ua)
          else "SAFARI" if "Safari/" in ua else "BROWSER")
    return f"{dev} // {br}"


def validate_layout(data: Any) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise ValueError("layout must be an object")
    if len(json.dumps(data)) > LAYOUT_MAX_BYTES:
        raise ValueError("layout too large")
    orient = str(data.get("orientation") or "").lower()
    if orient not in ORIENTATIONS:
        raise ValueError("orientation must be landscape or portrait")
    layout = str(data.get("layout") or "").lower()
    if layout not in LAYOUT_IDS:
        raise ValueError("unknown layout")
    slots_in = data.get("slots") or {}
    if not isinstance(slots_in, dict) or len(slots_in) > 12:
        raise ValueError("bad slots")
    slots: dict[str, str] = {}
    for k, v in slots_in.items():
        k, v = str(k), str(v or "")
        if not (0 < len(k) <= 16 and k.replace("_", "").isalnum()) or len(v) > 32 or (v and not v.replace("_", "").isalnum()):
            raise ValueError("bad slot entry")
        slots[k] = v
    keys_in = data.get("keys") or []
    if not isinstance(keys_in, list) or len(keys_in) > 6:
        raise ValueError("bad key banks")
    keys = [str(x) for x in keys_in]
    if any(not (0 < len(x) <= 32 and x.replace("_", "").isalnum()) for x in keys):
        raise ValueError("bad key bank")
    return {"orientation": orient, "layout": layout, "slots": slots, "keys": keys}


class AnyScreen:
    def __init__(self, *, data_dir: Path, web_dir: Path, skin_dir: Path,
                 get_state: Callable[[], dict[str, Any]], local_port: int, local_token: str,
                 log: Callable[[str], None] = print, port: int = DEFAULT_PORT):
        self.data_dir = Path(data_dir)
        self.web_dir = Path(web_dir)
        self.skin_dir = Path(skin_dir)
        self.get_state = get_state
        self.local_port = int(local_port)
        self.local_token = local_token
        self.log = log
        self.port = int(port)
        self.store_path = self.data_dir / "anyscreen.json"
        self.lock = threading.RLock()
        self.httpd: ThreadingHTTPServer | None = None
        self.error = ""
        self.code = ""
        self.code_expires = 0.0
        self.fails_total = 0
        self.ip_fails: dict[str, list[float]] = {}
        self.key_times: dict[str, list[float]] = {}
        self.streams = 0
        self.store = self._load()
        self._logged: dict[str, float] = {}
        self._net_cache: tuple[float, str] = (0.0, "")

    def log_once(self, key: str, text: str, every_s: float = 600.0) -> None:
        now = time.time()
        if now - self._logged.get(key, 0.0) >= every_s:
            self._logged[key] = now
            self.log(text)

    # ---- persistence -------------------------------------------------------------------------
    def _load(self) -> dict[str, Any]:
        try:
            data = json.loads(self.store_path.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("devices"), dict):
                data.setdefault("enabled", False)
                return data
        except Exception:
            pass
        return {"version": 1, "enabled": False, "devices": {}}

    def _save(self) -> None:
        with self.lock:
            self.data_dir.mkdir(parents=True, exist_ok=True)
            tmp = self.store_path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.store, indent=1), encoding="utf-8")
            os.replace(tmp, self.store_path)

    # ---- on / off ----------------------------------------------------------------------------
    @property
    def running(self) -> bool:
        return self.httpd is not None

    def start(self) -> bool:
        with self.lock:
            if self.httpd is not None:
                return True
            try:
                httpd = _QuietServer(("0.0.0.0", self.port), self._handler_class())
            except OSError as exc:
                self.error = f"port {self.port} is busy or blocked ({exc.strerror or exc})"
                self.log(f"ANYSCREEN could not start: {self.error}")
                return False
            httpd.daemon_threads = True
            self.httpd = httpd
            self.error = ""
            self.new_code()
        threading.Thread(target=httpd.serve_forever, name="AnyScreen-HTTP", daemon=True).start()
        self.log(f"ANYSCREEN on | port {self.port} | {', '.join(lan_addresses()) or 'no home-network address found'}")
        return True

    def stop(self) -> None:
        with self.lock:
            httpd, self.httpd = self.httpd, None
            self.code = ""
        if httpd is not None:
            try:
                httpd.shutdown()
                httpd.server_close()
            except Exception:
                pass
            self.log("ANYSCREEN off")

    def set_enabled(self, on: bool) -> bool:
        with self.lock:
            self.store["enabled"] = bool(on)
            if not on:
                # turning ANY SCREEN off ends every session (and deletes what each device saved)
                self.store["devices"] = {}
                self.key_times.clear()
            self._save()
        if on:
            return self.start()
        self.stop()
        return True

    def start_if_enabled(self) -> None:
        if self.store.get("enabled"):
            self.start()

    # ---- pairing -----------------------------------------------------------------------------
    def new_code(self) -> str:
        with self.lock:
            self.code = f"{secrets.randbelow(1_000_000):06d}"
            self.code_expires = time.time() + CODE_LIFETIME_S
            self.fails_total = 0
            return self.code

    def current_code(self) -> str:
        with self.lock:
            if self.running and (not self.code or time.time() >= self.code_expires):
                self.new_code()
            return self.code

    def _ip_blocked(self, ip: str) -> bool:
        now = time.time()
        fails = [t for t in self.ip_fails.get(ip, []) if now - t < PAIR_FAIL_WINDOW_S]
        self.ip_fails[ip] = fails
        return len(fails) >= PAIR_FAILS_PER_IP

    def try_pair(self, code: str, ip: str, user_agent: str) -> tuple[str, str]:
        """Returns (token, "") on success or ("", reason)."""
        with self.lock:
            if not self.running:
                return "", "off"
            if self._ip_blocked(ip):
                self.log_once("blocked " + ip, f"ANYSCREEN {ip} blocked for 10 minutes after 5 wrong codes")
                return "", "too many wrong codes, wait 10 minutes"
            good = self.current_code()
            if not (isinstance(code, str) and len(code) == 6 and code.isdigit() and hmac.compare_digest(code, good)):
                self.ip_fails.setdefault(ip, []).append(time.time())
                self.fails_total += 1
                self.log_once("wrong " + ip, f"ANYSCREEN wrong or old pairing code from {ip} ({device_name(user_agent)})", 60.0)
                if self.fails_total >= PAIR_FAILS_ROTATE:
                    self.new_code()
                return "", "wrong or old code"
            devices = self.store["devices"]
            if len(devices) >= MAX_DEVICES:
                return "", f"{MAX_DEVICES} devices already paired, forget one in the Bridge first"
            token = secrets.token_urlsafe(32)
            dev_id = secrets.token_hex(6)
            name = device_name(user_agent)
            devices[dev_id] = {"hash": hashlib.sha256(token.encode()).hexdigest(), "name": name,
                               "created": time.time(), "last_seen": time.time(), "layouts": {}}
            self.ip_fails.pop(ip, None)
            self._save()
            self.new_code()  # a code works once
        self.log(f"ANYSCREEN paired {name} from {ip}")
        return token, ""

    def device_for(self, token: str) -> tuple[str, dict[str, Any]] | None:
        if not token:
            return None
        h = hashlib.sha256(token.encode()).hexdigest()
        with self.lock:
            for dev_id, dev in self.store["devices"].items():
                if hmac.compare_digest(dev.get("hash", ""), h):
                    return dev_id, dev
        return None

    def forget(self, dev_id: str) -> bool:
        with self.lock:
            dev = self.store["devices"].pop(dev_id, None)
            if dev is None:
                return False
            # v102: nothing of a forgotten device is kept (its layouts and EFFECTS go with it)
            self.key_times.pop(dev_id, None)
            self._save()
        self.log(f"ANYSCREEN forgot {dev.get('name')}")
        return True

    def forget_all(self) -> None:
        with self.lock:
            self.store["devices"] = {}
            self.key_times.clear()
            self._save()
        self.log("ANYSCREEN forgot all devices")

    def network_category(self) -> str:
        """PUBLIC / PRIVATE / DOMAIN for the network the Bridge is on (Windows only). Returns the last
        known value at once and refreshes it in the background at most once a minute (PowerShell is slow)."""
        now = time.time()
        if now - self._net_cache[0] >= 60.0 and os.name == "nt" and not getattr(self, "_net_busy", False):
            self._net_busy = True
            self._net_cache = (now, self._net_cache[1])
            threading.Thread(target=self._net_refresh, name="AnyScreen-Net", daemon=True).start()
        return self._net_cache[1]

    def _net_refresh(self) -> None:
        cat = ""
        try:
            import subprocess
            r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command",
                                "(Get-NetConnectionProfile | Select-Object -ExpandProperty NetworkCategory) -join ','"],
                               capture_output=True, text=True, timeout=15, creationflags=0x08000000)
            cats = {c.strip().upper() for c in (r.stdout or "").split(",") if c.strip()}
            if "PUBLIC" in cats:
                cat = "PUBLIC"
            elif "PRIVATE" in cats:
                cat = "PRIVATE"
            elif any("DOMAIN" in c for c in cats):
                cat = "DOMAIN"
        except Exception:
            cat = ""
        self._net_cache = (time.time(), cat)
        self._net_busy = False
        if cat == "PUBLIC":
            self.log_once("public", "ANYSCREEN Windows has this network set to Public: other devices are blocked until it is Private")

    def status(self) -> dict[str, Any]:
        net = self.network_category() if self.running else ""
        with self.lock:
            addrs = lan_addresses() if self.running else []
            code = self.current_code() if self.running else ""
            url = f"http://{addrs[0]}:{self.port}" if addrs else ""
            return {
                "enabled": bool(self.store.get("enabled")), "running": self.running, "error": self.error,
                "port": self.port, "addresses": addrs, "url": url,
                "network": net,
                "pairUrl": f"{url}/pair?code={code}" if url and code else "",
                "code": code, "codeSecondsLeft": max(0, int(self.code_expires - time.time())) if code else 0,
                "devices": [{"id": k, "name": v.get("name"), "lastSeen": v.get("last_seen", 0),
                             "live": bool(v.get("live")), "effects": v.get("effects") or "on",
                             "layouts": {o: str((lay or {}).get("layout") or "") for o, lay in (v.get("layouts") or {}).items()}}
                            for k, v in self.store["devices"].items()],
            }

    # ---- keys --------------------------------------------------------------------------------
    def _key_allowed_now(self, dev_id: str, command: str) -> bool:
        if command == "cancel":
            return True
        now = time.time()
        times = [t for t in self.key_times.get(dev_id, []) if now - t < KEY_BURST_WINDOW_S]
        if len(times) >= KEY_BURST:
            self.key_times[dev_id] = times
            return False
        times.append(now)
        self.key_times[dev_id] = times
        return True

    def send_key(self, dev_id: str, dev_name: str, data: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        command = str(data.get("command") or "").strip().lower()
        spec = REMOTE_COMMANDS.get(command)
        if spec is None:
            return 403, {"ok": False, "error": "that key is not available on remote screens"}
        body: dict[str, Any] = {"command": command, "source": "anyscreen"}   # v103: logged as ANY SCREEN
        for field, max_len in spec.items():
            val = str(data.get(field) or "").strip()
            if not val or len(val) > max_len or any(ord(ch) < 32 for ch in val):
                return 400, {"ok": False, "error": f"valid {field} required"}
            body[field] = val
        for field, max_len in REMOTE_OPTIONAL.get(command, {}).items():      # v146: optional extras
            val = str(data.get(field) or "").strip()
            if val and len(val) <= max_len and not any(ord(ch) < 32 for ch in val):
                body[field] = val
        with self.lock:
            if not self._key_allowed_now(dev_id, command):
                return 429, {"ok": False, "error": "too many keys, slow down"}
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.local_port}/command", data=json.dumps(body).encode("utf-8"), method="POST",
            headers={"X-Bridge-Token": self.local_token, "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=4) as r:
                status, payload = r.status, json.loads(r.read().decode("utf-8") or "{}")
        except urllib.error.HTTPError as exc:
            try:
                payload = json.loads(exc.read().decode("utf-8") or "{}")
            except Exception:
                payload = {"ok": False}
            status = exc.code
        except Exception as exc:
            return 503, {"ok": False, "error": f"Bridge not answering ({exc})"}
        self.log(f"REMOTE KEY {command} from {dev_name}" + ("" if status < 300 else f" | refused {status}"))
        return status, payload

    # ---- http --------------------------------------------------------------------------------
    def _handler_class(self):
        host = self

        class Handler(BaseHTTPRequestHandler):
            server_version = "EliteAIBridgeAnyScreen/" + ANYSCREEN_VERSION
            protocol_version = "HTTP/1.1"

            def log_message(self, fmt: str, *args):
                return

            # -- helpers
            def _send(self, status: int, body: bytes, ctype: str, extra: dict[str, str] | None = None):
                self.send_response(status)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("X-Frame-Options", "DENY")
                self.send_header("Referrer-Policy", "no-referrer")
                for k, v in (extra or {}).items():
                    self.send_header(k, v)
                self.end_headers()
                if self.command != "HEAD":
                    self.wfile.write(body)

            def _json(self, status: int, payload: dict[str, Any], extra: dict[str, str] | None = None):
                self._send(status, json.dumps(payload, separators=(",", ":")).encode("utf-8"),
                           "application/json; charset=utf-8", extra)

            def _client_ok(self) -> bool:
                ip = self.client_address[0]
                if not address_allowed(ip):
                    host.log_once("outside " + ip, f"ANYSCREEN refused {ip}: not a home-network address")
                    self._json(403, {"ok": False, "error": "home network only"})
                    return False
                if not host_header_ok(self.headers.get("Host", "")):
                    host.log_once("host " + ip, f"ANYSCREEN refused {ip}: opened by a name, not the IP address")
                    self._json(403, {"ok": False, "error": "open the Bridge by its IP address"})
                    return False
                return True

            def _origin_ok(self) -> bool:
                origin = self.headers.get("Origin")
                if not origin:
                    return True  # non-browser client or same-origin navigation
                try:
                    return urllib.parse.urlsplit(origin).netloc == self.headers.get("Host", "")
                except Exception:
                    return False

            def _token(self) -> str:
                for part in (self.headers.get("Cookie") or "").split(";"):
                    k, _, v = part.strip().partition("=")
                    if k == COOKIE_NAME:
                        return v
                return ""

            def _device(self):
                found = host.device_for(self._token())
                if found:
                    with host.lock:
                        found[1]["last_seen"] = time.time()
                return found

            def _cookie(self, token: str) -> dict[str, str]:
                return {"Set-Cookie": f"{COOKIE_NAME}={token}; Max-Age={COOKIE_MAX_AGE}; Path=/; HttpOnly; SameSite=Strict"}

            def _body(self) -> dict[str, Any] | None:
                try:
                    length = int(self.headers.get("Content-Length", "0") or 0)
                    if length > 16384:
                        raise ValueError("too large")
                    data = json.loads((self.rfile.read(length) if length else b"{}").decode("utf-8") or "{}")
                    if not isinstance(data, dict):
                        raise ValueError("JSON object required")
                    return data
                except Exception as exc:
                    self._json(400, {"ok": False, "error": str(exc)})
                    return None

            def _static(self, path: str):
                maps = (("/assets/fonts/", host.skin_dir / "fonts"), ("/assets/tex/", host.skin_dir / "textures"),
                        ("/assets/patches/", host.skin_dir / "patches"), ("/", host.web_dir))
                for prefix, root in maps:
                    if path.startswith(prefix):
                        rel = path[len(prefix):] or "index.html"
                        try:
                            target = (root / urllib.parse.unquote(rel)).resolve()
                            target.relative_to(root.resolve())
                        except Exception:
                            break
                        ctype = STATIC_TYPES.get(target.suffix.lower())
                        if ctype and target.is_file():
                            self._send(200, target.read_bytes(), ctype)
                            return
                        break
                self._json(404, {"ok": False, "error": "not found"})

            # -- routes
            def do_GET(self):
                if not self._client_ok():
                    return
                parts = urllib.parse.urlsplit(self.path)
                path = parts.path
                if path == "/pair":
                    code = (urllib.parse.parse_qs(parts.query).get("code") or [""])[0]
                    if code:
                        token, why = host.try_pair(code, self.client_address[0], self.headers.get("User-Agent", ""))
                        if token:
                            self._send(303, b"", "text/plain", {**self._cookie(token), "Location": "/"})
                            return
                        loc = "/?pair=" + urllib.parse.quote(why)
                        self._send(303, b"", "text/plain", {"Location": loc})
                        return
                    self._send(303, b"", "text/plain", {"Location": "/"})
                    return
                if path == "/api/me":
                    found = self._device()
                    self._json(200, {"ok": True, "paired": bool(found), "device": found[1]["name"] if found else "",
                                     "version": ANYSCREEN_VERSION})
                    return
                if path.startswith("/api/"):
                    found = self._device()
                    if not found:
                        self._json(401, {"ok": False, "error": "pair this device first"})
                        return
                    dev_id, dev = found
                    if path == "/api/state":
                        self._json(200, {"ok": True, "state": filter_state(host.get_state())})
                    elif path == "/api/live":
                        self._live(dev_id)
                    elif path == "/api/layout":
                        with host.lock:
                            self._json(200, {"ok": True, "layouts": dict(dev.get("layouts") or {}),
                                             "effects": dev.get("effects") or ""})
                    elif path == "/api/keys":
                        self._json(200, {"ok": True, "keys": sorted(REMOTE_COMMANDS)})
                    else:
                        self._json(404, {"ok": False, "error": "not found"})
                    return
                self._static(path)

            def do_HEAD(self):
                self.do_GET()

            def do_POST(self):
                if not self._client_ok():
                    return
                if not self._origin_ok():
                    self._json(403, {"ok": False, "error": "cross-site request refused"})
                    return
                path = urllib.parse.urlsplit(self.path).path
                data = self._body()
                if data is None:
                    return
                if path == "/api/pair":
                    token, why = host.try_pair(str(data.get("code") or ""), self.client_address[0],
                                               self.headers.get("User-Agent", ""))
                    if token:
                        self._json(200, {"ok": True}, self._cookie(token))
                    else:
                        self._json(403, {"ok": False, "error": why})
                    return
                found = self._device()
                if not found:
                    self._json(401, {"ok": False, "error": "pair this device first"})
                    return
                dev_id, dev = found
                if path == "/api/key":
                    status, payload = host.send_key(dev_id, dev.get("name", "device"), data)
                    self._json(status, payload)
                elif path == "/api/layout":
                    try:
                        lay = validate_layout(data)
                    except ValueError as exc:
                        self._json(400, {"ok": False, "error": str(exc)})
                        return
                    with host.lock:
                        dev.setdefault("layouts", {})[lay["orientation"]] = lay
                        host._save()
                    host.log(f"LAYOUT saved {dev.get('name', 'device')} | {lay['orientation']} | {lay['layout']}")
                    self._json(200, {"ok": True})
                elif path == "/api/effects":
                    fx = str(data.get("effects") or "").strip().lower()
                    if fx not in EFFECTS:
                        self._json(400, {"ok": False, "error": "effects must be on, low or off"})
                        return
                    with host.lock:
                        dev["effects"] = fx
                        host._save()
                    self._json(200, {"ok": True, "effects": fx})
                elif path == "/api/unpair":
                    host.forget(dev_id)
                    self._json(200, {"ok": True}, {"Set-Cookie": f"{COOKIE_NAME}=; Max-Age=0; Path=/; HttpOnly; SameSite=Strict"})
                else:
                    self._json(404, {"ok": False, "error": "not found"})

            def _live(self, dev_id: str):
                with host.lock:
                    if host.streams >= MAX_STREAMS:
                        self._json(503, {"ok": False, "error": "too many open screens"})
                        return
                    host.streams += 1
                    dev = host.store["devices"].get(dev_id)
                    if dev is not None:
                        dev["live"] = True
                try:
                    self.send_response(200)
                    self.send_header("Content-Type", "text/event-stream")
                    self.send_header("Cache-Control", "no-store")
                    self.send_header("X-Accel-Buffering", "no")
                    self.send_header("Connection", "close")
                    self.end_headers()
                    self.close_connection = True
                    last, last_sent = "", 0.0
                    while host.running:
                        with host.lock:
                            if dev_id not in host.store["devices"]:
                                self.wfile.write(b"event: unpaired\ndata: {}\n\n")
                                self.wfile.flush()
                                return
                        payload = json.dumps(filter_state(host.get_state()), separators=(",", ":"), default=str)
                        now = time.time()
                        if payload != last:
                            self.wfile.write(b"data: " + payload.encode("utf-8") + b"\n\n")
                            self.wfile.flush()
                            last, last_sent = payload, now
                        elif now - last_sent >= LIVE_HEARTBEAT_S:
                            # v126: a named event, not an SSE comment: a browser never shows comments to the page,
                            # so with Elite closed (state not changing) the deck thought the Bridge was gone
                            self.wfile.write(b"event: ping\ndata: {}\n\n")
                            self.wfile.flush()
                            last_sent = now
                        time.sleep(LIVE_INTERVAL_S)
                except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
                    pass
                finally:
                    with host.lock:
                        host.streams -= 1
                        dev = host.store["devices"].get(dev_id)
                        if dev is not None:
                            dev["live"] = False

        return Handler
