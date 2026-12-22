"""Last-resort market search from the Bridge's own data (v195).

While it runs, the Bridge listens to EDDN, the feed other players' game tools upload market and
journal data to. It already keeps every market it hears in eddn_market_cache.sqlite3, but that
file has no star positions, so it could only answer for your current system. This module:

  * remembers star positions (StarPos) from EDDN journal messages (jumps, locations, scans),
    from your own position and from any Spansh answer, in a `systems` table in the same file;
  * answers "where can I buy / sell X near Y" from that cache when eddb2, Ardent, EDData and
    Spansh all have nothing.

It is patchy by nature (only markets heard while the Bridge was running), so it comes last.
"""
import json
import math
import re
import threading
import time
import zlib
from datetime import datetime, timedelta, timezone

_CARRIER = re.compile(r"^[A-Z0-9]{3}-[A-Z0-9]{3}$")
# Only populated systems are kept (that's where markets are): about 20-30 thousand systems, a few MB.
# Explorer scans of empty systems would grow without limit, so those messages are skipped.
_POS_EVENTS = ("fsdjump", "location", "carrierjump")


def _key(name):
    return str(name or "").strip().lower()


class SystemPositions:
    """Star positions by system name. Kept in memory, written to the cache file every 30 s."""

    def __init__(self, conn, lock):
        self.conn, self.lock = conn, lock
        self.mem = {}
        self.dirty = {}
        self.flushed = time.time()
        with self.lock, self.conn:
            self.conn.execute("CREATE TABLE IF NOT EXISTS systems (name_key TEXT PRIMARY KEY, name TEXT, x REAL, y REAL, z REAL, seen_at REAL)")
            for k, n, x, y, z in self.conn.execute("SELECT name_key, name, x, y, z FROM systems"):
                self.mem[k] = (float(x), float(y), float(z))

    def add(self, name, pos):
        try:
            x, y, z = (float(pos[0]), float(pos[1]), float(pos[2]))
        except Exception:
            return
        k = _key(name)
        if not k:
            return
        if self.mem.get(k) != (x, y, z):
            self.mem[k] = (x, y, z)
            self.dirty[k] = (str(name), x, y, z)
        if self.dirty and time.time() - self.flushed > 30:
            self.flush()

    def flush(self):
        rows, self.dirty = list(self.dirty.items()), {}
        self.flushed = time.time()
        if not rows:
            return
        try:
            with self.lock, self.conn:
                self.conn.executemany("INSERT OR REPLACE INTO systems (name_key, name, x, y, z, seen_at) VALUES (?, ?, ?, ?, ?, ?)",
                                      [(k, v[0], v[1], v[2], v[3], time.time()) for k, v in rows])
        except Exception:
            pass

    def get(self, name):
        return self.mem.get(_key(name))

    def __len__(self):
        return len(self.mem)


_POSITIONS = {"store": None}
_POS_LOCK = threading.Lock()


def positions(cache):
    """The position store kept in the same SQLite file as the EDDN market cache."""
    with _POS_LOCK:
        if _POSITIONS["store"] is None and cache is not None:
            _POSITIONS["store"] = SystemPositions(cache.conn, cache.lock)
        return _POSITIONS["store"]


def note_packet(cache, packet):
    """Keep the star position from an EDDN journal message. Cheap; called for every message."""
    schema = str(packet.get("$schemaRef") or "").lower()
    if "/journal/" not in schema:
        return False
    msg = packet.get("message") or {}
    if str(msg.get("event") or "").lower() not in _POS_EVENTS:
        return False
    name, pos = msg.get("StarSystem"), msg.get("StarPos")
    if not name or not isinstance(pos, list) or len(pos) != 3:
        return False
    try:
        if int(msg.get("Population") or 0) <= 0:
            return False
    except Exception:
        return False
    store = positions(cache)
    if store is not None:
        store.add(name, pos)
        return True
    return False


def market_rows(cache, system, commodity_key, mode, min_volume=1, max_ly=50, max_days=7,
                exclude_carriers=True, origin=None, now=None):
    """Places to BUY (stock) or SELL (demand) one commodity near system, from the local EDDN cache,
    in the row shape MarketSearchEngine.search returns. Empty when the start system's position is unknown."""
    store = positions(cache)
    if store is None:
        return []
    if origin and all(v is not None for v in origin[:3]):
        here = (float(origin[0]), float(origin[1]), float(origin[2]))
        store.add(system, here)
    else:
        here = store.get(system)
    if here is None:
        return []
    buying = str(mode).upper() == "BUY"
    now = now or datetime.now(timezone.utc)
    cutoff = (now - timedelta(days=max(1, int(max_days or 7)))).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    col_price, col_vol = ("c.buy_price", "c.stock") if buying else ("c.sell_price", "c.demand")
    sql = (f"SELECT m.market_id, m.system_name, m.station_name, m.market_timestamp, c.buy_price, c.sell_price, {col_vol} "
           f"FROM commodities c JOIN markets m ON m.market_id = c.market_id "
           f"WHERE c.commodity_key = ? AND {col_price} > 0 AND {col_vol} >= ? AND (m.market_timestamp IS NULL OR m.market_timestamp >= ?)")
    with cache.lock:
        found = cache.conn.execute(sql, (commodity_key, max(1, int(min_volume or 1)), cutoff)).fetchall()
    rows = []
    for mid, sysname, station, ts, buy, sell, vol in found:
        if exclude_carriers and _CARRIER.match(str(station or "").upper()):
            continue
        pos = store.get(sysname)
        if pos is None:
            continue
        d = math.dist(here, pos)
        if d > float(max_ly or 50):
            continue
        price = int(buy if buying else sell)
        rows.append({
            "station": station, "system": sysname, "distance_ly": round(d, 2), "arrival_ls": None, "pad": "?",
            "volume": int(vol), "stock": int(vol), "infinite_volume": False,
            "price": price, "buy_price": int(buy or 0), "sell_price": int(sell or 0),
            "updated_at": ts, "station_type": "", "market_id": mid,
            "system_x": pos[0], "system_y": pos[1], "system_z": pos[2],
            "source": "LOCAL",
        })
    rows.sort(key=lambda r: r["distance_ly"])
    return rows


def listener_run(self, legacy):
    """EDDNListener._run from the engine, plus: journal messages give star positions.
    Same connection, same market handling; one extra call per message."""
    zmq = legacy.zmq
    while not self.stop_event.is_set():
        context = None
        socket = None
        try:
            self._set(status=f"Connecting to {legacy.EDDN_ENDPOINT}", connected=False)
            context = zmq.Context()
            socket = context.socket(zmq.SUB)
            socket.setsockopt(zmq.SUBSCRIBE, b"")
            socket.setsockopt(zmq.RCVTIMEO, 1000)
            socket.setsockopt(zmq.LINGER, 0)
            socket.connect(legacy.EDDN_ENDPOINT)
            self._set(status="Listening live", connected=True, last_error="")
            while not self.stop_event.is_set():
                try:
                    raw = socket.recv()
                except zmq.Again:
                    continue
                with self.lock:
                    self.total_messages += 1
                try:
                    packet = json.loads(zlib.decompress(raw).decode("utf-8"))
                except Exception as exc:
                    with self.lock:
                        self.decode_errors += 1
                        self.last_error = str(exc)
                    continue
                schema_ref = str(packet.get("$schemaRef") or "").lower()
                if "/commodity/" not in schema_ref:
                    try:
                        note_packet(self.cache, packet)
                    except Exception:
                        pass
                    continue
                stored, item_count = self.cache.upsert_packet(packet)
                message = packet.get("message") or {}
                if stored:
                    with self.lock:
                        self.commodity_messages += 1
                        self.last_market = (f"{message.get('stationName') or '?'} / "
                                            f"{message.get('systemName') or '?'} ({item_count} items)")
                        count = self.commodity_messages
                    if count % 10 == 0:
                        try:
                            markets, rows = self.cache.counts()
                            self._set(cached_markets=markets, cached_rows=rows)
                        except Exception:
                            pass
        except Exception as exc:
            self._set(status=f"Reconnect after error: {exc}", connected=False, last_error=str(exc))
            if self.stop_event.wait(3):
                break
        finally:
            if socket is not None:
                try:
                    socket.close(0)
                except Exception:
                    pass
            if context is not None:
                try:
                    context.term()
                except Exception:
                    pass
    try:
        store = positions(self.cache)
        if store is not None:
            store.flush()
    except Exception:
        pass
    self._set(status="Stopped", connected=False)


_OFTEN_ILLEGAL = {"narcotics", "slaves", "imperialslaves", "battleweapons", "personalweapons", "landmines",
                  "nonlethalweapons", "tobacco", "liquor", "wine", "beer", "combatstabilisers", "toxicwaste",
                  "nervedagents", "onionheadgammastrain", "unknownartefact", "thargoidbiologicalmatter"}


def best_pairs(cache, anchor, cargo, min_runs=1, max_start_ly=50, max_leg_ly=50, max_days=2,
               legal_only=True, exclude_carriers=True, origin=None, now=None, limit=100):
    """Find Routes ANY // BEST OVERALL from the local cache: for every commodity, the best buy station
    within max_start_ly of anchor and the best sell station within max_leg_ly of that buy station,
    both with enough stock / demand for min_runs loads. Same shape as the other best-trade sources."""
    store = positions(cache)
    if store is None:
        return []
    here = (tuple(float(v) for v in origin[:3]) if origin and all(v is not None for v in origin[:3]) else store.get(anchor))
    if here is None:
        return []
    need = max(1, int(cargo or 1)) * max(1, int(min_runs or 1))
    now = now or datetime.now(timezone.utc)
    cutoff = (now - timedelta(days=max(1, int(max_days or 2)))).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    sql = ("SELECT m.market_id, m.system_name, m.station_name, c.commodity_name, c.commodity_key, c.buy_price, c.sell_price, c.stock, c.demand "
           "FROM commodities c JOIN markets m ON m.market_id = c.market_id "
           "WHERE (m.market_timestamp IS NULL OR m.market_timestamp >= ?) AND ((c.buy_price > 0 AND c.stock >= ?) OR (c.sell_price > 0 AND c.demand >= ?))")
    with cache.lock:
        found = cache.conn.execute(sql, (cutoff, need, need)).fetchall()
    reach = float(max_start_ly or 50) + float(max_leg_ly or 50)
    buys, sells = {}, {}
    for mid, sysname, station, cname, ckey, buy, sell, stock, demand in found:
        if exclude_carriers and _CARRIER.match(str(station or "").upper()):
            continue
        if legal_only and ckey in _OFTEN_ILLEGAL:
            continue
        pos = store.get(sysname)
        if pos is None:
            continue
        d = math.dist(here, pos)
        if d > reach:
            continue
        row = {"market_id": mid, "system": sysname, "station": station, "pos": pos, "d": d}
        if buy and stock >= need and d <= float(max_start_ly or 50):
            buys.setdefault(ckey, []).append(dict(row, price=int(buy), volume=int(stock), name=cname))
        if sell and demand >= need:
            sells.setdefault(ckey, []).append(dict(row, price=int(sell), volume=int(demand), name=cname))
    pairs = []
    for ckey, blist in buys.items():
        slist = sells.get(ckey) or []
        best = None
        for b in blist:
            for s in slist:
                if s["market_id"] == b["market_id"] or s["price"] <= b["price"]:
                    continue
                leg = math.dist(b["pos"], s["pos"])
                if leg > float(max_leg_ly or 50):
                    continue
                profit_t = s["price"] - b["price"]
                cand = (profit_t, -b["d"], b, s, leg)
                if best is None or cand[:2] > best[:2]:
                    best = cand
        if best is None:
            continue
        profit_t, _, b, s, leg = best
        loads = min(b["volume"], s["volume"]) // max(1, int(cargo or 1))
        pairs.append({
            "commodity": b["name"],
            "buy": {"system": b["system"], "station": b["station"], "arrival_ls": None, "volume": b["volume"], "market_id": b["market_id"]},
            "sell": {"system": s["system"], "station": s["station"], "arrival_ls": None, "volume": s["volume"], "market_id": s["market_id"]},
            "buy_price": b["price"], "sell_price": s["price"], "profit_per_t": profit_t,
            "profit_per_load": profit_t * max(1, int(cargo or 1)),
            "sustainable_loads": int(loads), "start_ly": round(b["d"], 1), "leg_ly": round(leg, 1),
            "score": round(profit_t * max(1, int(cargo or 1)) / 1_000_000.0, 1),
            "rare_good": False, "known_prohibited": False, "source": "LOCAL",
        })
    pairs.sort(key=lambda p: (-p["profit_per_load"], p["start_ly"]))
    return pairs[:limit]


# ---- v198: keep the market cache file small ----
# The engine's EDDN market cache kept every market it ever heard and never deleted any; on the
# developer's PC it had reached 536 MB. Prices older than KEEP_DAYS are never used by a search
# (searches look back 7 to 14 days), so they are deleted, and the file is compacted so Windows
# gets the space back. Runs in the background a minute after start, then every 6 hours.
KEEP_DAYS = 30


def maintain(cache, keep_days=KEEP_DAYS, now=None, vacuum_over_mb=50):
    """Delete markets older than keep_days, then give the freed space back. Returns a short report."""
    now = now or datetime.now(timezone.utc)
    cutoff = (now - timedelta(days=keep_days)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    with cache.lock, cache.conn:
        old = [r[0] for r in cache.conn.execute(
            "SELECT market_id FROM markets WHERE COALESCE(market_timestamp, received_at) < ?", (cutoff,))]
        for i in range(0, len(old), 500):
            chunk = old[i:i + 500]
            marks = ",".join("?" * len(chunk))
            cache.conn.execute(f"DELETE FROM commodities WHERE market_id IN ({marks})", chunk)
            cache.conn.execute(f"DELETE FROM markets WHERE market_id IN ({marks})", chunk)
        # commodity rows whose market is gone (never cleaned before)
        cache.conn.execute("DELETE FROM commodities WHERE market_id NOT IN (SELECT market_id FROM markets)")
    with cache.lock:
        page = cache.conn.execute("PRAGMA page_size").fetchone()[0]
        free = cache.conn.execute("PRAGMA freelist_count").fetchone()[0] * page
        mode = cache.conn.execute("PRAGMA auto_vacuum").fetchone()[0]
        did = ""
        if free > vacuum_over_mb * 1024 * 1024:
            if mode != 2:
                # one full compaction, switching the file to give space back bit by bit from then on
                cache.conn.execute("PRAGMA auto_vacuum=INCREMENTAL")
                cache.conn.execute("VACUUM")
                did = "compacted"
            else:
                cache.conn.execute("PRAGMA incremental_vacuum")
                did = "space given back"
        elif mode == 2 and free:
            cache.conn.execute("PRAGMA incremental_vacuum")
        try:
            cache.conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        except Exception:
            pass
        left = cache.conn.execute("SELECT COUNT(*) FROM markets").fetchone()[0]
    return f"removed {len(old)} old markets, {left} kept" + (f", {did} ({free // (1024 * 1024)} MB)" if did else "")


def start_maintenance(cache, report=None, first_delay=60, every=6 * 3600):
    def run():
        time.sleep(first_delay)
        while True:
            try:
                msg = maintain(cache)
                if report:
                    report("Market cache // " + msg)
            except Exception as exc:
                if report:
                    report(f"Market cache tidy failed: {exc}")
            time.sleep(every)
    t = threading.Thread(target=run, daemon=True, name="MarketCacheTidy")
    t.start()
    return t
