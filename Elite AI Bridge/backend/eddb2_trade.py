"""eddb2 (eddb2.io) loop planner as the first Find Routes source when the commander has saved
their own free eddb2 API key (Lab v193, 2026-12-21). eddb2 launched 2026-12-16 (stroebs); its own
software, data from EDDN + Spansh. The key lives in the Windows user environment (EDDB2_API_KEY),
never in the settings file or support files.

POST https://eddb2.io/api/v1/trade/loop with Authorization: Bearer KEY. Each loop has two legs
(goods both ways). The Bridge's trade loop carries one commodity, so each loop's outbound leg
becomes one Find Routes row; the return leg is kept on the row for later.
"""
import json
import threading
import time
import urllib.parse
import urllib.request

BASE = "https://eddb2.io/api/v1"
USER_AGENT = "Elite-AI-Bridge/2.1 (+https://eliteaibridge.com; coredynamicsdev@gmail.com)"


class Eddb2Error(RuntimeError):
    pass


_PACE = {"t": 0.0}
_PACE_LOCK = threading.Lock()


def _call(key, path, body=None, timeout=20):
    # eddb2 allows 2 requests a second: keep calls at least 0.55 s apart (named routes make several)
    with _PACE_LOCK:
        wait = 0.55 - (time.time() - _PACE["t"])
        if wait > 0:
            time.sleep(wait)
        _PACE["t"] = time.time()
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method="POST" if data is not None else "GET",
                                 headers={"User-Agent": USER_AGENT, "Accept": "application/json",
                                          "Content-Type": "application/json", "Authorization": "Bearer " + str(key)})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8", "replace") or "{}")
    except urllib.error.HTTPError as exc:
        if exc.code in (401, 403):
            raise Eddb2Error("eddb2 did not accept the key")
        if exc.code == 429:
            raise Eddb2Error("eddb2 says slow down (too many searches)")
        try:
            msg = json.loads(exc.read().decode("utf-8", "replace") or "{}").get("error") or ""
        except Exception:
            msg = ""
        raise Eddb2Error(f"eddb2 HTTP {exc.code}" + (f": {msg}" if msg else ""))
    except Exception as exc:
        raise Eddb2Error(f"eddb2 did not answer: {type(exc).__name__}")


def check_key(key):
    """True if eddb2 accepts the key (one cheap search)."""
    _call(key, "/search?q=" + urllib.parse.quote("Sol"), timeout=15)
    return True


def system_id64(key, name, call=None):
    call = call or _call
    got = call(key, "/search?q=" + urllib.parse.quote(str(name)), timeout=15)
    items = got if isinstance(got, list) else (got.get("results") or got.get("systems") or got.get("items") or [])
    want = str(name).strip().lower()
    for it in items:
        if not isinstance(it, dict):
            continue
        kind = str(it.get("kind") or it.get("type") or "system").lower()
        nm = str(it.get("name") or it.get("system_name") or "").strip().lower()
        sid = it.get("id64") or it.get("id") or it.get("system_id64")
        if nm == want and "system" in kind and sid:
            return int(sid)
    raise Eddb2Error(f"eddb2 does not know the system {name}")


def loops(key, near_id64, radius_ly=30, cargo=100, jump_range=20, pad="L", max_hop_ly=40,
          planetary=True, restricted=False, max_age_h=48, limit=20, min_runs=1, call=None):
    call = call or _call
    body = {
        "near_system_id64": int(near_id64), "radius_ly": max(5, min(100, int(radius_ly))), "limit": int(limit),
        "cargo": max(1, int(cargo)), "jump_range": max(1.0, float(jump_range or 20)), "pad": pad if pad in ("L", "M", "S") else "L",
        "capital": 0, "max_hop_ly": max(1, int(max_hop_ly)), "min_supply": max(1, int(cargo)) * max(1, int(min_runs or 1)), "min_demand": max(1, int(cargo)) * max(1, int(min_runs or 1)),
        "include_planetary": bool(planetary), "include_odyssey": False, "include_carriers": False,
        "avoid_permit": True, "include_restricted": bool(restricted), "include_anomalies": False,
        "max_price_age_hours": int(max_age_h),
    }
    return call(key, "/trade/loop", body)


def loops_to_pairs(answer, cargo, max_ls=None, min_runs=0):
    # eddb2 gives no stock / demand numbers; the search asked for at least min_runs loads of both,
    # so LASTS shows that minimum (it was 0 on every route)
    names = (answer or {}).get("commodities") or {}
    pairs = []
    for lp in (answer or {}).get("results") or []:
        legs = lp.get("legs") or []
        if not legs:
            continue
        out = legs[0]
        f, t, tr = out.get("from") or {}, out.get("to") or {}, out.get("trade") or {}
        try:
            f_ls, t_ls = float(f.get("distance_to_arrival") or 0), float(t.get("distance_to_arrival") or 0)
        except Exception:
            f_ls = t_ls = 0.0
        if max_ls and (f_ls > float(max_ls) or t_ls > float(max_ls)):
            continue
        buy, sell = int(tr.get("buy_price") or 0), int(tr.get("sell_price") or 0)
        units = int(tr.get("units") or cargo or 1)
        if buy <= 0 or sell <= buy:
            continue
        back = None
        if len(legs) > 1:
            btr = legs[1].get("trade") or {}
            back = {"commodity": names.get(str(btr.get("commodity_id")), str(btr.get("commodity_id") or "")),
                    "profit": int(btr.get("profit") or 0)}
        pairs.append({
            "commodity": names.get(str(tr.get("commodity_id")), str(tr.get("commodity_id") or "?")),
            "buy": {"system": f.get("system_name"), "station": f.get("name"), "arrival_ls": f_ls, "volume": 0, "market_id": f.get("market_id")},
            "sell": {"system": t.get("system_name"), "station": t.get("name"), "arrival_ls": t_ls, "volume": 0, "market_id": t.get("market_id")},
            "buy_price": buy, "sell_price": sell, "profit_per_t": sell - buy,
            "profit_per_load": int(tr.get("profit") or (sell - buy) * units),
            "sustainable_loads": int(min_runs or 0),
            "start_ly": None,
            "leg_ly": round(float(out.get("distance_ly") or 0), 1),
            "score": round(float(lp.get("cr_per_hour") or 0) / 1_000_000.0, 1),
            "rare_good": False, "known_prohibited": False,
            "loop_profit": int(lp.get("profit") or 0), "cr_per_hour": float(lp.get("cr_per_hour") or 0),
            "return_leg": back,
            "source": "EDDB2",
        })
    return pairs


# ---- v193b: eddb2 for every market lookup (where to buy / sell one commodity near a system) ----
_COMMODITY_IDS = {}
_SYSTEM_IDS = {}


def _norm(name):
    return "".join(ch for ch in str(name or "").lower() if ch.isalnum())


def commodity_id(key, name, call=None):
    call = call or _call
    if not _COMMODITY_IDS:
        got = call(key, "/commodities", timeout=20)
        for c in (got if isinstance(got, list) else (got.get("commodities") or [])):
            if isinstance(c, dict) and c.get("id") is not None:
                for nm in (c.get("name"), c.get("symbol")):
                    if nm:
                        _COMMODITY_IDS[_norm(nm)] = int(c["id"])
    cid = _COMMODITY_IDS.get(_norm(name))
    if cid is None:
        raise Eddb2Error(f"eddb2 does not list the commodity {name}")
    return cid


def cached_system_id64(key, name, call=None):
    k = str(name or "").strip().lower()
    if k not in _SYSTEM_IDS:
        _SYSTEM_IDS[k] = system_id64(key, name, call=call)
    return _SYSTEM_IDS[k]


def best_rows(key, system, commodity, mode, min_volume=1, max_ly=100, max_days=7, call=None):
    """Places to BUY (supply) or SELL (demand) commodity near system, in the row shape
    MarketSearchEngine.search returns. eddb2 sorts by price; its radius is approximate, so rows
    past max_ly and below min_volume are dropped here. No system coordinates in this answer."""
    call = call or _call
    cid = commodity_id(key, commodity, call=call)
    sid = cached_system_id64(key, system, call=call)
    buying = str(mode).upper() == "BUY"
    q = urllib.parse.urlencode({"mode": "buy" if buying else "sell", "near": sid, "radius": max(1, int(max_ly or 100)),
                                "max_age_days": max(1, int(max_days or 7)), "limit": 200})
    got = call(key, f"/commodities/{cid}/best?{q}", timeout=20)
    rows = []
    for r in (got if isinstance(got, list) else (got.get("results") or [])):
        try:
            dist = float(r.get("distance") or 0)
            price = int((r.get("buy_price") if buying else r.get("sell_price")) or 0)
            vol = int((r.get("supply") if buying else r.get("demand")) or 0)
        except Exception:
            continue
        if price <= 0 or dist > float(max_ly or 100) or vol < int(min_volume or 1):
            continue
        rows.append({
            "station": r.get("name"), "system": r.get("system_name"),
            "distance_ly": dist, "arrival_ls": r.get("distance_to_arrival"),
            "pad": str(r.get("pad_size") or "") or None,
            "volume": vol, "stock": vol, "infinite_volume": False,
            "price": price, "buy_price": int(r.get("buy_price") or 0), "sell_price": int(r.get("sell_price") or 0),
            "updated_at": r.get("observed_at"), "station_type": "",
            "market_id": r.get("market_id"), "system_id64": r.get("system_id64"),
            "source": "EDDB2",
        })
    rows.sort(key=lambda r: r["distance_ly"])
    return rows


# ---- v197: star positions for named-commodity routes ----
# The route finder pairs a buy and a sell station by the jump between them, so it needs star
# positions. eddb2's price lists have none. One Spansh system search gives the positions of 200
# systems in under a second (eddb2's own nearby-systems list took about 20 s a page and stopped near
# 50 LY). Stars don't move, so every position is kept for good (local_market's store) and later
# searches ask nothing. Anything Spansh doesn't know: eddb2 /systems/<id64>, a few at most.
def system_position(key, id64, call=None):
    call = call or _call
    got = call(key, f"/systems/{int(id64)}", timeout=15)
    return (float(got["x"]), float(got["y"]), float(got["z"]))


def add_positions(key, system, rows, store, lookup=None, max_single=6, call=None):
    """Give rows system_x/y/z from store, looking up the systems it doesn't know yet (lookup =
    names -> {name lower: (x, y, z)}, normally Spansh). Rows still without a position are dropped."""
    need = list(dict.fromkeys(str(r.get("system")) for r in rows if r.get("system") and store.get(r.get("system")) is None))
    if need and lookup is not None:
        try:
            for name, pos in (lookup(need) or {}).items():
                store.add(name, pos)
        except Exception:
            pass
    left = [r for r in rows if store.get(r.get("system")) is None and r.get("system_id64")]
    seen = set()
    for r in left:
        if len(seen) >= max_single or str(r.get("system")) in seen:
            continue
        seen.add(str(r.get("system")))
        try:
            store.add(r.get("system"), system_position(key, r["system_id64"], call=call))
        except Exception:
            continue
    if need:
        try:
            store.flush()
        except Exception:
            pass
    kept = []
    for r in rows:
        pos = store.get(r.get("system"))
        if pos is not None:
            kept.append(dict(r, system_x=pos[0], system_y=pos[1], system_z=pos[2]))
    return kept
