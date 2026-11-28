// 2.0.8: the patch catalog. Supporter patches come from the supporter code (bridge.supporter*).
// Achievement patches (hexagons) are added from the backend in step 5; they use the same
// fields: key, name, kind, art, how, earned.
.pragma library

var SUPPORTER = [
    { key: "supporter", name: "SUPPORTER", minTier: 1,
      how: "Support the Bridge on Ko-fi, any amount. A code comes by email." },
    { key: "bronze", name: "BRONZE", minTier: 2,
      how: "Reach $25 in total on Ko-fi. Ask for a new code by email." },
    { key: "silver", name: "SILVER", minTier: 3,
      how: "Reach $50 in total on Ko-fi. Ask for a new code by email." },
    { key: "gold", name: "GOLD", minTier: 4,
      how: "Reach $100 in total on Ko-fi. Ask for a new code by email." },
    { key: "platinum", name: "PLATINUM", minTier: 5,
      how: "Reach $250 in total on Ko-fi. Ask for a new code by email." },
    { key: "testpilot", name: "TEST PILOT", testPilot: true,
      how: "Official test pilots only. Want to test new builds? Email coredynamicsdev@gmail.com." }
]

function supporterEarned(p, ok, tier, testPilot) {
    if (!ok) return false
    if (p.testPilot) return !!testPilot
    return tier >= p.minTier
}

// [{key, name, kind, art, how, earned}] for the supporter set
function supporterList(ok, tier, testPilot, patchTest) {
    var out = []
    for (var i = 0; i < SUPPORTER.length; i++) {
        var p = SUPPORTER[i]
        out.push({ key: p.key, name: p.name, kind: "supporter", art: "patch_" + p.key + ".svg",
                   how: p.how, earned: !!patchTest || supporterEarned(p, ok, tier, testPilot) })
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
// AUTO = test pilot for testers, else the highest supporter tier earned.
function headerPatch(saved, list) {
    if (saved === "NONE") return null
    var byKey = {}
    for (var i = 0; i < list.length; i++) byKey[list[i].key] = list[i]
    if (saved && saved !== "AUTO" && byKey[saved] && byKey[saved].earned) return byKey[saved]
    if (byKey.testpilot && byKey.testpilot.earned) return byKey.testpilot
    var keys = ["platinum", "gold", "silver", "bronze", "supporter"]
    for (var k = 0; k < keys.length; k++) if (byKey[keys[k]] && byKey[keys[k]].earned) return byKey[keys[k]]
    return null
}
