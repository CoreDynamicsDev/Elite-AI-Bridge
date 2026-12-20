// COLONY NEXT STEP (Lab v116). The big "what to do now" screen at the top left of the Colony page.
//  Dec 13, after the full-window SIMPLE screen: "a user will get stuck and think those
// buttons don't work, then your are screwed because they won't get back to the bridge. which
// makes me rethink the whole simple screen idea and just make the normal bridge easier to read"
// ... "lets go with your idea". So the simple screen's one big line lives here instead, inside the
// normal Bridge: header, module list and the Colony keys never go away.
// Changes only when something happens (docked, bought, launched, delivered, danger). Sets itself
// up: the item is picked for you (cargo aboard first, then the most left) and the supply search
// runs on its own. NEXT ITEM / NEXT STOP sit under the screen. Reads co (the Colony page).
import QtQuick
import "../skin"

Item {
    id: ns
    property var co
    readonly property real s: Theme.s

    // ---------------------------------------------------------------- inputs
    readonly property bool docked: String(bridge.gameState).toUpperCase() === "DOCKED"
    readonly property bool danger: bridge.shieldState === "DOWN" || (bridge.alertLabel === "ACTIVE ALERTS" && bridge.alertLevel === "bad")
    readonly property string wrongCargo: String(bridge.colonizationWrongCargo || "")
    readonly property string siteName: { var t = String(co ? co.siteStation : ""); var i = t.indexOf(":"); return (i >= 0 ? t.substr(i + 1) : t).trim().toUpperCase() }
    readonly property string siteSys: co ? co.up(co.siteSystem) : "-"
    readonly property bool handOver: co && co.atSite && co.cargoAboard
    readonly property bool complete: co && co.hasProject && (co.status === "COMPLETE" || co.activeName === "")
    readonly property string paceText: String(bridge.colonizationPaceText || "")
    readonly property real cycleMin: { var x = paceText.match(/([0-9.]+)\s*MIN\/CYCLE/i); return x ? Number(x[1]) : 0 }
    readonly property real hoursLeft: { var x = paceText.match(/~\s*([0-9.]+)\s*HR/i); return x ? Number(x[1]) : 0 }

    // danger > no project > done > delivered (25 s) > wrong cargo > hand over > buying here >
    // cargo aboard > next run
    readonly property string targetId: {
        if (!co) return "none"
        if (danger) return "danger"
        if (!co.hasProject) return "none"
        if (complete) return "complete"
        if (co.deliveryFresh && co.deliveredItems.length > 0) return "delivered"
        if (wrongCargo !== "") return "wrong"
        if (handOver) return "hand"
        if (co.atSupply && co.buyNeed > 0) return "buyhere"
        if (co.activeAboard > 0) return "aboard"
        return "run"
    }
    property string shownId: targetId
    onTargetIdChanged: if (targetId !== shownId) swap.restart()
    SequentialAnimation {
        id: swap
        NumberAnimation { target: face; property: "opacity"; to: 0; duration: 160 }
        ScriptAction { script: ns.shownId = ns.targetId }
        NumberAnimation { target: face; property: "opacity"; to: 1; duration: 200 }
    }

    // ---------------------------------------------------------------- the supply search runs by itself
    // On the screens that send you to buy. Once per item, so an empty result doesn't search over and
    // over; NEXT ITEM or FIND SUPPLY tries again.
    property string autoFor: ""
    readonly property bool wantsSupply: targetId === "run" || targetId === "delivered"
    Timer {
        interval: 800; repeat: true; running: ns.visible && ns.co !== null && ns.co !== undefined
        onTriggered: {
            var c = ns.co
            if (!ns.wantsSupply || !c.hasProject || c.activeName === "" || c.searching || c.supplyMatches) return
            if (ns.autoFor === c.activeName) return
            ns.autoFor = c.activeName
            c.findSupply(true)
        }
    }
    readonly property bool searchedNone: co && co.supplyMatches && co.supply.length === 0 && !co.searching

    // ---------------------------------------------------------------- the card
    function item() { return co ? co.up(co.activeName) : "" }
    function loads(n) { n = Number(n) || 0; return (co ? co.num(n) : n) + (n === 1 ? " LOAD" : " LOADS") }
    function statSite() { return { label: "SITE", value: co.progress.toFixed(1) + "%",
                                   sub: co.cap > 0 ? loads(bridge.colonizationProjectLoads) + " LEFT" : co.num(bridge.colonizationRemainingTotal) + " T LEFT", lvl: "ok" } }
    function statPace() { return cycleMin > 0 ? { label: "PACE", value: (60 / cycleMin).toFixed(1) + " / HR",
                                                   sub: hoursLeft > 0 ? "ABOUT " + Math.round(hoursLeft) + " HOURS LEFT" : cycleMin.toFixed(1) + " MIN A RUN", lvl: "ok" }
                                              : { label: "PACE", value: "--", sub: "AFTER 3 TIMED RUNS", lvl: "dim" } }
    function statHold() { return { label: "HOLD", value: co.num(co.activeAboard) + " / " + co.num(co.loadSize) + " T",
                                   sub: Number(bridge.cargoUsed) > 0 ? co.num(bridge.cargoUsed) + " T ABOARD" : "EMPTY",
                                   lvl: co.activeAboard > 0 ? "ok" : "dim" } }
    function statItem() { return { label: item() !== "" ? item() : "THIS ITEM", value: loads(co.loadsLeft),
                                   sub: co.num(co.activeRemaining) + " T STILL NEEDED", lvl: co.loadsLeft <= 1 ? "info" : "ok" } }
    function statStop() { return co.buyAt ? { label: "STATION", value: Number(co.buyAt.ly).toFixed(1) + " LY",
                                              sub: "PAD " + co.buyAt.pad + " // " + (Number(co.buyAt.stock) < 0 ? "PLENTY" : co.num(co.buyAt.stock) + " T"), lvl: "ok" }
                                          : { label: "STATION", value: "--", sub: co.searching ? "SEARCHING" : "NONE PICKED", lvl: "dim" } }
    readonly property var card: {
        var id = shownId
        if (!co) return { tag: "COLONY", lvl: "ok", kick: "", big: "", l2: "", l3: "", foot: "" }
        if (id === "danger") {
            var hull = Number(bridge.hullPercent)
            return { tag: "DANGER", lvl: "bad", kick: bridge.shieldState === "DOWN" ? "SHIELDS DOWN" : "ALERT",
                     big: hull >= 0 ? "HULL " + Math.round(hull) + "%" : "DANGER",
                     l2: bridge.alertLabel === "ACTIVE ALERTS" ? co.up(bridge.alertDetail) : "SHIELDS DOWN",
                     l3: Number(bridge.cargoUsed) > 0 ? co.num(bridge.cargoUsed) + " T OF CARGO ABOARD" : "",
                     bar: hull >= 0 ? hull / 100 : -1, foot: "GET CLEAR // BACK TO YOUR RUN WHEN IT'S OVER" }
        }
        if (id === "none") return { tag: "COLONY", lvl: "dim", kick: "NO CONSTRUCTION SITE YET", big: "NO PROJECT",
                                    l2: "DOCK AT YOUR BUILD SITE ONCE", l3: "SO THE BRIDGE CAN SEE WHAT IT NEEDS", foot: "" }
        if (id === "complete") return { tag: "COLONY // " + siteName, lvl: "ok", kick: siteName + " // " + siteSys, big: "SITE COMPLETE",
                                        l2: "EVERYTHING DELIVERED", l3: "NICE WORK, COMMANDER", bar: 1, foot: "" }
        if (id === "delivered") {
            var its = co.deliveredItems, tons = 0, main = its[0]
            for (var i = 0; i < its.length; i++) { tons += its[i].tons; if (its[i].tons > main.tons) main = its[i] }
            var left = -1
            for (var j = 0; j < co.req.length; j++) if (co.norm(co.req[j].name) === co.norm(main.name)) left = Number(co.req[j].remaining)
            return { tag: "DELIVERED // " + siteName, lvl: "ok", kick: "DELIVERED " + co.num(tons) + " T",
                     big: left === 0 ? co.up(main.name) + " DONE" : "+" + co.num(main.tons) + " T",
                     l2: "SITE NOW " + co.progress.toFixed(1) + "% BUILT",
                     l3: co.activeName !== "" ? "NEXT // " + item() + " // " + loads(co.loadsLeft) : "", flash: true,
                     stats: co.activeName !== "" ? [statSite(), statItem(), statPace()] : [statSite(), statPace()], foot: "" }
        }
        if (id === "wrong") return { tag: "COLONY // CHECK YOUR HOLD", lvl: "info", kick: "THE SITE DOESN'T NEED THIS", big: "WRONG CARGO",
                                     l2: co.up(wrongCargo), l3: "SELL IT OR DUMP IT BEFORE YOU HAUL", foot: "" }
        if (id === "hand") return { tag: "DOCKED // " + siteName, lvl: "ok", kick: "PRESS DELIVER // OR OPEN CONSTRUCTION SERVICES", big: "HAND OVER",
                                    l2: co.num(bridge.cargoUsed) + " T ABOARD", l3: siteName + " // " + siteSys, foot: "",
                                    stats: [statSite(), statItem(), statPace()] }
        if (id === "buyhere") return { tag: "DOCKED // " + co.up(co.buyAt.station), lvl: co.shortLoad ? "info" : "ok", kick: "OPEN THE COMMODITIES MARKET",
                                       big: "BUY " + co.num(co.buyNeed) + " T", l2: item(),
                                       l3: (co.shortLoad ? "NOT A FULL HOLD // " : "") + (Number(co.buyAt.price) > 0 ? co.num(co.buyAt.price) + " CR EACH" : co.up(co.buyAt.station)),
                                       band: co.shortLoad ? co.num(co.activeRemaining) + " T IS ALL THE SITE STILL NEEDS" : "",
                                       foot: "THEN // LAUNCH AND PLOT: SITE", stats: [statSite(), statPace(), statHold()] }
        if (id === "aboard") return { tag: docked ? "DOCKED // CARGO ABOARD" : "ON YOUR WAY // CARGO ABOARD", lvl: "ok", kick: item() + " ABOARD",
                                      big: co.num(co.activeAboard) + " OF " + co.num(co.loadSize) + " T", l2: "DELIVER TO " + siteName, l3: siteSys,
                                      foot: "THEN // PLOT: SITE", stats: [statSite(), statItem(), statPace()] }
        return { tag: "COLONY // NEXT RUN", lvl: co.shortLoad ? "info" : "ok", kick: co.shortLoad ? "LAST LOAD OF THIS ITEM" : "NEXT RUN // FULL HOLD",
                 big: "BUY " + co.num(co.buyNeed) + " T", l2: item(),
                 l3: co.buyAt ? "AT " + co.up(co.buyAt.station) + " // " + co.up(co.buyAt.system)
                              : co.searching ? "FINDING A STATION THAT SELLS IT..."
                              : searchedNone ? "NO STATION FOUND // TRY NEXT ITEM" : "FINDING A STATION THAT SELLS IT...",
                 band: co.shortLoad ? "NOT A FULL HOLD" : "", foot: co.buyAt ? "THEN // PLOT: BUY" : "",
                 stats: [statStop(), statHold(), statSite()] }
    }
    function col(k) { return k === "bad" ? Theme.bad : k === "info" ? Theme.info : k === "dim" ? Theme.dimText : Theme.ok }
    readonly property var stats: card.stats || []
    readonly property bool hasStats: stats.length > 0

    // ---------------------------------------------------------------- NEXT ITEM / NEXT STOP
    // Always there, so the screen doesn't jump around; dark with the reason when they can't help.
    readonly property bool itemOk: co && co.openItems.length > 1 && shownId !== "hand" && shownId !== "danger"
    readonly property string itemWhy: !co || !co.hasProject ? "NO PROJECT YET" : co.openItems.length < 2 ? "ONLY ONE ITEM LEFT" : "DELIVER WHAT'S ABOARD FIRST"
    readonly property bool stopOk: co && co.supplyMatches && co.stopList.length > 1 && !co.atSupply && (shownId === "run" || shownId === "delivered" || shownId === "aboard")
    readonly property string stopWhy: !co ? "" : co.atSupply ? "YOU'RE DOCKED AT THIS ONE" : co.searching ? "STILL SEARCHING" :
                                      !co.supplyMatches || co.supply.length === 0 ? "NO STATIONS FOUND YET" : co.stopList.length < 2 ? "ONLY ONE STATION FITS" : "NOT WHILE YOU'RE HANDING OVER"

    readonly property real keyH: Math.max(44, height * 0.15)
    readonly property real g: 12 * s

    // ---------------------------------------------------------------- screen
    Bezel {
        id: big
        x: 0; y: 0; width: ns.width; height: ns.height - ns.keyH - ns.g
        pad: 12 * ns.s
        readonly property real iw: width - pad * 2
        readonly property real ih: height - pad * 2
        readonly property color main: ns.col(ns.card.lvl)
        readonly property real m: Math.max(10, iw * 0.035)
        readonly property bool compact: ih < 300          // small windows drop the THEN line so nothing overlaps
        readonly property bool tight: ih < 230            // v121: smaller still -> no third line, no stat sub lines (text stays at the floor size)
        Item {
            id: face
            anchors.fill: parent
            Rectangle { anchors.fill: parent; visible: ns.card.lvl === "bad"
                gradient: Gradient { GradientStop { position: 0.0; color: "#18ff3a20" } GradientStop { position: 1.0; color: "#55ff3a20" } } }
            Rectangle { anchors.fill: parent; visible: !!ns.card.flash; color: "#127dff9c" }
            // the plate's NEXT STEP label names the screen, so no tag line: the room goes to the text
            Column {
                x: big.m; y: big.ih * 0.05; width: big.iw - big.m * 2
                spacing: big.ih * 0.01
                Text { text: ns.card.kick; width: parent.width; elide: Text.ElideRight; color: ns.card.lvl === "bad" ? Theme.bad : Theme.phosphor; opacity: 0.8
                       font.family: Theme.crtFont; font.pixelSize: Math.max(Theme.minCrt, big.ih * 0.066); font.letterSpacing: 3 * ns.s }
                Text { width: parent.width; text: ns.card.big; color: big.main; font.family: Theme.crtFont
                       font.pixelSize: Math.max(22, big.ih * (ns.hasStats ? 0.26 : 0.32)); font.letterSpacing: 6 * ns.s
                       fontSizeMode: Text.HorizontalFit; minimumPixelSize: 24; lineHeight: 0.85 }
                Text { width: parent.width; elide: Text.ElideRight; text: ns.card.l2; color: Theme.phosphor; font.family: Theme.crtFont
                       font.pixelSize: Math.max(Theme.minCrt, big.ih * (ns.hasStats ? 0.092 : 0.11)); font.letterSpacing: 4 * ns.s }
                Text { visible: !big.tight; width: parent.width; elide: Text.ElideRight; text: ns.card.l3; color: Theme.phosphor; opacity: 0.8; font.family: Theme.crtFont
                       font.pixelSize: Math.max(Theme.minCrt, big.ih * 0.064); font.letterSpacing: 3 * ns.s }
            }
            Column {
                x: big.m; width: big.iw - big.m * 2
                anchors.bottom: parent.bottom; anchors.bottomMargin: big.ih * 0.04
                spacing: big.ih * 0.025
                Row {
                    visible: !big.compact || !!ns.card.band
                    spacing: big.m
                    Rectangle {
                        visible: !!ns.card.band
                        width: bandT.implicitWidth + big.m * 1.4; height: bandT.implicitHeight + big.ih * 0.025
                        color: Qt.rgba(big.main.r, big.main.g, big.main.b, 0.15); border.color: big.main; border.width: Math.max(1, 3 * ns.s)
                        Text { id: bandT; anchors.centerIn: parent; text: ns.card.band || ""; color: big.main; font.family: Theme.crtFont
                               font.pixelSize: Math.max(Theme.minCrt, big.ih * 0.048); font.letterSpacing: 3 * ns.s }
                    }
                    Text { anchors.verticalCenter: parent.verticalCenter; visible: !!ns.card.foot && !big.compact; text: ns.card.foot || ""; color: Theme.dimText; font.family: Theme.crtFont
                           font.pixelSize: Math.max(Theme.minCrt, big.ih * 0.055); font.letterSpacing: 3 * ns.s }
                }
                BlockBar { visible: ns.card.bar !== undefined && ns.card.bar >= 0; width: parent.width; height: big.ih * 0.05; segments: 40
                           value: Math.max(0, ns.card.bar || 0); color: big.main }
                Item {
                    id: statRow
                    visible: ns.hasStats
                    width: parent.width; height: statInner.y + statInner.height
                    readonly property real gap: big.m
                    readonly property real cellW: ns.hasStats ? (width - gap * (ns.stats.length - 1)) / ns.stats.length : width
                    Rectangle { width: parent.width; height: Math.max(1, 2 * ns.s); color: Theme.dimText; opacity: 0.45 }
                    Row {
                        id: statInner
                        y: big.ih * 0.025; spacing: statRow.gap
                        Repeater {
                            model: ns.stats
                            Column {
                                width: statRow.cellW; spacing: 2 * ns.s
                                Text { width: parent.width; elide: Text.ElideRight; text: modelData.label; color: Theme.dimText; font.family: Theme.crtFont
                                       font.pixelSize: Math.max(Theme.minCrt, big.ih * 0.048); font.letterSpacing: 3 * ns.s }
                                Text { width: parent.width; text: modelData.value; color: ns.col(modelData.lvl); font.family: Theme.crtFont
                                       font.pixelSize: Math.max(Theme.minCrt, big.ih * 0.11); font.letterSpacing: 3 * ns.s
                                       fontSizeMode: Text.HorizontalFit; minimumPixelSize: Theme.minCrt }
                                Text { visible: !big.tight; width: parent.width; elide: Text.ElideRight; text: modelData.sub; color: Theme.phosphor; opacity: 0.85; font.family: Theme.crtFont
                                       font.pixelSize: Math.max(Theme.minCrt, big.ih * 0.046); font.letterSpacing: 2 * ns.s }
                            }
                        }
                    }
                }
            }
        }
    }

    // ---------------------------------------------------------------- keys under the screen
    Row {
        y: ns.height - ns.keyH; spacing: ns.g
        DeckKey {
            objectName: "nextItemKey"
            width: (ns.width - ns.g) / 2; height: ns.keyH; textBoost: 1.4
            title: "NEXT ITEM"
            legend: ns.co && ns.co.openItems.length > 0 ? "ITEM " + (ns.co.itemPos + 1) + " OF " + ns.co.openItems.length + " // " + ns.item() : "NOTHING TO HAUL"
            keyState: ns.itemOk ? "ready" : "unavailable"; unavailableReason: ns.itemWhy
            tooltip: "HAUL A DIFFERENT ITEM"; tooltipDetail: "STEPS THROUGH WHAT THE SITE STILL NEEDS"
            onActivated: ns.co.nextItem()
        }
        DeckKey {
            objectName: "nextStopKey"
            width: (ns.width - ns.g) / 2; height: ns.keyH; textBoost: 1.4
            title: "NEXT STOP"
            legend: ns.co && ns.co.buyAt && ns.co.stopPos >= 0 ? "STOP " + (ns.co.stopPos + 1) + " OF " + ns.co.stopList.length + " // " + Number(ns.co.buyAt.ly).toFixed(1) + " LY"
                    : ns.co && ns.co.buyAt ? Number(ns.co.buyAt.ly).toFixed(1) + " LY" : "NO STATION YET"
            keyState: ns.stopOk ? "ready" : "unavailable"; unavailableReason: ns.stopWhy
            tooltip: "BUY AT A DIFFERENT STATION"; tooltipDetail: "NEAREST FIRST // STATIONS THAT CAN FILL YOUR LOAD"
            onActivated: ns.co.nextStop()
        }
    }
}
