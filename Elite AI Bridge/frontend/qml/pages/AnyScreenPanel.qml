// SETUP > ANY SCREEN (page 17, v102). Its own Setup tab now, like DISPLAY or SOUND: no panel, no CLOSE.
// Turn the home-network command deck on or off, see the address and pairing code (and a QR that
// pairs in one scan), and see or forget the paired devices with what each one has saved.
// The backend's anyscreen.py does the work; this page only shows bridge.anyScreen and sends
// bridge.anyScreenAction / anyScreenForget.
import QtQuick
import QtQml
import "../skin"
import "../skin/qrcode.js" as QR

Item {
    id: ap
    property var app
    signal denied(string title, string reason)
    signal notice(string title, string detail, string level)

    // page-help highlights (Main.qml pageHelpTarget, page 17)
    readonly property Item screenTarget: mainPlate
    readonly property Item devicesTarget: devPlate
    readonly property Item deckTarget: deck

    readonly property real s: Theme.s
    readonly property real g: Math.max(8, 14 * s)
    readonly property real deckH: height * 0.175
    readonly property real deckY: height - deckH
    readonly property real bodyH: deckY - g
    readonly property real leftW: (width - g) * 0.62

    readonly property var st: (typeof bridge !== "undefined" && bridge) ? (bridge.anyScreen || ({})) : ({})
    readonly property bool on: !!st.running
    readonly property bool wanted: !!st.enabled
    readonly property string err: String(st.error || "")
    readonly property var devices: st.devices || []
    readonly property int liveCount: { var n = 0; for (var i = 0; i < devices.length; i++) if (devices[i].live) n++; return n }
    readonly property string addr: (st.addresses && st.addresses.length) ? (st.addresses[0] + ":" + st.port) : ""
    readonly property string pairUrl: String(st.pairUrl || "")
    property int secs: Number(st.codeSecondsLeft) || 0
    onStChanged: secs = Number(st.codeSecondsLeft) || 0

    // fresh status every second while the page is up
    Timer { interval: 1000; repeat: true; running: ap.visible; triggeredOnStart: true
            onTriggered: { bridge.anyScreenRefresh(); if (ap.secs > 0) ap.secs-- } }

    function mmss(t) { var m = Math.floor(t / 60), x = t % 60; return m + ":" + (x < 10 ? "0" : "") + x }
    function ago(ts) {
        var d = Math.max(0, Date.now() / 1000 - Number(ts || 0))
        if (d < 90) return "JUST NOW"
        if (d < 3600) return Math.round(d / 60) + " MIN AGO"
        if (d < 172800) return Math.round(d / 3600) + " H AGO"
        return Math.round(d / 86400) + " DAYS AGO"
    }
    readonly property var layoutNames: ({ simple: "SIMPLE", split: "SPLIT", command: "COMMAND", grid: "GRID", fulldeck: "FULL DECK" })
    readonly property var fxNames: ({ on: "FULL", low: "LOW", off: "OFF" })
    // what a device has saved on this PC: "LANDSCAPE COMMAND // PORTRAIT SPLIT // EFFECTS LOW"
    function savedLine(d) {
        var parts = [], lay = d.layouts || {}
        if (lay.landscape) parts.push("LANDSCAPE " + (layoutNames[lay.landscape] || String(lay.landscape).toUpperCase()))
        if (lay.portrait) parts.push("PORTRAIT " + (layoutNames[lay.portrait] || String(lay.portrait).toUpperCase()))
        if (parts.length === 0) parts.push("STANDARD LAYOUT")
        parts.push("EFFECTS " + (fxNames[String(d.effects || "on")] || "FULL"))
        return parts.join(" // ")
    }

    component Blurb: Text {
        color: Theme.plateText; opacity: 0.85; font.family: Theme.labelFont; font.pixelSize: Math.max(Theme.minNote, 16 * ap.s); wrapMode: Text.WordWrap; lineHeight: 1.1
    }

    // ================================================================= ANY SCREEN: switch, address, code, QR
    Plate {
        id: mainPlate
        x: 0; y: 0; width: ap.leftW; height: ap.bodyH
        screwSize: 13 * ap.s
        readonly property real pad: 26 * ap.s
        readonly property real swH: Math.max(48, 64 * ap.s)
        Dymo { x: 26 * ap.s; y: 14 * ap.s; text: "ANY SCREEN // TABLET, LAPTOP OR PHONE" }
        Blurb {
            id: blurb
            x: mainPlate.pad; y: 56 * ap.s; width: mainPlate.width - mainPlate.pad * 2
            text: "The Bridge's command deck in a web browser on another device on your home network. Turn it on, then on the other device open the address and type the code, or scan the QR code. Nothing to install. Only devices on your home network can connect, and only with the code."
        }
        Item {
            id: swRow
            x: mainPlate.pad; y: blurb.y + blurb.height + 14 * ap.s
            width: mainPlate.width - mainPlate.pad * 2; height: mainPlate.swH
            Column {
                anchors.verticalCenter: parent.verticalCenter
                spacing: 3 * ap.s
                Text { text: "ANY SCREEN"; color: Theme.plateText; font.family: Theme.labelFont; font.weight: Font.DemiBold
                       font.pixelSize: Math.max(12, 22 * ap.s); font.letterSpacing: 2 * ap.s }
                Text { text: "Off by default. OFF forgets every paired device."; color: Theme.plateText; opacity: 0.7
                       font.family: Theme.labelFont; font.pixelSize: Math.max(Theme.minNote, 14 * ap.s) }
            }
            OnOffPair {
                anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
                height: Math.max(36, 48 * ap.s); buttonHeight: height; buttonWidth: 96 * ap.s
                on: ap.wanted
                onChanged: function(v) { bridge.anyScreenAction(v ? "enable" : "disable")
                    if (!v) ap.notice("ANY SCREEN OFF", "EVERY DEVICE HAS TO PAIR AGAIN NEXT TIME", "info") }
            }
        }
        Column {
            id: notes
            x: mainPlate.pad; width: mainPlate.width - mainPlate.pad * 2
            y: mainPlate.height - height - 20 * ap.s
            spacing: 3 * ap.s
            Text { width: parent.width; wrapMode: Text.WordWrap; color: Theme.info; font.family: Theme.labelFont; font.pixelSize: Math.max(Theme.minNote, 15 * ap.s)
                   text: "FIRST TIME ON: Windows asks to let the Bridge on your network (it may say Python). Tick Private networks and click Allow. The other device has to be on the same Wi-Fi or network as this PC." }
            Text { width: parent.width; wrapMode: Text.WordWrap; color: Theme.plateText; opacity: 0.8; font.family: Theme.labelFont; font.pixelSize: Math.max(Theme.minNote, 15 * ap.s)
                   text: "Chrome on a phone may ask to reach devices on your local network after a QR scan. Tap Allow." }
        }
        Bezel {
            id: info
            x: 16 * ap.s; y: swRow.y + swRow.height + 12 * ap.s
            width: mainPlate.width - 32 * ap.s; height: notes.y - y - 14 * ap.s
            pad: 10 * ap.s
            readonly property real innerW: width - 2 * pad
            readonly property real innerH: height - 2 * pad
            readonly property real fs: Math.max(Theme.minCrt, Math.min(34 * ap.s, innerH / 11))
            readonly property real qrSide: Math.min(innerH - fs * 2.6, innerW * 0.36)
            Column {
                x: 40 * ap.s; y: Math.max(14 * ap.s, (info.innerH - height) / 2)
                width: info.innerW - info.qrSide - 120 * ap.s
                spacing: 4 * ap.s
                Text {
                    width: parent.width; wrapMode: Text.WordWrap
                    text: ap.err !== "" ? "COULD NOT START // " + ap.err.toUpperCase()
                          : !ap.wanted ? "OFF // TURN IT ON TO PAIR A DEVICE"
                          : !ap.on ? "STARTING..."
                          : ap.liveCount > 0 ? "ON // " + ap.liveCount + (ap.liveCount === 1 ? " SCREEN" : " SCREENS") + " CONNECTED"
                          : "ON // WAITING FOR A DEVICE"
                    color: ap.err !== "" ? Theme.bad : (ap.on ? Theme.ok : Theme.dimText)
                    font.family: Theme.crtFont; font.pixelSize: info.fs
                }
                Text {
                    visible: ap.on && String(ap.st.network || "") === "PUBLIC"
                    width: parent.width; wrapMode: Text.WordWrap
                    text: "WINDOWS HAS THIS NETWORK SET TO PUBLIC, SO OTHER DEVICES ARE BLOCKED. SET IT TO PRIVATE: WINDOWS SETTINGS > NETWORK & INTERNET > YOUR CONNECTION."
                    color: Theme.info; font.family: Theme.crtFont; font.pixelSize: Math.max(Theme.minCrt, info.fs * 0.72)
                }
                Item { width: 1; height: info.fs * 0.6; visible: ap.on }
                Text { visible: ap.on; text: "OPEN ON THE OTHER DEVICE"; color: Theme.dimText; font.family: Theme.crtFont; font.pixelSize: Math.max(Theme.minCrt, info.fs * 0.78) }
                Text { visible: ap.on; text: ap.addr !== "" ? ap.addr : "NO HOME-NETWORK ADDRESS FOUND"
                       color: ap.addr !== "" ? Theme.screen : Theme.info; font.family: Theme.crtFont; font.pixelSize: info.fs * 1.55 }
                Item { width: 1; height: info.fs * 0.45; visible: ap.on }
                Text { visible: ap.on; text: "PAIRING CODE"; color: Theme.dimText; font.family: Theme.crtFont; font.pixelSize: Math.max(Theme.minCrt, info.fs * 0.78) }
                Text { visible: ap.on; text: String(ap.st.code || "------").split("").join(" ")
                       color: Theme.screen; font.family: Theme.crtFont; font.pixelSize: info.fs * 2.3 }
                Text { visible: ap.on; text: "NEW CODE IN " + ap.mmss(ap.secs) + " // A CODE WORKS ONCE"
                       color: Theme.dimText; font.family: Theme.crtFont; font.pixelSize: Math.max(Theme.minCrt, info.fs * 0.72) }
                Text { visible: ap.on && ap.st.addresses && ap.st.addresses.length > 1; width: parent.width; elide: Text.ElideRight
                       text: "OTHER ADDRESSES: " + (ap.st.addresses ? ap.st.addresses.slice(1).join("  ") : "")
                       color: Theme.dimText; font.family: Theme.crtFont; font.pixelSize: Math.max(Theme.minCrt, info.fs * 0.68) }
            }
        }
        // the QR sits ON the glass, not behind it: the CRT bend would warp it and stop phones reading it
        Item {
            id: qrCol
            width: info.qrSide; height: info.qrSide + info.fs * 1.6
            z: 10
            x: info.x + info.pad + info.innerW - width - 50 * ap.s
            y: info.y + info.pad + (info.innerH - height) / 2
            Rectangle {
                id: qrBox
                width: info.qrSide; height: width; radius: 6 * ap.s
                color: ap.on && ap.pairUrl !== "" ? "#e9f5ec" : "transparent"
                border.color: ap.on && ap.pairUrl !== "" ? "#0b0b09" : Theme.dimText
                border.width: ap.on && ap.pairUrl !== "" ? 3 : 1
                Canvas {
                    id: qr
                    anchors.fill: parent; anchors.margins: 10 * ap.s
                    visible: ap.on && ap.pairUrl !== ""
                    property string url: ap.pairUrl
                    onUrlChanged: requestPaint()
                    onWidthChanged: requestPaint()
                    onPaint: {
                        var c = getContext("2d"); c.reset()
                        if (url === "") return
                        var m = QR.matrix(url), n = m.length, cell = Math.floor(width / n), off = Math.floor((width - cell * n) / 2)
                        c.fillStyle = "#0a1f12"
                        for (var r = 0; r < n; r++) for (var k = 0; k < n; k++) if (m[r][k]) c.fillRect(off + k * cell, off + r * cell, cell, cell)
                    }
                }
                Text { anchors.centerIn: parent; visible: !qr.visible; text: "QR // OFF"; color: Theme.dimText
                       font.family: Theme.crtFont; font.pixelSize: info.fs }
            }
            Text {
                anchors.horizontalCenter: qrBox.horizontalCenter; y: qrBox.height + info.fs * 0.4
                text: "SCAN TO OPEN + PAIR"; color: ap.on ? Theme.phosphor : Theme.dimText
                font.family: Theme.crtFont; font.pixelSize: Math.max(Theme.minCrt, info.fs * 0.78)
            }
        }
    }

    // ================================================================= PAIRED DEVICES
    Plate {
        id: devPlate
        x: ap.leftW + ap.g; y: 0; width: ap.width - x; height: ap.bodyH
        screwSize: 13 * ap.s
        Dymo { x: 26 * ap.s; y: 14 * ap.s; text: "PAIRED DEVICES // " + ap.devices.length }
        Blurb {
            id: devBlurb
            x: 26 * ap.s; y: 56 * ap.s; width: devPlate.width - 52 * ap.s
            text: "Each device keeps its own layout and its own EFFECTS on this PC, apart from the Bridge's screen effects. FORGET ends that device's pairing and deletes everything saved for it."
        }
        Bezel {
            id: devBox
            x: 16 * ap.s; y: devBlurb.y + devBlurb.height + 12 * ap.s
            width: devPlate.width - 32 * ap.s; height: devPlate.height - y - 16 * ap.s
            pad: 10 * ap.s
            readonly property real fs: Math.max(Theme.minCrt, Math.min(30 * ap.s, (height - 2 * pad) / 12))
            Column {
                x: 28 * ap.s; y: 16 * ap.s; width: devBox.width - 2 * devBox.pad - 56 * ap.s
                spacing: 22 * ap.s
                Text { visible: ap.devices.length === 0; width: parent.width; wrapMode: Text.WordWrap
                       text: "NONE YET.\nPAIRED DEVICES SHOW HERE."
                       color: Theme.dimText; font.family: Theme.crtFont; font.pixelSize: devBox.fs }
                Repeater {
                    model: ap.devices
                    // three lines per device: name, what it has saved, then FORGET with its state
                    Column {
                        width: parent.width
                        spacing: 4 * ap.s
                        Text { text: String(modelData.name); color: Theme.phosphor; font.family: Theme.crtFont; font.pixelSize: devBox.fs * 1.1 }
                        Text { width: parent.width; elide: Text.ElideRight; text: ap.savedLine(modelData)
                               color: Theme.dimText; font.family: Theme.crtFont; font.pixelSize: Math.max(Theme.minCrt, devBox.fs * 0.8) }
                        Row {
                            spacing: 16 * ap.s
                            LitButton {
                                width: Math.max(110, 170 * ap.s); height: Math.max(36, devBox.fs * 2.2); centered: true; pip: false
                                title: "FORGET"; tooltip: "THIS DEVICE PAIRS AGAIN // ITS LAYOUTS AND EFFECTS ARE DELETED"
                                onActivated: { bridge.anyScreenForget(String(modelData.id))
                                               ap.notice("DEVICE FORGOTTEN", String(modelData.name) + " // LAYOUTS DELETED", "info") }
                            }
                            Text { anchors.verticalCenter: parent.verticalCenter
                                   text: modelData.live ? "LIVE NOW" : "LAST SEEN " + ap.ago(modelData.lastSeen)
                                   color: modelData.live ? Theme.ok : Theme.dimText; font.family: Theme.crtFont; font.pixelSize: Math.max(Theme.minCrt, devBox.fs * 0.9) }
                        }
                    }
                }
            }
        }
    }

    // ================================================================= ACTION DECK
    Plate {
        id: deck
        dark: true
        screwSize: 13 * ap.s
        x: 0; y: ap.deckY; width: ap.width; height: ap.deckH
        readonly property real keyH: Math.min(height - 66 * ap.s, 150 * ap.s)
        readonly property real keyY: 52 * ap.s + (height - 66 * ap.s - keyH) / 2
        readonly property real cancelW: 270 * ap.s
        readonly property real keyW: 330 * ap.s
        Dymo { x: 26 * ap.s; y: 14 * ap.s; text: "ACTIONS // ANY SCREEN" }
        Row {
            x: 26 * ap.s; y: deck.keyY
            spacing: 14 * ap.s
            DeckKey {
                width: deck.keyW; height: deck.keyH
                title: "NEW CODE"; legend: "THE OLD ONE STOPS WORKING"
                keyState: ap.on ? "ready" : "unavailable"; unavailableReason: "TURN ANY SCREEN ON FIRST"
                tooltip: "MAKE A NEW PAIRING CODE"
                onActivated: bridge.anyScreenAction("new_code")
            }
            DeckKey {
                width: deck.keyW; height: deck.keyH
                title: "FORGET ALL"; legend: "EVERY DEVICE PAIRS AGAIN"
                keyState: ap.devices.length > 0 ? "ready" : "unavailable"; unavailableReason: "NO DEVICES ARE PAIRED"
                tooltip: "FORGET EVERY PAIRED DEVICE"; tooltipDetail: "THEIR SCREENS STOP AT ONCE // LAYOUTS AND EFFECTS ARE DELETED"
                onActivated: { bridge.anyScreenAction("forget_all"); ap.notice("DEVICES FORGOTTEN", "EACH ONE HAS TO PAIR AGAIN", "info") }
            }
        }
        Item {
            x: deck.width - deck.cancelW - 40 * ap.s; y: deck.keyY; width: deck.cancelW; height: deck.keyH
            DeckKey {
                anchors.fill: parent
                title: "CANCEL"; legend: "STOP ALL AUTOMATION"
                cap: "red"; hazard: true
                tooltip: "STOP ALL AUTOMATION"; tooltipDetail: "BRIDGE RELEASES YOUR CONTROLS"
                onActivated: bridge.requestCommand("cancel")
            }
        }
    }
}
