"""Spansh trade planner as a backup source for Find Routes (Lab v191, 2026-12-21).

Ardent and EDData (the two market services the Bridge normally asks) both went down
around 2026-12-20, and EDData runs Ardent's software, so they fail together. Spansh
(spansh.co.uk, Gareth Harper) is separate software with its own data and needs no key.

Its trade planner works from a starting station: POST /api/trade/route returns a job,
GET /api/results/<job> returns hops (source station -> destination station, with the
best commodities for that hop). Each commodity on each hop becomes one Find Routes row
in the same shape the Ardent/EDData search makes (see _run_best_trade_search).
"""
import json
import math
import time
import urllib.parse
import urllib.request

BASE = "https://spansh.co.uk/api"
USER_AGENT = "Elite-AI-Bridge/2.1 (+https://eliteaibridge.com; coredynamicsdev@gmail.com)"

# Ship types (journal "Ship" values, lower case) that need a large pad.
LARGE_SHIPS = {
    "anaconda", "federation_corvette", "cutter", "belugaliner", "type9", "type9_military",
    "type10", "panthermkii", "type9heavy", "type10defender",
}


class SpanshError(RuntimeError):
    pass


def _request(url, data=None, timeout=20):
    body = urllib.parse.urlencode(data).encode("utf-8") if data is not None else None
    req = urllib.request.Request(url, data=body, method="POST" if body is not None else "GET",
                                 headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8", "replace") or "{}")
    except urllib.error.HTTPError as exc:
        try:
            msg = json.loads(exc.read().decode("utf-8", "replace") or "{}").get("error") or ""
        except Exception:
            msg = ""
        raise SpanshError(f"Spansh HTTP {exc.code}" + (f": {msg}" if msg else ""))
    except Exception as exc:
        raise SpanshError(f"Spansh did not answer: {type(exc).__name__}")


def plan(system, station, market_id=None, cargo=100, max_hop_ly=30, large_pad=False,
         planetary=True, prohibited=False, max_hops=6, max_price_age_s=172800,
         capital=10_000_000_000, wait_s=45, sleep=time.sleep):
    """Run one Spansh trade plan and return its hops (list of dicts)."""
    params = {
        "max_hops": str(int(max_hops)),
        "max_hop_distance": str(max(1, int(round(float(max_hop_ly or 30))))),
        "starting_capital": str(int(capital)),
        "max_cargo": str(max(1, int(cargo or 1))),
        "max_system_distance": "1000000",
        "max_price_age": str(int(max_price_age_s)),
        "requires_large_pad": "1" if large_pad else "0",
        "allow_prohibited": "1" if prohibited else "0",
        "allow_planetary": "1" if planetary else "0",
        "allow_player_owned": "0",
        "unique": "0",
        "permit": "0",
    }
    if market_id:
        params["starting_market_id"] = str(int(market_id))
    else:
        if not system or not station:
            raise SpanshError("Spansh needs a starting station")
        params["system"] = str(system)
        params["station"] = str(station)
    job = _request(BASE + "/trade/route", params).get("job")
    if not job:
        raise SpanshError("Spansh gave no job")
    deadline = time.time() + wait_s
    while time.time() < deadline:
        sleep(1.5)
        got = _request(BASE + "/results/" + urllib.parse.quote(str(job)))
        status = str(got.get("status") or "")
        if status == "ok":
            return list(got.get("result") or [])
        if status not in ("queued", "running", ""):
            raise SpanshError(f"Spansh job {status}: {got.get('error') or ''}".strip())
    raise SpanshError("Spansh took too long")


def _dist(a, b):
    try:
        return math.sqrt(sum((float(a[i]) - float(b[i])) ** 2 for i in range(3)))
    except Exception:
        return None


def hops_to_pairs(hops, cargo, origin_coords=None, max_ls=None):
    """Turn Spansh hops into Find Routes rows (dicts like the Ardent/EDData search makes)."""
    cargo = max(1, int(cargo or 1))
    pairs = []
    for hop in hops or []:
        src = hop.get("source") or {}
        dst = hop.get("destination") or {}
        try:
            src_ls = float(src.get("distance_to_arrival") or 0)
            dst_ls = float(dst.get("distance_to_arrival") or 0)
        except Exception:
            src_ls = dst_ls = 0.0
        if max_ls and (src_ls > float(max_ls) or dst_ls > float(max_ls)):
            continue
        start_ly = _dist(origin_coords, (src.get("x"), src.get("y"), src.get("z"))) if origin_coords else None
        for c in hop.get("commodities") or []:
            sc = c.get("source_commodity") or {}
            dc = c.get("destination_commodity") or {}
            try:
                buy, sell = int(sc.get("buy_price") or 0), int(dc.get("sell_price") or 0)
                supply, demand = int(sc.get("supply") or 0), int(dc.get("demand") or 0)
            except Exception:
                continue
            per_t = sell - buy
            if buy <= 0 or sell <= 0 or per_t <= 0:
                continue
            load = min(cargo, supply, demand) if supply and demand else cargo
            pairs.append({
                "commodity": str(c.get("name") or "?"),
                "buy": {"system": src.get("system"), "station": src.get("station"), "arrival_ls": src_ls,
                        "volume": supply, "market_id": src.get("market_id")},
                "sell": {"system": dst.get("system"), "station": dst.get("station"), "arrival_ls": dst_ls,
                         "volume": demand, "market_id": dst.get("market_id")},
                "buy_price": buy,
                "sell_price": sell,
                "profit_per_t": per_t,
                "profit_per_load": per_t * load,
                "sustainable_loads": (min(supply, demand) // cargo) if supply and demand else 0,
                "start_ly": round(start_ly, 1) if isinstance(start_ly, float) else None,
                "leg_ly": round(float(hop.get("distance") or 0), 1),
                "score": round(per_t * load / 10000.0, 1),
                "rare_good": False,
                "known_prohibited": False,
                "source": "SPANSH",
            })
    pairs.sort(key=lambda p: (-(p.get("profit_per_load") or 0), p.get("start_ly") or 0))
    # v192: a plan can visit the same leg twice; show each route once (nearest copy kept)
    seen, out = set(), []
    for p in pairs:
        key = (str(p["commodity"]).lower(), str(p["buy"].get("market_id") or p["buy"].get("station")),
               str(p["sell"].get("market_id") or p["sell"].get("station")))
        if key in seen:
            continue
        seen.add(key)
        out.append(p)
    return out


def is_construction_site(name):
    """Colony construction sites have no normal market to buy from (v192)."""
    n = str(name or "").lower()
    return "construction site" in n or n.startswith("$ext_panel_colonisationship") or "colonisation ship" in n


# ---- v193: named-commodity routes from Spansh's station search ---------------------------
# POST /api/stations/search with a market filter. Fleet carriers and settlements are left out
# by station type (carriers often show joke prices); prices older than max_age_s are left out.
STATION_TYPES = ["Coriolis Starport", "Orbis Starport", "Ocellus Starport", "Dodec Starport", "Outpost",
                 "Asteroid base", "Planetary Port", "Planetary Outpost", "Mega ship"]


def _station_search(reference_system, commodity, side, min_amount, max_ly, max_age_s, size=150):
    since = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - max_age_s))
    until = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() + 3600))
    body = {
        "filters": {
            "market": [{"name": commodity, side: {"value": [int(min_amount), 999999999], "comparison": "<=>"}}],
            "distance": {"min": "0", "max": str(int(max_ly))},
            "type": {"value": STATION_TYPES},
            "market_updated_at": {"value": [since, until], "comparison": "<=>"},
        },
        "sort": [{"distance": {"direction": "asc"}}],
        "size": int(size), "page": 0, "reference_system": reference_system,
    }
    req = urllib.request.Request(BASE + "/stations/search", data=json.dumps(body).encode("utf-8"), method="POST",
                                 headers={"User-Agent": USER_AGENT, "Accept": "application/json",
                                          "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            return list(json.loads(resp.read().decode("utf-8", "replace") or "{}").get("results") or [])
    except urllib.error.HTTPError as exc:
        raise SpanshError(f"Spansh HTTP {exc.code}")
    except Exception as exc:
        raise SpanshError(f"Spansh did not answer: {type(exc).__name__}")


def _market_row(station, commodity):
    want = str(commodity).strip().lower()
    for m in station.get("market") or []:
        if str(m.get("commodity") or "").strip().lower() == want:
            return m
    return None


def commodity_routes(reference_system, commodity, cargo, min_runs=1, max_start_ly=50, max_leg_ly=50,
                     large_pad=False, planetary=True, max_ls=None, max_age_s=172800, search=None):
    """Buy/sell pairs for one commodity, in the shape the engine's named route search returns."""
    search = search or _station_search
    cargo = max(1, int(cargo or 1))
    need = cargo * max(1, int(min_runs or 1))
    sellers = search(reference_system, commodity, "supply", need, max_start_ly, max_age_s)
    buyers = search(reference_system, commodity, "demand", need, min(500, max_start_ly + max_leg_ly), max_age_s)

    def ok(st):
        if large_pad and not st.get("has_large_pad"):
            return False
        if not planetary and st.get("is_planetary"):
            return False
        if max_ls and float(st.get("distance_to_arrival") or 0) > float(max_ls):
            return False
        return True

    def coords(st):
        return (st.get("system_x"), st.get("system_y"), st.get("system_z"))

    now = time.time()

    def age(st):
        try:
            t = time.mktime(time.strptime(str(st.get("market_updated_at"))[:19], "%Y-%m-%dT%H:%M:%S")) - time.timezone
            return max(0, int(now - t))
        except Exception:
            return None

    rows = []
    for s in sellers:
        ms = _market_row(s, commodity)
        if not ms or not ok(s) or int(ms.get("buy_price") or 0) <= 0:
            continue
        for b in buyers:
            mb = _market_row(b, commodity)
            if not mb or not ok(b) or b.get("market_id") == s.get("market_id"):
                continue
            leg = _dist(coords(s), coords(b))
            if leg is None or leg > float(max_leg_ly):
                continue
            buy, sell = int(ms.get("buy_price") or 0), int(mb.get("sell_price") or 0)
            per_t = sell - buy
            if per_t <= 0:
                continue
            supply, demand = int(ms.get("supply") or 0), int(mb.get("demand") or 0)
            loads = min(supply, demand) // cargo
            ages = [a for a in (age(s), age(b)) if a is not None]
            arrival = float(s.get("distance_to_arrival") or 0) + float(b.get("distance_to_arrival") or 0)
            rows.append({
                "commodity": commodity,
                "buy": {"system": s.get("system_name"), "station": s.get("name"), "arrival_ls": float(s.get("distance_to_arrival") or 0),
                        "volume": supply, "distance_ly": round(float(s.get("distance") or 0), 1), "market_id": s.get("market_id"),
                        "pad": "L" if s.get("has_large_pad") else "M"},
                "sell": {"system": b.get("system_name"), "station": b.get("name"), "arrival_ls": float(b.get("distance_to_arrival") or 0),
                         "volume": demand, "distance_ly": round(float(b.get("distance") or 0), 1), "market_id": b.get("market_id"),
                         "pad": "L" if b.get("has_large_pad") else "M"},
                "buy_price": buy, "sell_price": sell, "profit_per_t": per_t,
                "profit_per_load": per_t * cargo,
                "target_profit": per_t * cargo * max(1, int(min_runs or 1)),
                "sustainable_loads": loads,
                "leg_ly": round(leg, 1),
                "arrival_total_ls": arrival,
                "estimated_jumps_one_way": None,
                "worst_age_seconds": max(ages) if ages else None,
                "freshness_confidence": "SPANSH",
                "buy_environment": "SURFACE" if s.get("is_planetary") else "ORBITAL",
                "sell_environment": "SURFACE" if b.get("is_planetary") else "ORBITAL",
                "observed_cr_per_hour": None,
                "score": round(per_t * cargo / 10000.0, 1),
                "theoretical_score": round(per_t * cargo / 10000.0, 1),
                "source": "SPANSH",
            })
    rows.sort(key=lambda p: (-p["profit_per_load"], p["buy"]["distance_ly"], p["leg_ly"]))
    return rows[:100]


# ---- v193: Colony FIND SUPPLY / NEXT STEP backup: stations selling one commodity ----------
def supply_rows(reference_system, commodity, min_supply=1, max_ly=100, max_age_s=14 * 86400, search=None):
    """Stations near reference_system that sell commodity, nearest first, in the market-search
    row shape the Colony supply list reads (station, system, distance_ly, arrival_ls, pad, volume,
    price, updated_at, station_type, market_id)."""
    search = search or _station_search
    out = []
    for s in search(reference_system, commodity, "supply", max(1, int(min_supply or 1)), max_ly, max_age_s, size=60):
        m = _market_row(s, commodity)
        if not m or int(m.get("buy_price") or 0) <= 0:
            continue
        out.append({
            "station": s.get("name"), "system": s.get("system_name"),
            "distance_ly": float(s.get("distance") or 0), "arrival_ls": s.get("distance_to_arrival"),
            "pad": "L" if s.get("has_large_pad") else ("M" if int(s.get("medium_pads") or 0) > 0 else "S"),
            "volume": int(m.get("supply") or 0), "stock": int(m.get("supply") or 0),
            "price": int(m.get("buy_price") or 0), "buy_price": int(m.get("buy_price") or 0),
            "updated_at": s.get("market_updated_at"), "station_type": s.get("type") or "",
            "market_id": s.get("market_id"), "source": "SPANSH",
        })
    out.sort(key=lambda r: r["distance_ly"])
    return out


# ---- v193: backup for every market lookup (MarketSearchEngine.search) ----------------------
def market_rows(system, commodity, mode, min_volume=1, max_ly=100, max_age_s=7 * 86400, search=None):
    """Places to BUY (stations with supply) or SELL (stations with demand) one commodity near
    system, in the row shape MarketSearchEngine.search returns (incl. system_x/y/z for leg distance)."""
    search = search or _station_search
    buying = str(mode).upper() == "BUY"
    out = []
    for s in search(system, commodity, "supply" if buying else "demand", max(1, int(min_volume or 1)),
                    max(1, min(500, int(max_ly or 100))), max_age_s, size=100):
        m = _market_row(s, commodity)
        if not m:
            continue
        price = int((m.get("buy_price") if buying else m.get("sell_price")) or 0)
        if price <= 0:
            continue
        vol = int((m.get("supply") if buying else m.get("demand")) or 0)
        out.append({
            "station": s.get("name"), "system": s.get("system_name"),
            "distance_ly": float(s.get("distance") or 0), "arrival_ls": s.get("distance_to_arrival"),
            "pad": "L" if s.get("has_large_pad") else ("M" if int(s.get("medium_pads") or 0) > 0 else "S"),
            "volume": vol, "stock": vol, "infinite_volume": False,
            "price": price, "buy_price": int(m.get("buy_price") or 0), "sell_price": int(m.get("sell_price") or 0),
            "updated_at": s.get("market_updated_at"), "station_type": s.get("type") or "",
            "market_id": s.get("market_id"),
            "system_x": s.get("system_x"), "system_y": s.get("system_y"), "system_z": s.get("system_z"),
            "source": "SPANSH",
        })
    out.sort(key=lambda r: r["distance_ly"])
    return out


def system_positions(names, post=None):
    """{name lower: (x, y, z)} for the named systems, 200 names a request (v197: positions for
    eddb2's named-commodity routes; one request covers a whole search)."""
    def _default_post(body):
        req = urllib.request.Request(BASE + "/systems/search", data=json.dumps(body).encode("utf-8"), method="POST",
                                     headers={"User-Agent": USER_AGENT, "Accept": "application/json",
                                              "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=20) as resp:
            return list(json.loads(resp.read().decode("utf-8", "replace") or "{}").get("results") or [])
    post = post or _default_post
    names = [str(n) for n in dict.fromkeys(names) if n]
    out = {}
    for i in range(0, len(names), 200):
        batch = names[i:i + 200]
        for r in post({"filters": {"name": {"value": batch}}, "size": len(batch), "page": 0}) or []:
            try:
                out[str(r["name"]).strip().lower()] = (float(r["x"]), float(r["y"]), float(r["z"]))
            except Exception:
                continue
    return out
