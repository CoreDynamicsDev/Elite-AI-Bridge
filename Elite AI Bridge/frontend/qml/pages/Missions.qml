// MISSIONS (page 15), v80 2026-11-17. Approved mockups missions_page_v2 / missions_grouped_v4.
// Journal facts only: every active mission soonest first, the picked one in full, and what
// you finished this game session. Data: bridge.missions (backend_host _missions_extras).
import QtQuick
import "../skin"

Item {
    id: ms
    property var app
    signal denied(string title, string reason)
    signal notice(string title, string detail, string level)
    readonly property Item lampsTarget: viewStrip
    readonly property Item listTarget: listPlate
    readonly property Item cardTarget: cardPlate
    readonly property Item sessionTarget: sessPlate
    readonly property Item deckTarget: deck

    readonly property real s: Theme.s
    readonly property real g: Math.max(8, 14 * s)
    readonly property real stripH: 88 * s
    readonly property real deckH: height * 0.175
    readonly property real deckY: height - deckH
    readonly property real bodyY: stripH + g
    readonly property real bodyH: deckY - g - bodyY
    readonly property real listW: (width - g) * 0.64

    readonly property var m: bridge.missions || ({})
    readonly property var rows: m.rows || []
    readonly property var lamps: m.lamps || ({})
    readonly property bool bindsReady: bridge.eliteControlsReady
    readonly property string bindsReason: String(bridge.eliteControlReason || "") !== "" ? String(bridge.eliteControlReason).toUpperCase() : "ELITE KEY BINDS NOT FOUND // SEE SETUP > CONTROLS"
    readonly property string bstate: String(bridge.bridgeState || "").toUpperCase()
    readonly property bool inControl: bridge.controlOwner !== "NONE" && bridge.controlOwner !== ""

    // the picked mission, kept by its MissionID; first (soonest) when nothing is picked
    property string selectedId: ""
    // v120: SELECTED MISSION and THIS SESSION share the right side as tabs (each gets the full height);
    // picking a mission shows it
    property int rightTab: 0
    onSelectedIdChanged: if (selectedId !== "") rightTab = 0
    component RightTabs: Row {
        x: 20 * ms.s; y: 10 * ms.s
        spacing: 10 * ms.s
        Repeater {
            model: ["SELECTED MISSION", "THIS SESSION" + ((ms.m.session || []).length > 0 ? " (" + (ms.m.session || []).length + ")" : "")]
            LitButton {
                width: (cardPlate.width - 40 * ms.s - 10 * ms.s) / 2; height: Math.max(34, 46 * ms.s)
                title: modelData; textScale: 1.55; fitTitle: true
                on: ms.rightTab === index
                onActivated: ms.rightTab = index
            }
        }
    }
    readonly property int selIndex: {
        for (var i = 0; i < rows.length; i++) if (rows[i].id === selectedId) return i
        return rows.length ? 0 : -1
    }
    readonly property var sel: selIndex >= 0 ? rows[selIndex] : null

    function up(x) { return String(x || "").toUpperCase() }
    function num(v) { return Math.round(Number(v) || 0).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ",") }
    function leftText(sec) {
        if (sec === undefined || sec < 0) return "-"
        var mins = Math.floor(sec / 60)
        if (mins >= 1440) return Math.floor(mins / 1440) + "D " + Math.floor((mins % 1440) / 60) + "H"
        if (mins >= 60) return Math.floor(mins / 60) + "H " + (mins % 60) + "M"
        return mins + "M"
    }
    function leftColor(sec) { return sec >= 0 && sec < 900 ? Theme.bad : (sec >= 0 && sec < 3600 ? Theme.info : Theme.phosphor) }
    function whereText(r) {
        if (!r) return ""
        if (r.atStation) return (r.station || r.system) + " // DOCKED HERE"
        if (r.inSystem) return (r.station ? r.station + " // " : "") + "IN THIS SYSTEM"
        var ly = Number(r.ly)
        return (r.station ? r.station : "") + (ly >= 0 ? (r.station ? " // " : "") + ly.toFixed(1) + " LY" : "")
    }

    // ================================================================= STATUS STRIP
    Plate {
        id: viewStrip
        x: 0; y: 0; width: ms.width; height: ms.stripH
        screwSize: 11 * ms.s
        Item {
            id: countBox
            x: 26 * ms.s; y: 8 * ms.s; width: 470 * ms.s; height: ms.stripH - 16 * ms.s
            Text { anchors.verticalCenter: parent.verticalCenter
                   text: ms.rows.length + " ACTIVE  //  " + (ms.m.limit || 20) + " MAX"; color: Theme.plateText
                   font.family: Theme.labelFont; font.weight: Font.DemiBold; font.pixelSize: Math.max(11, 24 * ms.s); font.letterSpacing: 3 * ms.s }
        }
        StatusPanel {
            x: countBox.x + countBox.width + 30 * ms.s; y: 6 * ms.s
            width: viewStrip.width - x - 22 * ms.s; height: ms.stripH - 12 * ms.s
            items: [["EXPIRING < 1 HOUR", ms.lamps.hour ? "a" : ""], ["EXPIRING < 15 MIN", ms.lamps.quarter ? "r" : ""],
                    ["HAND IN HERE", ms.lamps.handIn ? "a" : ""], ["CARGO ABOARD", ms.lamps.cargo ? "a" : ""],
                    ["TARGET IN SYSTEM", ms.lamps.target ? "a" : ""], ["FAILED", ms.lamps.failed ? "a" : ""],
                    ["MISSION LIMIT", ms.lamps.limit ? "a" : ""]]
        }
    }

    // ================================================================= ACTIVE MISSIONS (largest)
    Plate {
        id: listPlate
        x: 0; y: ms.bodyY; width: ms.listW; height: ms.bodyH
        screwSize: 13 * ms.s
        Dymo { x: 26 * ms.s; y: 14 * ms.s; text: "ACTIVE MISSIONS // SOONEST FIRST" }
        Bezel {
            id: lb
            x: 16 * ms.s; y: 50 * ms.s; width: parent.width - 32 * ms.s; height: parent.height - 66 * ms.s
            pad: 12 * ms.s
            readonly property real iw: width - pad * 2
            // v120: rows fill the list (at least 7 missions' worth), never below the floor
            readonly property real fs: Math.max(Theme.crt(22), Math.min(Theme.crt(30, 24), (height - 90 * ms.s) / (Math.max(7, ms.rows.length) * 2.45)))
            readonly property var cx: [0.0, 0.13, 0.50, 0.80, 1.0]   // left | mission | destination | reward (right)
            Text { x: 20 * ms.s; y: 10 * ms.s; width: lb.iw - 40 * ms.s; elide: Text.ElideRight
                   text: ms.rows.length + " ACTIVE // " + (ms.m.readyCount || 0) + " CAN BE HANDED IN HERE // " + ms.num(ms.m.rewards) + " CR IN REWARDS"
                   color: Theme.ok; font.family: Theme.crtFont; font.pixelSize: Math.max(Theme.minCrt, lb.fs * 0.85) }
            Item {
                id: head
                x: 20 * ms.s; y: Math.max(44 * ms.s, lb.fs * 1.5); width: lb.iw - 40 * ms.s; height: lb.fs
                Repeater {
                    model: [["TIME LEFT", 0, 0], ["MISSION", 1, 0], ["GO TO", 2, 0], ["REWARD", 4, 1]]
                    Text { x: modelData[2] === 0 ? head.width * lb.cx[modelData[1]] : head.width * lb.cx[modelData[1]] - width
                           text: modelData[0]; color: Theme.dimText; font.family: Theme.crtFont; font.pixelSize: Math.max(Theme.minCrt, lb.fs * 0.72) }
                }
            }
            ListView {
                id: list
                x: 20 * ms.s; y: head.y + head.height + 6 * ms.s
                width: lb.iw - 40 * ms.s; height: lb.height - y - 14 * ms.s
                clip: true; boundsBehavior: Flickable.StopAtBounds
                model: ms.rows
                delegate: Item {
                    required property var modelData
                    required property int index
                    width: list.width; height: lb.fs * 2.35
                    readonly property bool picked: index === ms.selIndex
                    Rectangle { anchors.fill: parent; visible: parent.picked; color: Theme.t("#2a7dff9c"); border.color: Theme.t("#807dff9c"); border.width: 1 }
                    Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: Theme.t("#1f7dff9c") }
                    Text { x: 4 * ms.s; y: 4 * ms.s; text: (parent.picked ? ">" : " ") + ms.leftText(modelData.left)
                           color: ms.leftColor(modelData.left); font.family: Theme.crtFont; font.pixelSize: lb.fs * 1.05 }
                    Text { x: parent.width * lb.cx[1]; y: 4 * ms.s; width: parent.width * (lb.cx[2] - lb.cx[1]) - 12 * ms.s; elide: Text.ElideRight
                           text: modelData.name; color: Theme.phosphor; font.family: Theme.crtFont; font.pixelSize: lb.fs }
                    Text { x: parent.width * lb.cx[1]; y: lb.fs * 1.2; width: parent.width * (lb.cx[2] - lb.cx[1]) - 12 * ms.s; elide: Text.ElideRight
                           text: modelData.type + " // " + modelData.need; color: modelData.done || modelData.ready ? Theme.ok : Theme.dimText
                           font.family: Theme.crtFont; font.pixelSize: Math.max(Theme.minCrt, lb.fs * 0.72) }
                    Text { x: parent.width * lb.cx[2]; y: 4 * ms.s; width: parent.width * (lb.cx[3] - lb.cx[2]) + 40 * ms.s; elide: Text.ElideRight
                           text: modelData.system || "-"; color: modelData.inSystem ? Theme.ok : Theme.phosphor; font.family: Theme.crtFont; font.pixelSize: lb.fs }
                    Text { x: parent.width * lb.cx[2]; y: lb.fs * 1.2; width: parent.width * (lb.cx[3] - lb.cx[2]) + 40 * ms.s; elide: Text.ElideRight
                           text: ms.whereText(modelData); color: modelData.inSystem ? Theme.ok : Theme.dimText; font.family: Theme.crtFont; font.pixelSize: Math.max(Theme.minCrt, lb.fs * 0.72) }
                    Text { x: parent.width - width - 6 * ms.s; y: 4 * ms.s; text: modelData.reward > 0 ? ms.num(modelData.reward) + " CR" : "-"
                           color: Theme.ok; font.family: Theme.crtFont; font.pixelSize: lb.fs }
                    Text { visible: modelData.ready; x: parent.width - width - 6 * ms.s; y: lb.fs * 1.2; text: "HAND IN HERE"
                           color: Theme.ok; font.family: Theme.crtFont; font.pixelSize: Math.max(Theme.minCrt, lb.fs * 0.72) }
                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                                onClicked: { if (!parent.picked) Theme.cue("click"); ms.selectedId = modelData.id } }
                }
            }
            Text {
                visible: ms.rows.length === 0
                x: 20 * ms.s; y: head.y + head.height + 18 * ms.s; width: lb.iw - 40 * ms.s
                wrapMode: Text.WordWrap; color: Theme.dimText; font.family: Theme.crtFont; font.pixelSize: lb.fs
                text: ms.m.loading ? "READING YOUR JOURNALS FOR MISSIONS..."
                      : "NO ACTIVE MISSIONS.\nTAKE ONE FROM A STATION'S MISSION BOARD AND IT SHOWS UP HERE, WITH THE TIME LEFT AND WHERE TO GO."
            }
        }
    }

    // ================================================================= SELECTED MISSION
    Plate {
        id: cardPlate
        x: ms.listW + ms.g; y: ms.bodyY; width: ms.width - x; height: ms.bodyH
        visible: ms.rightTab === 0
        screwSize: 13 * ms.s
        RightTabs { id: cardTabs }
        Bezel {
            id: cb
            x: 16 * ms.s; y: cardTabs.y + cardTabs.height + 10 * ms.s; width: parent.width - 32 * ms.s; height: parent.height - y - 16 * ms.s
            pad: 12 * ms.s
            readonly property real fs: Math.max(Theme.crt(22), Math.min(Theme.crt(32, 26), height / 12))   // v120: fills the tall panel
            readonly property real lfs: Math.max(Theme.minCrt, fs * 0.85)
            readonly property real labW: Math.max(150 * ms.s, lfs * 6.2)
            Column {
                visible: ms.sel !== null
                x: 20 * ms.s; y: 12 * ms.s; width: cb.width - cb.pad * 2 - 40 * ms.s; spacing: 6 * ms.s
                Text { text: ms.sel ? ms.sel.name : ""; color: Theme.screen; font.family: Theme.crtFont; font.pixelSize: cb.fs * 1.35; width: parent.width; elide: Text.ElideRight }
                Text { text: ms.sel ? ms.sel.type + (ms.sel.wing ? " // WING" : "") + (ms.sel.giver ? " // FOR " + ms.sel.giver : "") : ""
                       color: Theme.dimText; font.family: Theme.crtFont; font.pixelSize: cb.lfs; width: parent.width; elide: Text.ElideRight }
                Item { width: 1; height: 6 * ms.s }
                Repeater {
                    model: ms.sel ? [
                        ["TIME LEFT", ms.leftText(ms.sel.left) + (ms.sel.expires ? " // RUNS OUT " + ms.sel.expires : ""), ms.leftColor(ms.sel.left)],
                        ["GO TO", (ms.sel.system || "-") + (ms.sel.inSystem ? " // YOU ARE HERE" : (Number(ms.sel.ly) >= 0 ? " // " + Number(ms.sel.ly).toFixed(1) + " LY" : "")), ms.sel.inSystem ? Theme.ok : Theme.phosphor],
                        ["STATION", ms.sel.station || "-", ms.sel.atStation ? Theme.ok : Theme.phosphor],
                        ["NEED", ms.sel.need, ms.sel.done || ms.sel.ready ? Theme.ok : Theme.phosphor],
                        ["REWARD", ms.sel.reward > 0 ? ms.num(ms.sel.reward) + " CR" : "-", Theme.ok]] : []
                    Row {
                        required property var modelData
                        spacing: 14 * ms.s
                        Text { width: cb.labW; text: modelData[0]; color: Theme.dimText; font.family: Theme.crtFont; font.pixelSize: cb.lfs }
                        Text { width: cb.width - cb.pad * 2 - 40 * ms.s - cb.labW - 14 * ms.s; elide: Text.ElideRight
                               text: modelData[1]; color: modelData[2]; font.family: Theme.crtFont; font.pixelSize: cb.fs }
                    }
                }
            }
            Text {
                visible: ms.sel === null
                x: 20 * ms.s; y: 12 * ms.s; width: cb.width - cb.pad * 2 - 40 * ms.s; wrapMode: Text.WordWrap
                text: "PICK A MISSION ON THE LEFT TO SEE IT IN FULL."; color: Theme.dimText; font.family: Theme.crtFont; font.pixelSize: cb.fs
            }
        }
    }

    // ================================================================= THIS SESSION
    Plate {
        id: sessPlate
        x: cardPlate.x; y: cardPlate.y; width: cardPlate.width; height: cardPlate.height
        visible: ms.rightTab === 1
        screwSize: 13 * ms.s
        RightTabs { id: sessTabs }
        Bezel {
            id: sb
            x: 16 * ms.s; y: sessTabs.y + sessTabs.height + 10 * ms.s; width: parent.width - 32 * ms.s; height: parent.height - y - 16 * ms.s
            pad: 12 * ms.s
            readonly property real fs: Math.max(Theme.crt(22), Math.min(Theme.crt(30, 24), height / (Math.max(5, (ms.m.session || []).length) * 2.6 + 2)))   // v120: fills
            readonly property real rfs: Math.max(Theme.minCrt, fs * 0.9)
            readonly property real kindW: Math.max(120 * ms.s, rfs * 6)
            readonly property real cashW: Math.max(190 * ms.s, rfs * 9.5)
            readonly property real iw: width - pad * 2 - 40 * ms.s
            Column {
                x: 20 * ms.s; y: 10 * ms.s; width: sb.iw; spacing: 4 * ms.s
                height: sb.height - sb.pad * 2 - 14 * ms.s; clip: true
                Text { width: parent.width; elide: Text.ElideRight
                       text: (ms.m.done || 0) + " DONE // " + (ms.m.failed || 0) + " FAILED // " + (ms.m.abandoned || 0) + " ABANDONED // +" + ms.num(ms.m.earned) + " CR"
                       color: Theme.ok; font.family: Theme.crtFont; font.pixelSize: sb.fs }
                Repeater {
                    model: ms.m.session || []
                    // v120: two lines per entry so the full mission name fits: result + money, then the name
                    Item {
                        required property var modelData
                        readonly property color c: modelData.kind === "DONE" ? Theme.ok : Theme.info
                        width: sb.iw; height: sb.rfs * 2.5
                        Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: Theme.t("#1f7dff9c") }
                        Text { y: 2 * ms.s; text: modelData.kind; color: parent.c; font.family: Theme.crtFont; font.pixelSize: sb.rfs }
                        Text { anchors.right: parent.right; y: 2 * ms.s
                               text: modelData.reward > 0 ? "+" + ms.num(modelData.reward) + " CR" : (modelData.fine > 0 ? "-" + ms.num(modelData.fine) + " CR FINE" : "")
                               color: parent.c; font.family: Theme.crtFont; font.pixelSize: sb.rfs }
                        Text { y: sb.rfs * 1.15; width: parent.width; elide: Text.ElideRight; text: modelData.name
                               color: Theme.phosphor; opacity: 0.85; font.family: Theme.crtFont; font.pixelSize: sb.rfs }
                    }
                }
                Text { visible: (ms.m.session || []).length === 0; width: parent.width; wrapMode: Text.WordWrap
                       text: "NOTHING HANDED IN YET THIS SESSION."; color: Theme.dimText; font.family: Theme.crtFont; font.pixelSize: sb.rfs }
            }
        }
    }

    // ================================================================= DECK
    Plate {
        id: deck
        x: 0; y: ms.deckY; width: ms.width; height: ms.deckH
        dark: true; screwSize: 13 * ms.s
        Dymo { x: 26 * ms.s; y: 14 * ms.s; text: "ACTIONS // MISSIONS" }
        readonly property real keyH: Math.min(height - 66 * ms.s, 150 * ms.s)
        readonly property real keyY: 52 * ms.s + (height - 66 * ms.s - keyH) / 2
        readonly property real cancelW: 270 * ms.s
        readonly property real keyW: 250 * ms.s
        Row {
            id: dRow
            x: 26 * ms.s; y: deck.keyY; spacing: 16 * ms.s
            DeckKey {
                width: deck.keyW * 1.2; height: deck.keyH
                title: "PLOT: MISSION"
                readonly property bool run: ms.bstate.indexOf("PLOT") === 0
                legend: run ? bridge.bridgeMessage : (ms.sel && ms.sel.system ? ms.sel.system : "PICK A MISSION")
                keyState: run ? "running" : (!ms.bindsReady || !ms.sel || !ms.sel.system || ms.sel.inSystem ? "unavailable" : "ready")
                unavailableReason: !ms.bindsReady ? ms.bindsReason
                                   : (!ms.sel ? "NO MISSION PICKED" : (!ms.sel.system ? "THIS MISSION HAS NO SYSTEM TO GO TO" : "YOU'RE ALREADY IN THAT SYSTEM"))
                tooltip: "PLOT A ROUTE TO THE MISSION"; tooltipDetail: ms.sel && ms.sel.system ? "TO " + ms.sel.system : "PICK A MISSION FIRST"
                onActivated: bridge.plotRoute(ms.sel.system)
                onDenied: (r) => ms.denied("PLOT: MISSION UNAVAILABLE", r)
            }
            DeckKey {
                width: deck.keyW; height: deck.keyH
                title: "SOONEST"; legend: "PICK THE NEXT TO RUN OUT"
                keyState: ms.rows.length ? "ready" : "unavailable"
                unavailableReason: "NO ACTIVE MISSIONS"
                tooltip: "PICK THE MISSION THAT RUNS OUT NEXT"
                onActivated: { ms.selectedId = ms.rows[0].id; list.positionViewAtBeginning() }
                onDenied: (r) => ms.denied("SOONEST UNAVAILABLE", r)
            }
            DeckKey {
                width: deck.keyW; height: deck.keyH
                title: "CLEAR + JUMP"
                readonly property bool run: ms.bstate.indexOf("CLEAR STATION") === 0
                legend: run ? bridge.bridgeMessage : "EXIT & ENGAGE FSD"
                keyState: run ? "running" : (ms.bindsReady ? "ready" : "unavailable")
                unavailableReason: ms.bindsReason
                tooltip: "CLEAR THE STATION AND JUMP"; tooltipDetail: "JUMPS TO YOUR PLOTTED ROUTE"
                onActivated: bridge.requestCommand("clear")
                onDenied: (r) => ms.denied("CLEAR + JUMP UNAVAILABLE", r)
            }
        }
        Text {
            x: dRow.x + dRow.width + 40 * ms.s; anchors.verticalCenter: parent.verticalCenter; anchors.verticalCenterOffset: 18 * ms.s
            width: deck.width - x - deck.cancelW - 80 * ms.s; wrapMode: Text.WordWrap
            text: "SHIP VOICE: 30 MINUTES LEFT ON A MISSION // DOCKED WHERE ONE HANDS IN\n"
                  + (bridge.setupMissionVoice ? "ON" : "OFF") + " // SETUP > AUTOMATION"
            color: Theme.plateText; opacity: 0.7; font.family: Theme.labelFont; font.pixelSize: Math.max(12, 14 * ms.s); font.letterSpacing: 1.5 * ms.s
        }
        Item {
            x: deck.width - deck.cancelW - 40 * ms.s; y: deck.keyY; width: deck.cancelW; height: deck.keyH
            Glow { target: ck; color: "#ff5040"; spread: 34 * ms.s; radius: 8 * ms.s; intensity: ms.inControl ? 0.8 : 0 }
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
}
