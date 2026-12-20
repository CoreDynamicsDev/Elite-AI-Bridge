// SETUP > DEVICES (page 18, v171). Things outside the PC the Bridge can drive. First: the bHaptics TactSuit
// (was a VEST SETUP popup on Controls). Room for more devices later, each as its own panel.
import QtQuick
import "../skin"

Item {
    id: dv
    property var app
    signal denied(string title, string reason)
    signal notice(string title, string detail, string level)

    readonly property Item vestTarget: vestPlate
    readonly property Item aboutTarget: aboutPlate
    readonly property Item deckTarget: deck

    readonly property real s: Theme.s
    readonly property real g: Math.max(8, 14 * s)
    readonly property real deckH: height * 0.175
    readonly property real deckY: height - deckH
    readonly property real bodyH: deckY - g
    readonly property real leftW: (width - g) * 0.62

    readonly property bool vestOn: bridge.hapticsEnabled
    readonly property var player: bridge.hapticsPlayer || ({})
    readonly property string playerState: String(player.state || "UNKNOWN")
    readonly property var playerDevices: player.devices || []

    // ask bHaptics Player what's connected while this page is open
    Timer {
        interval: 5000; repeat: true; triggeredOnStart: true; running: dv.visible
        onTriggered: bridge.requestCommand("haptics_probe")
    }

    component RowLabel: Text {
        color: Theme.plateText; font.family: Theme.labelFont; verticalAlignment: Text.AlignVCenter
        font.pixelSize: Math.max(Theme.minNote + 2, 20 * dv.s); font.letterSpacing: 1.5 * dv.s
    }
    component RowNote: Text {
        color: Theme.dimText; font.family: Theme.labelFont; wrapMode: Text.WordWrap; verticalAlignment: Text.AlignVCenter
        font.pixelSize: Math.max(Theme.minNote, 16 * dv.s); lineHeight: 1.1
    }
    component Blurb: Text {
        color: Theme.plateText; opacity: 0.85; font.family: Theme.labelFont; wrapMode: Text.WordWrap; lineHeight: 1.15
        font.pixelSize: Math.max(Theme.minNote, 16 * dv.s); textFormat: Text.StyledText
    }

    // ================================================================= bHAPTICS TACTSUIT
    Plate {
        id: vestPlate
        x: 0; y: 0; width: dv.leftW; height: dv.bodyH
        screwSize: 13 * dv.s
        Dymo { x: 26 * dv.s; y: 14 * dv.s; text: "bHAPTICS TACTSUIT" }

        readonly property real pad: 30 * dv.s
        readonly property real labW: width * 0.2
        readonly property real ctlW: width * 0.42
        readonly property real noteX: pad + labW + ctlW + 26 * dv.s
        readonly property real rowH: Math.max(40 * dv.s, Math.min(58 * dv.s, (height - topY - 30 * dv.s) / 8))
        readonly property real fadH: rowH * 1.9
        readonly property real topY: 64 * dv.s
        readonly property real rowGap: Math.max(Theme.minNote * 1.2, (height - topY - 24 * dv.s - rowH * 4 - fadH) / 4)
        readonly property real yVib: topY + rowH + rowGap
        readonly property real yStr: yVib + rowH + rowGap
        readonly property real ySnd: yStr + fadH + rowGap
        readonly property real ySens: ySnd + rowH + rowGap

        // VEST on / off
        RowLabel { x: vestPlate.pad; y: vestPlate.topY; height: vestPlate.rowH; text: "VEST" }
        OnOffPair {
            x: vestPlate.pad + vestPlate.labW; y: vestPlate.topY
            buttonWidth: vestPlate.ctlW / 2 - 4 * dv.s; buttonHeight: vestPlate.rowH
            on: bridge.hapticsEnabled
            onChanged: (v) => { bridge.setHapticsEnabled(v); dv.notice("VEST " + (v ? "ON" : "OFF"), v ? "bHAPTICS PLAYER MUST BE RUNNING" : "NOTHING GOES TO THE VEST", v ? "ok" : "info") }
        }
        RowNote { x: vestPlate.noteX; y: vestPlate.topY; width: vestPlate.width - x - vestPlate.pad; height: vestPlate.rowH
                  text: "OFF UNTIL YOU TURN IT ON. NEEDS THE FREE bHAPTICS PLAYER APP RUNNING." }

        Item {
            anchors.fill: parent
            opacity: dv.vestOn ? 1.0 : 0.45
            // VIBRATION (how often)
            RowLabel { x: vestPlate.pad; y: vestPlate.yVib; height: vestPlate.rowH; text: "VIBRATION" }
            SelectorRow {
                x: vestPlate.pad + vestPlate.labW; y: vestPlate.yVib
                readonly property var values: ["LOW", "MED", "HIGH"]
                options: values
                currentIndex: Math.max(0, values.indexOf(String(bridge.hapticsLevel || "MED")))
                buttonHeight: vestPlate.rowH; buttonWidth: (vestPlate.ctlW - spacing * 2) / 3
                onPicked: (index) => { if (index !== currentIndex) { bridge.setHapticsLevel(values[index]); dv.notice("VEST VIBRATION", values[index], "info") } }
            }
            RowNote { x: vestPlate.noteX; y: vestPlate.yVib; width: vestPlate.width - x - vestPlate.pad; height: vestPlate.rowH
                      text: "HOW OFTEN. LOW: BIG MOMENTS ONLY. HIGH: EVERYTHING." }
            // STRENGTH (how hard)
            RowLabel { x: vestPlate.pad; y: vestPlate.yStr; height: vestPlate.fadH; text: "STRENGTH" }
            SlideFader {
                id: strengthFader
                x: vestPlate.pad + vestPlate.labW - 20 * dv.s; y: vestPlate.yStr; width: vestPlate.ctlW + 20 * dv.s + 130 * dv.s; height: vestPlate.fadH
                vertical: false
                property real live: -1
                value: live >= 0 ? live : Number(bridge.hapticsStrength || 100)
                readout: Math.max(10, Math.round(live >= 0 ? live : value)) + "%"
                onMoved: (v) => live = v
                onCommitted: (v) => { bridge.setHapticsStrength(Math.max(10, Math.round(v))); strReset.restart() }
                Timer { id: strReset; interval: 1500; onTriggered: strengthFader.live = -1 }
            }
            RowNote { x: vestPlate.noteX + 130 * dv.s; y: vestPlate.yStr; width: vestPlate.width - x - vestPlate.pad; height: vestPlate.fadH
                      text: "HOW HARD EVERY BUZZ IS. LET GO TO FEEL IT." }
            // GAME SOUND
            RowLabel { x: vestPlate.pad; y: vestPlate.ySnd; height: vestPlate.rowH; text: "GAME SOUND" }
            SelectorRow {
                x: vestPlate.pad + vestPlate.labW; y: vestPlate.ySnd
                readonly property var values: ["OFF", "ACTION", "ALWAYS"]
                options: values
                currentIndex: Math.max(0, values.indexOf(String(bridge.hapticsSound || "ACTION")))
                buttonHeight: vestPlate.rowH; buttonWidth: (vestPlate.ctlW - spacing * 2) / 3
                onPicked: (index) => { if (index !== currentIndex) { bridge.setHapticsSound(values[index]); dv.notice("VEST SOUND", values[index], "info") } }
            }
            RowNote { x: vestPlate.noteX; y: vestPlate.ySnd; width: vestPlate.width - x - vestPlate.pad; height: vestPlate.rowH
                      text: "FEEL ELITE'S ENGINES AND MUSIC. ACTION: BOOST, FSD, JUMPS. TURN OFF AUDIO-TO-HAPTICS IN bHAPTICS PLAYER." }
            // SENSITIVITY
            RowLabel { x: vestPlate.pad; y: vestPlate.ySens; height: vestPlate.rowH; text: "SENSITIVITY" }
            SelectorRow {
                x: vestPlate.pad + vestPlate.labW; y: vestPlate.ySens
                readonly property var values: [1, 2, 3, 4, 5]
                options: ["1", "2", "3", "4", "5"]
                currentIndex: Math.max(0, values.indexOf(Number(bridge.hapticsSens || 3)))
                buttonHeight: vestPlate.rowH; buttonWidth: (vestPlate.ctlW - spacing * 4) / 5
                onPicked: (index) => { if (index !== currentIndex) { bridge.setHapticsSens(values[index]); dv.notice("SOUND SENSITIVITY " + values[index], values[index] > 3 ? "QUIETER SOUNDS SHAKE THE VEST TOO" : (values[index] < 3 ? "ONLY LOUD, DEEP SOUNDS" : "NORMAL"), "info") } }
            }
            RowNote { x: vestPlate.noteX; y: vestPlate.ySens; width: vestPlate.width - x - vestPlate.pad; height: vestPlate.rowH
                      text: "FOR GAME SOUND. 3 IS NORMAL. HIGHER: QUIETER SOUNDS COUNT TOO." }
        }
    }

    // ================================================================= STATUS + WHAT IS THIS
    Plate {
        id: aboutPlate
        x: dv.leftW + dv.g; y: 0; width: dv.width - x; height: dv.bodyH
        screwSize: 13 * dv.s
        Dymo { x: 26 * dv.s; y: 14 * dv.s; text: "bHAPTICS PLAYER" }
        Column {
            x: 26 * dv.s; y: 64 * dv.s; width: parent.width - 52 * dv.s
            spacing: 14 * dv.s
            Row {
                spacing: 12 * dv.s
                Lamp {
                    width: 22 * dv.s; height: width; anchors.verticalCenter: parent.verticalCenter
                    lit: dv.playerState === "RUNNING" ? "g" : (dv.playerState === "NOT FOUND" ? "a" : "")
                }
                Text {
                    anchors.verticalCenter: parent.verticalCenter
                    text: dv.playerState === "RUNNING" ? "RUNNING" : (dv.playerState === "NOT FOUND" ? "NOT FOUND // START bHAPTICS PLAYER" : "CHECKING...")
                    color: dv.playerState === "RUNNING" ? Theme.ok : Theme.plateText
                    font.family: Theme.labelFont; font.pixelSize: Math.max(Theme.minNote + 2, 20 * dv.s); font.letterSpacing: 1.5 * dv.s
                }
            }
            Blurb {
                width: parent.width
                visible: dv.playerState === "RUNNING"
                text: dv.playerDevices.length > 0 ? "CONNECTED: <font color='" + Theme.ok + "'>" + dv.playerDevices.join(", ") + "</font>"
                                                  : "NOTHING PAIRED. TURN THE VEST ON AND PAIR IT IN bHAPTICS PLAYER."
            }
            Rectangle { width: parent.width; height: Math.max(1, 2 * dv.s); color: "#3e3b32" }
            Blurb {
                width: parent.width
                text: "<font color='" + Theme.plateText + "'><b>WHAT IS THIS?</b></font> THE bHAPTICS TACTSUIT IS A VEST FULL OF VIBRATION MOTORS, SO YOU FEEL THE GAME: BOOST, JUMPS, HITS, LANDINGS. THE BRIDGE DRIVES IT THROUGH THE FREE bHAPTICS PLAYER APP. NO ACCOUNT NEEDED."
            }
            Blurb {
                width: parent.width
                text: "<font color='" + Theme.ok + "'><b>TESTED:</b></font> TACTSUIT VESTS (X16, X40, AIR, PRO)."
            }
            Blurb {
                width: parent.width
                text: "<font color='" + Theme.info + "'><b>SHOULD WORK, NOT TESTED YET:</b></font> bHAPTICS SLEEVES, HAND AND FOOT CUFFS, VISOR AND GLOVES. THEY FOLLOW THE VEST: LEFT SIDE TO LEFT, RIGHT TO RIGHT."
            }
            Blurb {
                width: parent.width
                text: "HAVE ONE OF THOSE AND WANT TO HELP TEST? EMAIL <font color='" + Theme.ok + "'>COREDYNAMICSDEV@GMAIL.COM</font>"
            }
        }
    }

    // ================================================================= ACTION DECK
    component Groove: Item {
        Rectangle { anchors.horizontalCenter: parent.horizontalCenter; width: 4 * dv.s; height: parent.height; radius: 2 * dv.s; color: "#0b0b0a"; border.color: "#3e3b32"; border.width: 1 }
    }
    Plate {
        id: deck
        dark: true
        screwSize: 13 * dv.s
        x: 0; y: dv.deckY; width: dv.width; height: dv.deckH
        readonly property real keyH: Math.min(height - 66 * dv.s, 150 * dv.s)
        readonly property real keyY: 52 * dv.s + (height - 66 * dv.s - keyH) / 2
        readonly property real cancelW: 270 * dv.s
        readonly property real keyGap: 14 * dv.s
        readonly property real keyW: (width - 26 * dv.s - cancelW - 40 * dv.s - 44 * dv.s - 40 * dv.s * 2 - keyGap * 8) / 7
        Dymo { x: 26 * dv.s; y: 14 * dv.s; text: "ACTIONS // DEVICES" }
        Row {
            x: 26 * dv.s; y: deck.keyY
            spacing: deck.keyGap
            DeckKey {
                width: deck.keyW * 1.2; height: deck.keyH
                title: "VEST " + (dv.vestOn ? "ON" : "OFF"); legend: "bHAPTICS TACTSUIT"
                lampOverride: dv.vestOn ? "g" : ""
                tooltip: "TURN THE bHAPTICS TACTSUIT ON OR OFF"; tooltipDetail: "NEEDS THE FREE bHAPTICS PLAYER APP"
                onActivated: { var on = !dv.vestOn; bridge.setHapticsEnabled(on); dv.notice("VEST " + (on ? "ON" : "OFF"), on ? "bHAPTICS PLAYER MUST BE RUNNING" : "NOTHING GOES TO THE VEST", on ? "ok" : "info") }
            }
            DeckKey {
                width: deck.keyW * 1.2; height: deck.keyH
                title: "TEST VEST"; legend: "FRONT, BACK, SIDES"
                tooltip: "BUZZ YOUR bHAPTICS GEAR"; tooltipDetail: "WORKS EVEN WHEN THE VEST SWITCH IS OFF"
                onActivated: { bridge.requestCommand("haptics_test"); dv.notice("VEST TEST", "SENDING TO bHAPTICS PLAYER", "info") }
            }
        }
        Item {
            x: deck.width - deck.cancelW - 40 * dv.s; y: deck.keyY; width: deck.cancelW; height: deck.keyH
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
