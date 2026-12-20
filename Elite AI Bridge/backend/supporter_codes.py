"""Supporter codes for Elite AI Bridge (2.0.8).

A code is one line the supporter pastes into Setup > Status > SUPPORTER CODE:

    EAB1-<base64url of payload + 64-byte Ed25519 signature>

the developer's code tool (Supporter_Tool, on his PC only) signs the payload with his
private key. The Bridge checks the signature here with the public key below, so
it works offline and nobody can make a code without the private key.

Payload, version 1 (all big-endian):
    1 byte   version (1)
    1 byte   year - 2000
    1 byte   tier: 0 none, 1 supporter, 2 bronze, 3 silver, 4 gold, 5 platinum
    4 bytes  flags (bit 0 test pilot, bit 1 founding supporter, bit 2 all access,
             bit 3 patch test (every patch unlocked, for testing the patches);
             the rest is room for later extras: new perks get a bit, old codes simply
             don't have it)
    2 bytes  serial (the tool's running number, so a code can be traced to its row)
    1 byte   name length, then the name in UTF-8 (up to 24 bytes)

The signature covers b"EAB-SUPPORTER" + payload.

Ed25519 here is a plain-Python version of RFC 8032 (no extra packages). It is
slow next to a C library (a few milliseconds per check), which is fine: the
Bridge checks one code when it starts and when one is pasted.
"""
from __future__ import annotations

import base64
import hashlib

# Public half of the developer's signing key. The private half never leaves his PC.
PUBLIC_KEY_HEX = "c76074af5848ee7328c85143bce05c58c9ae36883bbc1eb5e4c57ef9d2a29529"

PREFIX = "EAB1-"
DOMAIN = b"EAB-SUPPORTER"
TIERS = ("", "SUPPORTER", "BRONZE", "SILVER", "GOLD", "PLATINUM")
FLAG_TEST_PILOT = 1 << 0
FLAG_FOUNDING = 1 << 1
FLAG_ALL_ACCESS = 1 << 2
FLAG_PATCH_TEST = 1 << 3      # testers: every patch unlocked so they can all be checked
# Everything, now and later, for life (the developer 2026-11-24): founding supporters, test
# pilots, and anyone given ALL ACCESS. A new theme or extra never needs a new code for them.
ALL_ACCESS_FLAGS = FLAG_TEST_PILOT | FLAG_FOUNDING | FLAG_ALL_ACCESS
NAME_MAX = 24

# ------------------------------------------------------------------ Ed25519 (RFC 8032)
_p = 2 ** 255 - 19
_L = 2 ** 252 + 27742317777372353535851937790883648493
_d = -121665 * pow(121666, _p - 2, _p) % _p
_I = pow(2, (_p - 1) // 4, _p)


def _sha512(b: bytes) -> bytes:
    return hashlib.sha512(b).digest()


def _xrecover(y: int, sign: int):
    xx = (y * y - 1) * pow(_d * y * y + 1, _p - 2, _p) % _p
    x = pow(xx, (_p + 3) // 8, _p)
    if (x * x - xx) % _p != 0:
        x = x * _I % _p
    if (x * x - xx) % _p != 0:
        return None
    if x == 0 and sign:
        return None
    if x & 1 != sign:
        x = _p - x
    return x


_By = 4 * pow(5, _p - 2, _p) % _p
_Bx = _xrecover(_By, 0)
_B = (_Bx, _By, 1, _Bx * _By % _p)          # extended coordinates (X, Y, Z, T)
_ZERO = (0, 1, 1, 0)


def _add(P, Q):
    A = (P[1] - P[0]) * (Q[1] - Q[0]) % _p
    B = (P[1] + P[0]) * (Q[1] + Q[0]) % _p
    C = 2 * P[3] * Q[3] * _d % _p
    D = 2 * P[2] * Q[2] % _p
    E, F, G, H = B - A, D - C, D + C, B + A
    return (E * F % _p, G * H % _p, F * G % _p, E * H % _p)


def _mul(s: int, P):
    Q = _ZERO
    while s > 0:
        if s & 1:
            Q = _add(Q, P)
        P = _add(P, P)
        s >>= 1
    return Q


def _equal(P, Q) -> bool:
    return (P[0] * Q[2] - Q[0] * P[2]) % _p == 0 and (P[1] * Q[2] - Q[1] * P[2]) % _p == 0


def _compress(P) -> bytes:
    zinv = pow(P[2], _p - 2, _p)
    x, y = P[0] * zinv % _p, P[1] * zinv % _p
    return int.to_bytes(y | ((x & 1) << 255), 32, "little")


def _decompress(b: bytes):
    if len(b) != 32:
        return None
    y = int.from_bytes(b, "little")
    sign = y >> 255
    y &= (1 << 255) - 1
    if y >= _p:
        return None
    x = _xrecover(y, sign)
    if x is None:
        return None
    return (x, y, 1, x * y % _p)


def _secret_expand(secret: bytes):
    h = _sha512(secret)
    a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8
    a |= 1 << 254
    return a, h[32:]


def public_key(secret: bytes) -> bytes:
    a, _ = _secret_expand(secret)
    return _compress(_mul(a, _B))


def sign(secret: bytes, msg: bytes) -> bytes:
    a, prefix = _secret_expand(secret)
    A = _compress(_mul(a, _B))
    r = int.from_bytes(_sha512(prefix + msg), "little") % _L
    R = _compress(_mul(r, _B))
    h = int.from_bytes(_sha512(R + A + msg), "little") % _L
    s = (r + h * a) % _L
    return R + int.to_bytes(s, 32, "little")


def verify(public: bytes, msg: bytes, signature: bytes) -> bool:
    if len(public) != 32 or len(signature) != 64:
        return False
    A = _decompress(public)
    R = _decompress(signature[:32])
    if A is None or R is None:
        return False
    s = int.from_bytes(signature[32:], "little")
    if s >= _L:
        return False
    h = int.from_bytes(_sha512(signature[:32] + public + msg), "little") % _L
    return _equal(_mul(s, _B), _add(R, _mul(h, A)))


# ------------------------------------------------------------------ codes
def pack_payload(name: str, year: int, tier: int, flags: int, serial: int) -> bytes:
    nb = str(name or "").strip().encode("utf-8")[:NAME_MAX]
    # don't leave half a character at the cut
    nb = nb.decode("utf-8", "ignore").encode("utf-8")
    return (bytes([1, int(year) - 2000, int(tier)]) + int(flags).to_bytes(4, "big")
            + int(serial).to_bytes(2, "big") + bytes([len(nb)]) + nb)


def make_code(secret: bytes, name: str, year: int, tier: int, flags: int, serial: int) -> str:
    payload = pack_payload(name, year, tier, flags, serial)
    sig = sign(secret, DOMAIN + payload)
    return PREFIX + base64.urlsafe_b64encode(payload + sig).decode("ascii").rstrip("=")


def _clean(code: str) -> str:
    # pasted from an email: drop spaces, line breaks and quotes the mail program added
    s = "".join(str(code or "").split()).strip("\"'<>")
    if s.upper().startswith(PREFIX):
        s = PREFIX + s[len(PREFIX):]
    return s


def read_code(code: str, public_hex: str = "") -> dict:
    """Check a pasted code. Always returns a dict; ok is False with a plain reason when it fails."""
    s = _clean(code)
    if not s:
        return {"ok": False, "reason": "empty"}
    if not s.startswith(PREFIX):
        return {"ok": False, "reason": "That isn't a supporter code. It starts with EAB1-."}
    body = s[len(PREFIX):]
    try:
        raw = base64.urlsafe_b64decode(body + "=" * (-len(body) % 4))
    except Exception:
        return {"ok": False, "reason": "The code is damaged. Copy the whole line from the email."}
    if len(raw) < 10 + 64:
        return {"ok": False, "reason": "The code is cut short. Copy the whole line from the email."}
    payload, sig = raw[:-64], raw[-64:]
    try:
        pub = bytes.fromhex(public_hex or PUBLIC_KEY_HEX)
    except ValueError:
        return {"ok": False, "reason": "This Bridge can't check codes yet."}
    if not verify(pub, DOMAIN + payload, sig):
        return {"ok": False, "reason": "The code doesn't check out. Copy the whole line from the email."}
    if payload[0] != 1:
        return {"ok": False, "reason": "This code is for a newer Bridge. Update the Bridge first."}
    n = payload[9]
    name = payload[10:10 + n].decode("utf-8", "replace")
    tier = payload[2]
    return {
        "ok": True,
        "year": 2000 + payload[1],
        "tier": tier,
        "tierName": TIERS[tier] if tier < len(TIERS) else "SUPPORTER",
        "flags": int.from_bytes(payload[3:7], "big"),
        "testPilot": bool(int.from_bytes(payload[3:7], "big") & FLAG_TEST_PILOT),
        "founding": bool(int.from_bytes(payload[3:7], "big") & FLAG_FOUNDING),
        "allAccess": bool(int.from_bytes(payload[3:7], "big") & ALL_ACCESS_FLAGS),
        "patchTest": bool(int.from_bytes(payload[3:7], "big") & FLAG_PATCH_TEST),
        "serial": int.from_bytes(payload[7:9], "big"),
        "name": name,
    }


def unlocks(got: dict, min_tier: int = 1, flag: int = 0) -> bool:
    """Does this code unlock an extra? Use this for every theme or extra released later.

    min_tier: lowest tier that gets it (1 = any supporter). flag: its own bit, if it is
    sold on its own (0 = none). All-access codes always unlock everything.
    """
    if not got or not got.get("ok"):
        return False
    if got.get("allAccess"):
        return True
    if flag and int(got.get("flags") or 0) & flag:
        return True
    return int(got.get("tier") or 0) >= max(1, int(min_tier))
