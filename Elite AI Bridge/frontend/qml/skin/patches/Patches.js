// 2.0.8: the patch catalog. Supporter patches come from the supporter codes (bridge.supporter*).
// Achievement patches (hexagons) are added from the backend; they use the same
// fields: key, name, kind, art, how, earned.
// v188 (2026-12-20): a SUPPORTER badge for each year given (any amount that year), and the
// BRONZE to PLATINUM badges from the total of all years. TEST PILOT is per year too.
// Keys "supporter" and "testpilot" stay for 2026 so saved header picks keep working.
.pragma library

// Years that have their own art. Add next year's files (patch_supporter_YYYY.svg,
// patch_testpilot_YYYY.svg) before it starts; a year without art shows the newest art.
var ART_YEARS = [2026, 2027]

var TIERS = [
    { key: "bronze", name: "BRONZE", minTier: 2,
      how: "Reach $25 on Ko-fi, all years added up. Ask for a new code by email." },
    { key: "silver", name: "SILVER", minTier: 3,
      how: "Reach $50 on Ko-fi, all years added up. Ask for a new code by email." },
    { key: "gold", name: "GOLD", minTier: 4,
      how: "Reach $100 on Ko-fi, all years added up. Ask for a new code by email." },
    { key: "platinum", name: "PLATINUM", minTier: 5,
      how: "Reach $250 on Ko-fi, all years added up. Ask for a new code by email." }
]

function artYear(y) {
    var best = ART_YEARS[0]
    for (var i = 0; i < ART_YEARS.length; i++) {
        if (ART_YEARS[i] === y) return y
        if (ART_YEARS[i] > best) best = ART_YEARS[i]
    }
    return best
}
function yearKey(base, y) { return y === 2026 ? base : base + "_" + y }
function yearArt(base, y) { var a = artYear(y); return a === 2026 ? "patch_" + base + ".svg" : "patch_" + base + "_" + a + ".svg" }

function cleanYears(list) {
    var out = []
    for (var i = 0; i < (list ? list.length : 0); i++) {
        var y = parseInt(list[i])
        if (y >= 2026 && out.indexOf(y) < 0) out.push(y)
    }
    out.sort(function (a, b) { return b - a })
    return out
}

// [{key, name, kind, sub, year, art, how, earned}] for the supporter set.
// years: the years of the codes pasted; tpYears: years of codes with TEST PILOT;
// nowYear: this year (its badge shows locked until a code for it is in).
function supporterList(ok, tier, tpYears, patchTest, years, nowYear) {
    var out = []
    var ys = cleanYears(ok ? years : [])
    var shown = ys.slice()
    nowYear = parseInt(nowYear) || 2026
    if (nowYear >= 2026 && shown.indexOf(nowYear) < 0) { shown.push(nowYear); shown.sort(function (a, b) { return b - a }) }
    for (var i = 0; i < shown.length; i++) {
        var y = shown[i]
        out.push({ key: yearKey("supporter", y), name: "SUPPORTER " + y, kind: "supporter", sub: "year", year: y,
                   art: yearArt("supporter", y),
                   how: "Support the Bridge on Ko-fi in " + y + ", any amount. A code comes by email.",
                   earned: !!patchTest || ys.indexOf(y) >= 0 })
    }
    for (var t = 0; t < TIERS.length; t++) {
        var p = TIERS[t]
        out.push({ key: p.key, name: p.name, kind: "supporter", sub: "tier", year: 0, art: "patch_" + p.key + ".svg",
                   how: p.how, earned: !!patchTest || (!!ok && tier >= p.minTier) })
    }
    var tps = cleanYears(ok ? tpYears : [])
    var tpShown = tps.length ? tps : [nowYear >= 2026 ? nowYear : 2026]
    for (var j = 0; j < tpShown.length; j++) {
        var ty = tpShown[j]
        out.push({ key: yearKey("testpilot", ty), name: "TEST PILOT " + ty, kind: "supporter", sub: "testpilot", year: ty,
                   art: yearArt("testpilot", ty),
                   how: "Official test pilots only. Want to test new builds? Email coredynamicsdev@gmail.com.",
                   earned: !!patchTest || tps.indexOf(ty) >= 0 })
    }
    return out
}

// Patch test code: every patch (achievements too) counts as earned, for testing only.
function unlockAll(list, patchTest) {
    if (!patchTest) return list
    var out = []
    for (var i = 0; i < list.length; i++) {
        var c = {}
        for (var k in list[i]) c[k] = list[i][k]
        c.earned = true
        out.push(c)
    }
    return out
}

// The patch the header shows. saved: "AUTO" (default), "NONE", or a patch key.
// AUTO = newest test pilot badge for testers, else the highest tier (BRONZE up),
// else the newest year's SUPPORTER badge.
function headerPatch(saved, list) {
    if (saved === "NONE") return null
    var byKey = {}
    for (var i = 0; i < list.length; i++) byKey[list[i].key] = list[i]
    if (saved && saved !== "AUTO" && byKey[saved] && byKey[saved].earned) return byKey[saved]
    for (var a = 0; a < list.length; a++) if (list[a].sub === "testpilot" && list[a].earned) return list[a]   // newest first
    var keys = ["platinum", "gold", "silver", "bronze"]
    for (var k = 0; k < keys.length; k++) if (byKey[keys[k]] && byKey[keys[k]].earned) return byKey[keys[k]]
    for (var b = 0; b < list.length; b++) if (list[b].sub === "year" && list[b].earned) return list[b]       // newest first
    return null
}
