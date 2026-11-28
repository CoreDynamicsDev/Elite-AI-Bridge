"""Makes the hexagon achievement patches (2.0.8): hex_<key>_<tier>.svg.
Run: python make_hex_art.py   (writes next to this file). Original art, no game assets."""
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
RIMS = {
    "bronze": ("#ffd2a8", "#c27a3e", "#6b3a14"),
    "silver": ("#ffffff", "#b9c1c8", "#5c646b"),
    "gold": ("#fff0b0", "#e0b23c", "#8a5d12"),
}
NUM = {"bronze": "I", "silver": "II", "gold": "III"}
G = "#3fd36b"      # phosphor green
L = "#b8ffcc"      # light green
K = "#0d0c09"      # ink

ICONS = {
    "hours": f'<circle cx="50" cy="48" r="15" fill="none" stroke="{G}" stroke-width="3.4"/>'
             f'<path d="M50 48 V38 M50 48 L58 53" stroke="{L}" stroke-width="3" stroke-linecap="round"/>',
    "docking": f'<circle cx="50" cy="48" r="16" fill="none" stroke="{G}" stroke-width="3"/>'
               f'<circle cx="50" cy="48" r="7" fill="none" stroke="{L}" stroke-width="2.4"/>'
               f'<path d="M50 29 V35 M50 61 V67 M31 48 H37 M63 48 H69" stroke="{G}" stroke-width="3" stroke-linecap="round"/>',
    "clearjump": f'<path d="M34 40 V60 H50" fill="none" stroke="{G}" stroke-width="3.4" stroke-linejoin="round"/>'
                 f'<path d="M44 54 L66 32 M54 31 H67 V44" fill="none" stroke="{L}" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"/>',
    "jumps": f'<path d="M50 30 L54.5 43.5 L68 48 L54.5 52.5 L50 66 L45.5 52.5 L32 48 L45.5 43.5 Z" fill="{G}" stroke="{K}" stroke-width="1"/>'
             f'<circle cx="50" cy="48" r="3.5" fill="{L}"/>',
    "missions": f'<rect x="36" y="32" width="28" height="34" rx="3" fill="none" stroke="{G}" stroke-width="3"/>'
                f'<rect x="44" y="29" width="12" height="6" rx="2" fill="{G}"/>'
                f'<path d="M42 50 L48 56 L59 43" fill="none" stroke="{L}" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"/>',
    "mining": f'<path d="M35 52 L40 37 L54 32 L66 41 L64 57 L50 64 L38 60 Z" fill="{G}" stroke="{K}" stroke-width="1.2" stroke-linejoin="round"/>'
              f'<path d="M48 36 L52 47 L46 54 M52 47 L61 50" fill="none" stroke="{K}" stroke-width="1.8" stroke-linecap="round"/>',
    "trade": f'<ellipse cx="50" cy="58" rx="14" ry="5" fill="{G}" stroke="{K}" stroke-width="1"/>'
             f'<ellipse cx="50" cy="51" rx="14" ry="5" fill="{G}" stroke="{K}" stroke-width="1"/>'
             f'<ellipse cx="50" cy="44" rx="14" ry="5" fill="{L}" stroke="{K}" stroke-width="1"/>'
             f'<text x="50" y="47.8" font-family="Oswald, Arial" font-weight="700" font-size="7" fill="{K}" text-anchor="middle">CR</text>'
             f'<path d="M58 34 L64 28 L70 34 M64 28 V40" fill="none" stroke="{L}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>',
    "colony": f'<path d="M40 66 V30" stroke="{L}" stroke-width="3" stroke-linecap="round"/>'
              f'<path d="M41 31 H63 L58 38 L63 45 H41 Z" fill="{G}" stroke="{K}" stroke-width="1"/>'
              f'<path d="M32 66 H54" stroke="{G}" stroke-width="3" stroke-linecap="round"/>',
    "hauler": f'<rect x="38" y="30" width="24" height="36" rx="5" fill="{G}" stroke="{K}" stroke-width="1.2"/>'
              f'<path d="M38 40 H62 M38 56 H62" stroke="{K}" stroke-width="2.2"/>'
              f'<rect x="45" y="44" width="10" height="8" fill="{L}"/>',
    "decorated": f'<path d="M50 50 C44 40 34 40 30 44 C34 46 33 50 36 52 C40 50 44 54 50 50 Z" fill="{G}" stroke="{K}" stroke-width="1"/>'
                 f'<path d="M50 50 C56 40 66 40 70 44 C66 46 67 50 64 52 C60 50 56 54 50 50 Z" fill="{G}" stroke="{K}" stroke-width="1"/>'
                 f'<circle cx="46" cy="56" r="4.2" fill="{L}" stroke="{K}" stroke-width="1"/><circle cx="54" cy="56" r="4.2" fill="{L}" stroke="{K}" stroke-width="1"/>'
                 f'<circle cx="50" cy="62" r="4.2" fill="{L}" stroke="{K}" stroke-width="1"/>',
    "lostcargo": f'<rect x="38" y="30" width="24" height="36" rx="5" fill="{G}" stroke="{K}" stroke-width="1.2"/>'
                 f'<text x="50" y="56.5" font-family="Oswald, Arial" font-weight="700" font-size="22" fill="{K}" text-anchor="middle">?</text>',
    "scoop": f'<circle cx="44" cy="44" r="10" fill="{G}" stroke="{K}" stroke-width="1"/>'
             f'<path d="M44 28 V31 M44 57 V60 M28 44 H31 M57 44 H60 M33 33 L35 35 M53 53 L55 55 M33 55 L35 53 M53 35 L55 33" stroke="{G}" stroke-width="2.4" stroke-linecap="round"/>'
             f'<path d="M62 50 Q66 58 62 64 Q58 58 62 50 Z" fill="{L}" stroke="{K}" stroke-width="1"/>',
    "longhaul": f'<path d="M30 62 Q40 40 52 50 T70 34" fill="none" stroke="{G}" stroke-width="3" stroke-dasharray="4 3" stroke-linecap="round"/>'
                f'<circle cx="30" cy="62" r="4" fill="{L}"/><path d="M63 31 L71 33 L68 41" fill="none" stroke="{L}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>',
    "neutron": f'<path d="M50 28 L56 44 H44 Z M50 68 L56 52 H44 Z" fill="{G}" stroke="{K}" stroke-width="1"/>'
               f'<circle cx="50" cy="48" r="6" fill="{L}" stroke="{K}" stroke-width="1"/>'
               f'<path d="M34 48 H40 M60 48 H66" stroke="{G}" stroke-width="2.4" stroke-linecap="round"/>',
    "slippery": f'<path d="M56 32 L68 56 L56 51 L44 56 Z" fill="{G}" stroke="{K}" stroke-width="1.2" stroke-linejoin="round"/>'
                f'<path d="M30 40 H42 M27 48 H40 M30 56 H40" stroke="{L}" stroke-width="2.6" stroke-linecap="round"/>',
    "declare": f'<rect x="32" y="44" width="22" height="18" rx="2" fill="{G}" stroke="{K}" stroke-width="1.2"/>'
               f'<circle cx="58" cy="40" r="9" fill="none" stroke="{L}" stroke-width="3"/>'
               f'<path d="M64.5 46.5 L71 53" stroke="{L}" stroke-width="3.4" stroke-linecap="round"/>',
    "magpie": f'<path d="M50 30 L64 42 L50 66 L36 42 Z" fill="{G}" stroke="{K}" stroke-width="1.2" stroke-linejoin="round"/>'
              f'<path d="M36 42 H64 M50 30 L44 42 L50 66 L56 42 Z" fill="none" stroke="{K}" stroke-width="1.2"/>'
              f'<path d="M44 34 L48 42" stroke="{L}" stroke-width="2" stroke-linecap="round"/>',
    "notlisted": f'<circle cx="50" cy="48" r="16" fill="none" stroke="{G}" stroke-width="3"/>'
                 f'<path d="M42 40 L58 56 M58 40 L42 56" stroke="{L}" stroke-width="4" stroke-linecap="round"/>',
    "sunburn": f'<rect x="45" y="28" width="10" height="28" rx="5" fill="none" stroke="{G}" stroke-width="3"/>'
               f'<circle cx="50" cy="60" r="8" fill="{L}" stroke="{K}" stroke-width="1"/><path d="M50 58 V40" stroke="{L}" stroke-width="4" stroke-linecap="round"/>'
               f'<path d="M60 36 H66 M60 44 H64" stroke="{G}" stroke-width="2" stroke-linecap="round"/>',
    "rebuy": f'<path d="M50 30 L60 52 L52 49 Z" fill="{G}" stroke="{K}" stroke-width="1.2" stroke-linejoin="round"/>'
             f'<path d="M47 33 L38 54 L46 51 Z" fill="{G}" stroke="{K}" stroke-width="1.2" stroke-linejoin="round" transform="rotate(-12 44 44)"/>'
             f'<path d="M36 62 Q50 56 64 62" fill="none" stroke="{L}" stroke-width="2.6" stroke-linecap="round"/>',
    "bounty": f'<path d="M34 38 V32 H40 M60 32 H66 V38 M66 58 V64 H60 M40 64 H34 V58" fill="none" stroke="{G}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>'
              f'<path d="M50 38 L53 45 L60 45.5 L54.5 50 L56.5 57 L50 53 L43.5 57 L45.5 50 L40 45.5 L47 45 Z" fill="{L}" stroke="{K}" stroke-width="1"/>',
    "carto": f'<path d="M30 36 L42 32 L58 36 L70 32 V60 L58 64 L42 60 L30 64 Z" fill="{G}" stroke="{K}" stroke-width="1.2" stroke-linejoin="round"/>'
             f'<path d="M42 32 V60 M58 36 V64" stroke="{K}" stroke-width="1.2"/>'
             f'<circle cx="50" cy="45" r="4" fill="{L}" stroke="{K}" stroke-width="1"/>',
    "discovery": f'<circle cx="48" cy="50" r="11" fill="{G}" stroke="{K}" stroke-width="1.2"/>'
                 f'<ellipse cx="48" cy="50" rx="19" ry="5" fill="none" stroke="{L}" stroke-width="2.2" transform="rotate(-18 48 50)"/>'
                 f'<path d="M64 28 L65.5 33 L70 34 L65.5 35.5 L64 40 L62.5 35.5 L58 34 L62.5 33 Z" fill="{L}"/>',
    "tinkerer": f'<path d="M58 30 A10 10 0 1 0 64 44 L60 40 L58 36 Z" fill="{G}" stroke="{K}" stroke-width="1.2"/>'
                f'<path d="M53 45 L34 64" stroke="{G}" stroke-width="6" stroke-linecap="round"/>'
                f'<circle cx="37" cy="61" r="1.6" fill="{K}"/>',
    "promoted": f'<path d="M34 50 L50 38 L66 50 M34 60 L50 48 L66 60" fill="none" stroke="{G}" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>'
                f'<path d="M50 26 L52 31 L57 31 L53 34 L54.5 39 L50 36 L45.5 39 L47 34 L43 31 L48 31 Z" fill="{L}"/>',
    "chatter": f'<path d="M32 34 H68 V56 H48 L39 64 V56 H32 Z" fill="{G}" stroke="{K}" stroke-width="1.2" stroke-linejoin="round"/>'
               f'<path d="M40 45 H60 M40 50 H54" stroke="{K}" stroke-width="2.4" stroke-linecap="round"/>',
    "graveyard": f'<path d="M56 30 A16 16 0 1 0 64 58 A13 13 0 1 1 56 30 Z" fill="{G}" stroke="{K}" stroke-width="1.2"/>'
                 f'<path d="M64 34 L65 37 L68 38 L65 39 L64 42 L63 39 L60 38 L63 37 Z" fill="{L}"/><circle cx="68" cy="50" r="1.6" fill="{L}"/>',
    "welcome": f'<path d="M50 30 L66 60 L50 54 L34 60 Z" fill="{G}" stroke="{K}" stroke-width="1.2" stroke-linejoin="round"/>'
               f'<path d="M50 37 L58 52 L50 49 L42 52 Z" fill="{L}" opacity="0.85"/>'
               f'<path d="M64 30 L65.5 34.5 L70 36 L65.5 37.5 L64 42 L62.5 37.5 L58 36 L62.5 34.5 Z" fill="{L}"/>',
    "secret": f'<text x="50" y="58.5" font-family="Oswald, Arial" font-weight="700" font-size="30" fill="{G}" text-anchor="middle">?</text>',
}
TIERS = {"hours": 3, "missions": 3, "mining": 3, "trade": 3, "scoop": 3, "longhaul": 3, "neutron": 3, "slippery": 3,
         "declare": 2, "magpie": 3, "bounty": 3, "carto": 3, "tinkerer": 3, "chatter": 3}


def hexagon(r, cx=50, cy=50):
    pts = [(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))) for a in range(0, 360, 60)]
    return "M" + " L".join(f"{x:.2f} {y:.2f}" for x, y in pts) + " Z"


def patch(key, tier, numeral):
    hi, mid, lo = RIMS[tier]
    num = (f'<text x="50" y="15.6" font-family="Oswald, Arial Narrow, Arial" font-weight="700" font-size="10.5" '
           f'fill="{K}" text-anchor="middle">{numeral}</text>') if numeral else ""
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100" viewBox="0 0 100 100"><defs>
<linearGradient id="rim" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{hi}"/><stop offset="0.45" stop-color="{mid}"/><stop offset="1" stop-color="{lo}"/></linearGradient>
<radialGradient id="face" cx="0.5" cy="0.4" r="0.6"><stop offset="0" stop-color="#1d2a20"/><stop offset="1" stop-color="#0a100c"/></radialGradient></defs>
<path d="{hexagon(49.5)}" fill="url(#rim)" stroke="{K}" stroke-width="1.5" stroke-linejoin="round"/>
<path d="{hexagon(47.7)}" fill="none" stroke="{lo}" stroke-width="0.6" stroke-dasharray="1.2 1.6" opacity="0.8"/>
<path d="{hexagon(38)}" fill="url(#face)" stroke="{K}" stroke-width="1.2" stroke-linejoin="round"/>
{num}{ICONS[key]}
<text x="50" y="76" font-family="Oswald, Arial" font-weight="700" font-size="5.6" fill="{hi}" text-anchor="middle" letter-spacing="0.5">ELITE AI BRIDGE</text>
</svg>
'''


if __name__ == "__main__":
    n = 0
    for key in ICONS:
        tiers = {3: ["bronze", "silver", "gold"], 2: ["silver", "gold"]}.get(TIERS.get(key), ["gold"])
        for i, t in enumerate(tiers):
            numeral = ["I", "II", "III"][i] if len(tiers) > 1 else ""
            with open(os.path.join(HERE, f"hex_{key}_{t}.svg"), "w", encoding="utf-8") as f:
                f.write(patch(key, t, numeral))
            n += 1
    print(n, "patches")
