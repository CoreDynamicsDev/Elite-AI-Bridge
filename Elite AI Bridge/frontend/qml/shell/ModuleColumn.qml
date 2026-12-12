// Left column shared by every page: module buttons, AI COMMS screen, AI session line,
// and the compact voice block (scope, PTT, talk level).
import QtQuick
import "../skin"

Item {
    id: col
    property var app
    property alias moduleRepeater: rep
    property alias guideTarget: guide
    property alias voiceTarget: voiceBlock    // setup wizard lights it
    signal modulePicked(int page)

    readonly property real s: Theme.s

    // Grouped column (v80, 2026-11-17). [title, subtitle, page] for a single module, or
    // [title, subtitle, -1, [[name, page], ...]] for a group. Only the group holding the page
    // you're on is open; its pages sit two to a row under the header. EXOBIOLOGY waits here
    // (page 99, hidden) until that page exists. A child can carry a view: BOUNTIES is the
    // Combat page on its Bounty Hunting view (view 1); COMBAT is the Tactical view (view 0).
    readonly property var modules: [
        ["FLIGHT DECK", "SHIP + ROUTE + LOG", 0],
        ["NAVIGATION", "ROUTE COMPUTER", 1],
        ["ACTIVITIES", "COMBAT, TRADE, MISSIONS + 3", -1,
            [["COMBAT", 2, 0], ["BOUNTIES", 2, 1], ["TRADE", 3], ["MISSIONS", 15], ["MINING", 13], ["COLONY", 4]]],
        ["COMMANDER", "RECORDS, ENGINEERING + 1", -1,
            [["RECORDS", 5], ["ENGINEERING", 14], ["PATCHES", 16]]],
        ["SETUP", "SYSTEM SETTINGS", 8]
    ]
    // last key used in each group ({group: child index}), so the header takes you back there
    property var groupLast: ({})
    function groupPages(gi) { var g = modules[gi][3] || []; var out = []; for (var i = 0; i < g.length; i++) out.push(g[i][1]); return out }
    function groupOpen(gi) { var ps = groupPages(gi); for (var i = 0; i < ps.length; i++) if (col.isActive(ps[i])) return true; return false }
    function groupTarget(gi) {
        var ps = groupPages(gi)
        for (var i = 0; i < ps.length; i++) if (col.isActive(ps[i])) return ps[i]
        var last = col.groupLast[gi]
        return ps[(last !== undefined && last < ps.length) ? last : 0]
    }
    // is this child key the one on screen (page, and view when it has one)
    function childActive(c) {
        if (!c || !col.isActive(c[1])) return false
        return c.length < 3 || c[2] < 0 || col.app.combatView === c[2]
    }
    function pickChild(gi, c) {
        var kids = modules[gi][3] || []
        for (var i = 0; i < kids.length; i++)
            if (kids[i][0] === c[0]) { var m = Object.assign({}, col.groupLast); m[gi] = i; col.groupLast = m }
        if (c.length >= 3 && c[2] >= 0) col.app.openCombatView(c[2])
        else col.modulePicked(c[1])
    }
    function pickHeader(gi) {
        var kids = modules[gi][3] || []
        for (var i = 0; i < kids.length; i++) if (col.childActive(kids[i])) return
        var last = col.groupLast[gi]
        col.pickChild(gi, kids[(last !== undefined && last < kids.length) ? last : 0])
    }
    function pick(page) { col.modulePicked(page) }
    // Static rows (built once, so tour highlights never point at a deleted button):
    // top modules, group headers, and every group's pages two to a row (hidden while closed).
    readonly property var rows: {
        var out = []
        for (var i = 0; i < modules.length; i++) {
            var m = modules[i]
            if (m[2] >= 0) { out.push({ kind: "top", title: m[0], sub: m[1], page: m[2], group: -1 }); continue }
            out.push({ kind: "group", title: m[0], sub: m[1], page: -1, group: i })
            for (var j = 0; j < m[3].length; j += 2)
                out.push({ kind: "pair", group: i, page: -1, a: m[3][j], b: (j + 1 < m[3].length ? m[3][j + 1] : null) })
        }
        return out
    }
    // "?" beside a module: go to that page (if needed) and play its spoken walkthrough
    function startTour(page, tourPage) {
        if (!col.isActive(page)) { col.pick(page); tourPage = page === 0 ? 12 : page }
        bridge.markTourWatched(page)
        Qt.callLater(function () { bridge.startPageHelp(tourPage) })
    }
    function isActive(page) {
        var p = col.app.currentPage
        if (page === 8) return p === 6 || p === 7 || p === 8 || p === 9 || p === 10 || p === 11 || p === 17
        return p === page
    }

    Plate { anchors.fill: parent; screwSize: 14 * col.s }

    Dymo { x: 26 * col.s; y: 20 * col.s; text: "MODULE SELECT" }

    // tour highlight target for the whole module bank
    Item {
        id: guide
        x: 14 * col.s; y: buttons.y - 10 * col.s
        width: parent.width - 28 * col.s
        height: buttons.height + 20 * col.s
    }
    Column {
        id: buttons
        x: 22 * col.s; y: 62 * col.s
        width: parent.width - 44 * col.s
        spacing: 9 * col.s
        Repeater {
            id: rep
            model: col.rows
            // module button + its own small "?" tour button (2026-10-10). The dot under the "?"
            // is amber until that page's tour has been watched once.
            Item {
                id: row
                required property var modelData
                readonly property bool pair: modelData.kind === "pair"
                readonly property bool isGroup: modelData.kind === "group"
                readonly property bool open: modelData.group >= 0 && col.groupOpen(modelData.group)
                visible: !pair || open
                width: buttons.width
                height: !visible ? 0 : (pair ? Math.max(30, 50 * col.s) : Math.max(38, 68 * col.s))
                readonly property real tourW: 58 * col.s
                readonly property real gap: 8 * col.s
                // pages this row stands for (the full tour finds buttons by these)
                readonly property int page: isGroup ? -1 : modelData.page
                readonly property var pages: pair ? [modelData.a[1]].concat(modelData.b ? [modelData.b[1]] : [])
                                                  : (isGroup ? col.groupPages(modelData.group) : [modelData.page])
                // the button to light for one page during the full tour
                function targetFor(p) {
                    if (pair) return (modelData.b && p === modelData.b[1]) ? keyB : keyA
                    return row
                }
                // what "?" tours: Flight Deck plays help page 12; Setup the tab you're on; a group the page you're on in it
                readonly property int tourModule: isGroup ? col.groupTarget(modelData.group) : page
                readonly property int tourPage: tourModule === 0 ? 12 : (tourModule === 8 && col.isActive(8) ? col.app.currentPage : tourModule)
                readonly property bool watched: (bridge.tourWatched || []).indexOf(tourModule) >= 0
                LitButton {
                    visible: !row.pair
                    width: parent.width - row.tourW - row.gap; height: parent.height
                    title: row.isGroup ? row.modelData.title + (row.open ? "  \u25BE" : "  \u25B8") : (row.modelData.title || "")
                    sub: row.modelData.sub || ""
                    on: row.isGroup ? false : col.isActive(row.page)
                    tooltip: row.isGroup && !row.open ? "OPEN " + row.modelData.title : ""
                    onActivated: { if (row.isGroup) col.pickHeader(row.modelData.group); else col.pick(row.page) }
                }
                LitButton {
                    visible: !row.pair
                    x: parent.width - row.tourW; width: row.tourW; height: parent.height
                    title: "?"; pip: false; centered: true
                    tooltip: "TOUR THIS PAGE"
                    available: !col.app.firstOrientationActive
                    unavailableReason: "THE FULL TOUR IS RUNNING"
                    onActivated: col.startTour(row.tourModule, row.tourPage)
                    Rectangle { anchors.horizontalCenter: parent.horizontalCenter; y: parent.height - 16 * col.s
                                width: 9 * col.s; height: width; radius: width / 2
                                color: row.watched ? "#1a1c18" : Theme.info; border.color: "#0a0a09"; border.width: 1 }
                }
                // two pages side by side inside an open group
                Row {
                    visible: row.pair
                    x: 18 * col.s; spacing: row.gap
                    readonly property real w: (row.width - 18 * col.s - row.gap) / 2
                    LitButton { id: keyA; width: parent.w; height: row.height; fitTitle: true
                                title: row.pair ? row.modelData.a[0] : ""
                                on: row.pair && col.childActive(row.modelData.a)
                                onActivated: col.pickChild(row.modelData.group, row.modelData.a) }
                    LitButton { id: keyB; visible: row.pair && row.modelData.b !== null; width: parent.w; height: row.height; fitTitle: true
                                title: row.pair && row.modelData.b ? row.modelData.b[0] : ""
                                on: row.pair && row.modelData.b !== null && col.childActive(row.modelData.b)
                                onActivated: col.pickChild(row.modelData.group, row.modelData.b) }
                }
            }
        }
    }

    // ---------- AI COMMS
    Dymo { id: commsTape; x: 26 * col.s; y: buttons.y + buttons.height + 24 * col.s; text: "AI COMMS"; small: true }
    Bezel {
        id: commsBezel
        x: 18 * col.s; y: commsTape.y + commsTape.height + 10 * col.s
        width: parent.width - 36 * col.s
        height: Math.max(80 * col.s, sessionLine.y - y - 12 * col.s)
        pad: 10 * col.s
        PhosphorList {
            id: comms
            anchors.fill: parent; anchors.margins: 12 * col.s
            anchors.bottomMargin: 34 * col.s
            stickToEnd: true
            fontSize: Math.max(13, 21 * col.s)
            model: bridge.aiCommsRows
            delegate: Text {
                required property var modelData
                width: comms.list.width
                readonly property bool cmdr: String(modelData.speaker || "").toUpperCase() === "CMDR"
                text: (cmdr ? "CMDR> " : "BRIDGE> ") + String(modelData.text || "")
                color: cmdr ? "#b9c7bb" : Theme.ok
                font.family: Theme.crtFont; font.pixelSize: comms.fontSize
                wrapMode: Text.WordWrap; lineHeight: 0.95
                bottomPadding: 8 * col.s
            }
        }
        Text {
            visible: comms.list.count === 0
            x: 12 * col.s; y: 12 * col.s; width: parent.width - 24 * col.s
            text: "HOLD PTT AND ASK THE BRIDGE WHAT YOU WANT TO DO."
            color: Theme.dimText; wrapMode: Text.WordWrap
            font.family: Theme.crtFont; font.pixelSize: Math.max(13, 21 * col.s)
        }
        Text {
            x: 12 * col.s; anchors.bottom: parent.bottom; anchors.bottomMargin: 8 * col.s
            width: parent.width - 24 * col.s; elide: Text.ElideRight
            readonly property bool thinking: String(bridge.aiCopilotStatus || "").toUpperCase().indexOf("THINK") >= 0
            text: String(bridge.aiCopilotStatus || "READY").toUpperCase() + " // HOLD PTT"
            color: thinking ? Theme.info : Theme.dimText
            font.family: Theme.crtFont; font.pixelSize: Math.max(12, 18 * col.s)
        }
    }
    Text {
        id: sessionLine
        x: 24 * col.s; y: voiceBlock.y - height - 12 * col.s
        width: parent.width - 48 * col.s; elide: Text.ElideRight
        text: bridge.bridgeMode === "CORE" ? "AI SESSION // OFF // CORE MODE"
              : "AI SESSION // " + bridge.aiCalls + " REQ // " + bridge.aiEstimatedCostText
        color: Theme.plateText; opacity: 0.85
        font.family: Theme.labelFont; font.pixelSize: Math.max(9, 13 * col.s); font.letterSpacing: 2 * col.s
    }

    // ---------- VOICE
    Item {
        id: voiceBlock
        x: 18 * col.s; width: parent.width - 36 * col.s
        height: 214 * col.s
        anchors.bottom: parent.bottom; anchors.bottomMargin: 20 * col.s
        Rectangle { anchors.fill: parent; radius: 4 * col.s; color: "#1e1d19"; border.color: "#000"; border.width: 1; opacity: 0.6 }
        Dymo { x: 10 * col.s; y: -8 * col.s; text: "VOICE"; small: true }

        // voice scope: same shape and colour as the in-game overlay (bridge.bridgeActivity)
        VoiceScope {
            id: scope
            x: 12 * col.s; y: 22 * col.s
            width: 100 * col.s; height: width
            activity: bridge.bridgeActivity
            k: Math.max(0.7, Theme.s); rim: 7 * col.s
        }

        Column {
            x: scope.x + scope.width + 14 * col.s; y: 34 * col.s
            width: parent.width - x - 10 * col.s
            spacing: 10 * col.s
            Row {
                spacing: 10 * col.s
                Lamp { width: 22 * col.s; height: width; anchors.verticalCenter: parent.verticalCenter
                       lit: bridge.voiceMode === "LISTENING" ? "g" : (bridge.pttStatus === "NOT MAPPED" ? "a" : "") }
                Text {
                    anchors.verticalCenter: parent.verticalCenter
                    text: bridge.voiceMode === "LISTENING" ? "PTT // LISTENING" : (bridge.pttStatus === "NOT MAPPED" ? "PTT // NOT MAPPED" : "PTT // HOLD")
                    color: Theme.plateText; font.family: Theme.labelFont; font.pixelSize: Math.max(9, 14 * col.s); font.letterSpacing: 2 * col.s
                }
            }
            Text {
                width: parent.width; elide: Text.ElideRight
                text: bridge.bridgeActivity === "IDLE" ? "VOICE // READY" : bridge.bridgeActivityTitle
                color: Theme.plateText; opacity: 0.75; font.family: Theme.labelFont; font.pixelSize: Math.max(8, 12 * col.s); font.letterSpacing: 2 * col.s
            }
        }
        Text {
            x: 12 * col.s; y: talk.y - height - 4 * col.s
            text: "TALK LEVEL"
            color: Theme.plateText; opacity: 0.8; font.family: Theme.labelFont; font.pixelSize: Math.max(8, 12 * col.s); font.letterSpacing: 2 * col.s
        }
        SelectorRow {
            id: talk
            x: 12 * col.s; y: parent.height - buttonHeight - 12 * col.s
            readonly property var values: ["OFF", "IMPORTANT", "MOST"]
            options: ["QUIET", "BALANCED", "TALKATIVE"]     // same stored values; "OFF" still spoke safety alerts
            currentIndex: Math.max(0, values.indexOf(String(bridge.voiceAttentionMode || "IMPORTANT")))
            buttonHeight: 44 * col.s
            buttonWidth: (parent.width - 24 * col.s - spacing * 2) / 3
            onPicked: (index) => { if (index !== currentIndex) bridge.setVoiceAttention(values[index]) }
        }
    }
}
