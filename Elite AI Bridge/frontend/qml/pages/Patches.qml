// PATCHES (page 16), 2.0.8. Commander > PATCHES, or click the patch on the header.
// Earned patches in colour, locked ones grey with how to get them. Pick one ACTIVE for the
// header, or none. Locked supporter patches only ever show here, never anywhere else.
import QtQuick
import "../skin"
import "../skin/patches/Patches.js" as Cat

Item {
    id: pp
    property var app
    signal denied(string title, string reason)
    signal notice(string title, string detail, string level)
    readonly property Item listTarget: listPlate
    readonly property Item cardTarget: cardPlate
    readonly property Item deckTarget: deck

    readonly property real s: Theme.s
    readonly property real g: Math.max(8, 14 * s)
    readonly property real deckH: height * 0.175
    readonly property real deckY: height - deckH
    readonly property real bodyH: deckY - g
    readonly property real listW: (width - g) * 0.62
    readonly property bool inControl: bridge.controlOwner !== "NONE" && bridge.controlOwner !== ""

    // v188: a SUPPORTER badge per year given (this year's shows locked until its code is in),
    // BRONZE to PLATINUM from the total of all years, TEST PILOT per year
    readonly property var supporter: Cat.supporterList(bridge.supporterOk, bridge.supporterTier, bridge.supporterTestPilotYears, bridge.supporterPatchTest,
                                                       bridge.supporterYears, new Date().getFullYear())
    // achievement patches (hexagons) arrive from the backend; empty until then
    readonly property var achievements: Cat.unlockAll((bridge.achievements && bridge.achievements.patches) ? bridge.achievements.patches : [], bridge.supporterPatchTest)
    readonly property var all: supporter.concat(achievements)
    readonly property var shown: Cat.headerPatch(String(bridge.activePatch), all)

    property string selectedKey: ""
    property bool codeOpen: false               // the SUPPORTER CODE box, right here over the page
    onVisibleChanged: if (!visible) codeOpen = false
    readonly property var sel: {
        for (var i = 0; i < all.length; i++) if (all[i].key === selectedKey) return all[i]
        if (shown) return shown
        return all.length ? all[0] : null
    }
    readonly property int earnedCount: {
        var n = 0
        for (var i = 0; i < all.length; i++) if (all[i].earned) n++
        return n
    }

    // one patch on the board: art, name, and a lit pip when it's the one on the header
    component Tile: Item {
        id: tile
        property var p
        readonly property bool picked: pp.sel && p && pp.sel.key === p.key
        readonly property bool onHeader: pp.shown && p && pp.shown.key === p.key
        Rectangle {
            anchors.fill: parent; radius: 8 * pp.s
            color: tile.picked ? Theme.t("#1a3a24") : (ta.containsMouse ? Theme.t("#0f2416") : "transparent")
            border.color: tile.picked ? Theme.ok : Theme.t("#2e4a36"); border.width: tile.picked ? 2 : 1
        }
        Image {
            id: art
            anchors.horizontalCenter: parent.horizontalCenter; y: 10 * pp.s
            width: Math.min(parent.width - 20 * pp.s, parent.height - nm.height - 26 * pp.s); height: width
            source: tile.p ? "../skin/patches/" + tile.p.art : ""
            sourceSize: Qt.size(width * 2, height * 2); smooth: true; mipmap: true
            opacity: tile.p && tile.p.earned ? 1 : 0.16
        }
        Text {
            visible: tile.p && !tile.p.earned
            anchors.centerIn: art
            text: "LOCKED"; color: Theme.dimText; font.family: Theme.crtFont; font.pixelSize: Theme.crt(16)
        }
        Rectangle {
            visible: tile.onHeader
            anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 8 * pp.s
            width: 12 * pp.s; height: width; radius: width / 2; color: Theme.ok
        }
        Text {
            id: nm
            anchors.horizontalCenter: parent.horizontalCenter; anchors.bottom: parent.bottom; anchors.bottomMargin: 8 * pp.s
            width: parent.width - 8 * pp.s; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight
            text: tile.p ? tile.p.name : ""
            color: tile.p && tile.p.earned ? Theme.phosphor : Theme.dimText
            font.family: Theme.crtFont; font.pixelSize: Theme.crt(17)
        }
        MouseArea { id: ta; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                    onClicked: { pp.selectedKey = tile.p.key; Theme.cue("tick") } }
    }

    // ================================================================= LEFT: THE BOARD
    Plate {
        id: listPlate
        x: 0; y: 0; width: pp.listW; height: pp.bodyH
        screwSize: 13 * pp.s
        Dymo { x: 26 * pp.s; y: 14 * pp.s; text: bridge.supporterPatchTest ? "YOUR PATCHES // PATCH TEST: ALL UNLOCKED"
                                                                         : "YOUR PATCHES // " + pp.earnedCount + " OF " + pp.all.length + " EARNED" }
        Bezel {
            id: lb
            x: 16 * pp.s; y: 58 * pp.s
            width: parent.width - 32 * pp.s; height: parent.height - y - 18 * pp.s
            pad: 12 * pp.s
            readonly property real sideM: lb.width * 0.04 + 14 * pp.s
            readonly property real topM: lb.height * 0.04 + 10 * pp.s
            Flickable {
                id: board
                x: lb.sideM; y: lb.topM
                width: lb.width - 2 * lb.sideM - 26 * pp.s; height: lb.height - 2 * lb.topM
                clip: true; contentHeight: boardCol.height; boundsBehavior: Flickable.StopAtBounds
                readonly property int cols: 7
                // three rows of patches show at once; the rest scroll (mouse wheel, drag, or the bar)
                readonly property real tw: Math.min((width - (cols - 1) * 10 * pp.s) / cols,
                                                    (height - 2 * 34 * pp.s - 5 * 12 * pp.s) / (3 * 1.12))
                Column {
                    id: boardCol
                    width: board.width; spacing: 12 * pp.s
                    Text { text: "SUPPORTER"; color: Theme.phosphor; opacity: 0.7; font.family: Theme.crtFont; font.pixelSize: Theme.crt(24) }
                    Grid {
                        columns: board.cols; columnSpacing: 10 * pp.s; rowSpacing: 10 * pp.s
                        Repeater { model: pp.supporter
                                   Tile { width: board.tw; height: board.tw * 1.12; p: modelData } }
                    }
                    Text { text: "ACHIEVEMENTS"; color: Theme.phosphor; opacity: 0.7; font.family: Theme.crtFont; font.pixelSize: Theme.crt(24) }
                    Text { visible: pp.achievements.length === 0; width: parent.width; wrapMode: Text.WordWrap
                           text: "NONE YET."; color: Theme.dimText; font.family: Theme.crtFont; font.pixelSize: Theme.crt(16) }
                    Grid {
                        columns: board.cols; columnSpacing: 10 * pp.s; rowSpacing: 10 * pp.s
                        Repeater { model: pp.achievements
                                   Tile { width: board.tw; height: board.tw * 1.12; p: modelData } }
                    }
                }
            }
            // scroll bar: drag the thumb or click the track
            Rectangle {
                id: bTrack
                visible: board.contentHeight > board.height + 2
                x: board.x + board.width + 12 * pp.s; y: board.y
                width: 12 * pp.s; height: board.height; radius: width / 2
                color: Theme.t("#1f7dff9c")
                readonly property real span: Math.max(1, board.contentHeight - board.height)
                Rectangle {
                    id: bThumb
                    width: parent.width; radius: width / 2
                    height: Math.max(30 * pp.s, bTrack.height * board.height / Math.max(1, board.contentHeight))
                    y: (bTrack.height - height) * board.contentY / bTrack.span
                    color: Theme.phosphor; opacity: 0.7
                }
                MouseArea {
                    anchors.fill: parent; anchors.margins: -8 * pp.s
                    function go(my) { board.contentY = Math.max(0, Math.min(bTrack.span, (my - bThumb.height / 2) / Math.max(1, bTrack.height - bThumb.height) * bTrack.span)) }
                    onPressed: (m) => go(m.y)
                    onPositionChanged: (m) => { if (pressed) go(m.y) }
                }
            }
        }
    }

    // ================================================================= RIGHT: THE PICKED ONE
    Plate {
        id: cardPlate
        x: pp.listW + pp.g; y: 0; width: pp.width - x; height: pp.bodyH
        screwSize: 13 * pp.s
        Dymo { x: 26 * pp.s; y: 14 * pp.s; text: "SELECTED PATCH" }
        Bezel {
            id: cb
            x: 16 * pp.s; y: 58 * pp.s
            width: parent.width - 32 * pp.s; height: parent.height - y - 18 * pp.s
            pad: 12 * pp.s
            readonly property real fs: Math.max(Theme.minCrt, Math.min(26 * pp.s, height / 16))
            Column {
                x: cb.width * 0.06 + 14 * pp.s; y: cb.height * 0.06 + 10 * pp.s
                width: cb.width - 2 * x
                spacing: cb.fs * 0.45
                Item {
                    width: parent.width; height: Math.min(parent.width * 0.62, cb.height * 0.42)
                    Image {
                        id: big
                        anchors.centerIn: parent
                        width: parent.height; height: width
                        source: pp.sel ? "../skin/patches/" + pp.sel.art : ""
                        sourceSize: Qt.size(width * 2, height * 2); smooth: true; mipmap: true
                        opacity: pp.sel && pp.sel.earned ? 1 : 0.18
                    }
                    Text { visible: pp.sel && !pp.sel.earned; anchors.centerIn: big
                           text: "LOCKED"; color: Theme.dimText; font.family: Theme.crtFont; font.pixelSize: cb.fs * 1.3 }
                }
                Text {
                    width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap
                    text: pp.sel ? pp.sel.name + (pp.sel.kind === "supporter" && pp.sel.sub === "tier" ? " SUPPORTER" : "") : ""
                    color: pp.sel && pp.sel.earned ? Theme.phosphor : Theme.dimText
                    font.family: Theme.crtFont; font.pixelSize: cb.fs * 1.35
                }
                Text {
                    width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap
                    readonly property bool onHeader: pp.sel && pp.shown && pp.sel.key === pp.shown.key
                    text: !pp.sel ? "" : (onHeader ? "● ON YOUR HEADER" : (pp.sel.earned ? "EARNED" : "LOCKED"))
                    color: onHeader ? Theme.ok : (pp.sel && pp.sel.earned ? Theme.phosphor : Theme.dimText)
                    font.family: Theme.crtFont; font.pixelSize: cb.fs
                }
                Text {
                    width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap
                    text: !pp.sel ? "" : (pp.sel.earned ? (pp.sel.kind === "supporter"
                              ? (pp.sel.sub === "testpilot" ? "OFFICIAL TEST PILOT // " + pp.sel.year + ". THANK YOU FOR TESTING."
                                 : pp.sel.sub === "year" ? (bridge.supporterFounding && pp.sel.year === 2026 ? "FOUNDING SUPPORTER" : "SUPPORTER") + " // " + pp.sel.year + ". THANK YOU."
                                 : (bridge.supporterFounding ? "FOUNDING SUPPORTER // " : "") + "YOUR TOTAL, ALL YEARS ADDED UP. THANK YOU.")
                              : String(pp.sel.how || "").toUpperCase())
                           : String(pp.sel.how || "").toUpperCase())
                    color: Theme.phosphor; opacity: 0.85
                    font.family: Theme.crtFont; font.pixelSize: Math.max(Theme.minCrt, cb.fs * 0.85); lineHeight: 1.1
                }
                // only until a code is in
                Text {
                    visible: !bridge.supporterOk
                    width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap
                    topPadding: cb.fs * 0.6
                    text: "GOT A CODE BY EMAIL? PRESS SUPPORTER CODE BELOW."
                    color: Theme.info; font.family: Theme.crtFont; font.pixelSize: Math.max(Theme.minCrt, cb.fs * 0.85)
                }
            }
        }
    }

    // ================================================================= DECK
    Plate {
        id: deck
        x: 0; y: pp.deckY; width: pp.width; height: pp.deckH
        dark: true; screwSize: 13 * pp.s
        Dymo { x: 26 * pp.s; y: 14 * pp.s; text: "ACTIONS // PATCHES" }
        readonly property real keyH: Math.min(height - 66 * pp.s, 150 * pp.s)
        readonly property real keyY: 52 * pp.s + (height - 66 * pp.s - keyH) / 2
        readonly property real cancelW: 270 * pp.s
        readonly property real keyW: 250 * pp.s
        Row {
            id: dRow
            x: 26 * pp.s; y: deck.keyY; spacing: 16 * pp.s
            DeckKey {
                width: deck.keyW; height: deck.keyH
                title: "SET ACTIVE"; legend: pp.sel ? "SHOW " + pp.sel.name : "PICK A PATCH"
                keyState: pp.sel && pp.sel.earned ? "ready" : "unavailable"
                unavailableReason: !pp.sel ? "PICK A PATCH FIRST" : "THAT PATCH IS LOCKED"
                tooltip: "SHOW THIS PATCH ON THE HEADER"; tooltipDetail: "BESIDE THE TITLE, ON EVERY PAGE"
                onActivated: { bridge.setActivePatch(pp.sel.key); pp.notice("PATCH SET", pp.sel.name + " IS ON YOUR HEADER", "ok") }
                onDenied: (r) => pp.denied("SET ACTIVE UNAVAILABLE", r)
            }
            DeckKey {
                width: deck.keyW; height: deck.keyH
                title: "NO PATCH"; legend: String(bridge.activePatch) === "NONE" ? "HEADER IS CLEAR" : "CLEAR THE HEADER"
                keyState: pp.earnedCount > 0 ? "ready" : "unavailable"
                unavailableReason: "NO PATCHES EARNED YET"
                tooltip: "SHOW NO PATCH ON THE HEADER"; tooltipDetail: "SET ACTIVE BRINGS ONE BACK"
                onActivated: { bridge.setActivePatch("NONE"); pp.notice("NO PATCH", "THE HEADER SHOWS NONE // SET ACTIVE BRINGS ONE BACK", "info") }
                onDenied: (r) => pp.denied("NO PATCH UNAVAILABLE", r)
            }
            DeckKey {
                width: deck.keyW; height: deck.keyH
                title: "SUPPORTER CODE"; legend: bridge.supporterOk ? "YOUR CODE IS IN" : "PASTE YOUR CODE"
                tooltip: "PASTE A SUPPORTER OR TEST PILOT CODE"; tooltipDetail: "FROM YOUR EMAIL"
                onActivated: pp.codeOpen = true
            }
        }
        Item {
            x: deck.width - deck.cancelW - 40 * pp.s; y: deck.keyY; width: deck.cancelW; height: deck.keyH
            Glow { target: ck; color: "#ff5040"; spread: 34 * pp.s; radius: 8 * pp.s; intensity: pp.inControl ? 0.8 : 0 }
            DeckKey {
                id: ck
                anchors.fill: parent
                title: "CANCEL"; legend: "STOP ALL AUTOMATION"
                cap: "red"; hazard: true
                tooltip: "STOP ALL AUTOMATION"; tooltipDetail: "BRIDGE RELEASES YOUR CONTROLS"
                onActivated: bridge.requestCommand("cancel")
            }
        }
    }

    // ================================================================= SUPPORTER CODE BOX
    SupporterCodePanel {
        anchors.fill: parent
        z: 60
        open: pp.codeOpen
        onCloseRequested: pp.codeOpen = false
        onNotice: (t, d, l) => pp.notice(t, d, l)
    }
}
