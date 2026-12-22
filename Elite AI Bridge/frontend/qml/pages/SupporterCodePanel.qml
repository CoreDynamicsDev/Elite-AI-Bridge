// SUPPORTER CODE panel (2.0.8). Shared by Commander > PATCHES and Setup > Status.
// The code is checked on this PC with the public key in supporter_codes.py. Nothing is sent.
import QtQuick
import "../skin"

Item {
    id: supPanel
    property bool open: false
    signal notice(string title, string detail, string level)
    signal closeRequested()
    readonly property real s: Theme.s
    component Blurb: Text {
        color: Theme.plateText; opacity: 0.85; font.family: Theme.labelFont; font.pixelSize: Math.max(14, 16 * supPanel.s); wrapMode: Text.WordWrap; lineHeight: 1.1
    }
    visible: supPanel.open
    z: 51
    property bool pending: false
    property string tried: ""
    property int seq: 0
    onVisibleChanged: if (visible) { supInput.text = ""; pending = false; tried = ""; supInput.forceActiveFocus() }
    function check() {
        var c = String(supInput.text || "").replace(/\s+/g, "")
        if (c === "") { tried = "empty"; return }
        tried = c; seq = bridge.supporterChecks; pending = true; supWait.restart()
        bridge.setSetupValue("supporter_code", c)
    }
    Timer { id: supWait; interval: 4000; onTriggered: supPanel.pending = false }
    Connections {
        target: bridge
        function onStateChanged() {
            if (!supPanel.pending) return
            if (bridge.supporterChecks !== supPanel.seq) {
                supPanel.pending = false
                if (bridge.supporterError === "") { supInput.text = ""; Theme.cue("confirm") } else Theme.cue("warn")
            }
        }
    }
    Rectangle { anchors.fill: parent; color: "#000000"; opacity: 0.72 }
    MouseArea { anchors.fill: parent; onClicked: supPanel.closeRequested() }
    Plate {
        id: supPlate
        anchors.centerIn: parent
        width: Math.min(parent.width * 0.7, 1100 * supPanel.s); height: Math.min(parent.height * 0.7, 640 * supPanel.s)
        screwSize: 13 * supPanel.s
        MouseArea { anchors.fill: parent }
        Dymo { x: 26 * supPanel.s; y: 14 * supPanel.s; text: "SUPPORTER CODE" }
        LitButton {
            anchors.right: parent.right; anchors.rightMargin: 26 * supPanel.s; y: 10 * supPanel.s
            width: 170 * supPanel.s; height: 44 * supPanel.s; centered: true
            title: "CLOSE"
            onActivated: supPanel.closeRequested()
        }
        Blurb { id: supBlurb; x: 26 * supPanel.s; y: 66 * supPanel.s; width: parent.width - 52 * supPanel.s
                text: "Supporters and test pilots get a code by email. Click the box, press Ctrl+V, then CHECK CODE. The Bridge checks it on this PC. Nothing is sent anywhere." }
        // the code status on a small screen
        Bezel {
            id: supBezel
            x: 16 * supPanel.s; y: supBlurb.y + supBlurb.height + 14 * supPanel.s
            width: parent.width - 32 * supPanel.s; height: supRow.y - y - 16 * supPanel.s
            pad: 12 * supPanel.s
            readonly property real fs: Math.max(Theme.minCrt, Math.min(28 * supPanel.s, height / 7))
            Column {
                x: supBezel.width * 0.05 + 18 * supPanel.s; anchors.verticalCenter: parent.verticalCenter
                width: supBezel.width - 2 * x
                spacing: supBezel.fs * 0.35
                readonly property bool bad: supPanel.tried === "empty" || (supPanel.tried !== "" && !supPanel.pending && bridge.supporterError !== "")
                Text {
                    width: parent.width; wrapMode: Text.WordWrap
                    font.family: Theme.crtFont; font.pixelSize: supBezel.fs * 1.15
                    color: supPanel.pending ? Theme.info : (parent.bad ? Theme.bad : (bridge.supporterOk ? Theme.ok : Theme.dimText))
                    text: supPanel.pending ? "CHECKING THE CODE..."
                          : supPanel.tried === "empty" ? "PASTE YOUR CODE IN THE BOX FIRST: CLICK IT, THEN CTRL+V."
                          : (supPanel.tried !== "" && bridge.supporterError !== "") ? String(bridge.supporterError).toUpperCase()
                          : bridge.supporterOk ? "● THANK YOU" + (bridge.supporterName ? ", " + bridge.supporterName.toUpperCase() : "") + "."
                          : "NO CODE YET."
                }
                Text {
                    visible: bridge.supporterOk && !supPanel.pending && !(supPanel.tried !== "" && bridge.supporterError !== "")
                    width: parent.width; wrapMode: Text.WordWrap
                    font.family: Theme.crtFont; font.pixelSize: supBezel.fs; color: Theme.phosphor
                    // v188: every year given, and the tier from all years added up
                    text: (bridge.supporterFounding ? "FOUNDING " : "") + "SUPPORTER // " + (bridge.supporterYears.length ? bridge.supporterYears.slice().sort().join(", ") : bridge.supporterYear)
                          + (bridge.supporterTier > 1 ? "\n" + bridge.supporterTierName + " // ALL YEARS" : "")
                          + (bridge.supporterTestPilot ? "\nOFFICIAL TEST PILOT" : "")
                          + (bridge.supporterAllAccess ? "\nALL ACCESS // EVERY EXTRA, NOW AND LATER" : "")
                          + (bridge.supporterPatchTest ? "\nPATCH TEST // EVERY PATCH UNLOCKED" : "")
                }
                Text {
                    visible: !bridge.supporterOk && supPanel.tried === ""
                    width: parent.width; wrapMode: Text.WordWrap
                    font.family: Theme.crtFont; font.pixelSize: Math.max(Theme.minCrt, supBezel.fs * 0.8); color: Theme.dimText
                    text: "WANT ONE? THE TIP KEY UP TOP HAS THE DETAILS."
                }
            }
        }
        Row {
            id: supRow
            x: 26 * supPanel.s; y: parent.height - height - 22 * supPanel.s
            width: parent.width - 52 * supPanel.s; height: 54 * supPanel.s; spacing: 14 * supPanel.s
            Rectangle {
                width: parent.width - supCheck.width - supRemove.width - parent.spacing * 2; height: parent.height
                radius: 6 * supPanel.s; color: Theme.t("#06140b"); border.color: supInput.activeFocus ? Theme.ok : Theme.t("#2e4a36"); border.width: 1
                clip: true
                TextInput {
                    id: supInput
                    anchors.fill: parent; anchors.margins: 12 * supPanel.s
                    verticalAlignment: TextInput.AlignVCenter
                    color: Theme.phosphor; font.family: Theme.crtFont; font.pixelSize: Theme.crt(20)
                    selectByMouse: true; maximumLength: 400
                    Keys.onReturnPressed: (e) => { if (!e.isAutoRepeat) supPanel.check() }
                    Keys.onEnterPressed: (e) => { if (!e.isAutoRepeat) supPanel.check() }
                    Text { anchors.verticalCenter: parent.verticalCenter; visible: supInput.text === ""
                           text: "EAB1-..."; color: Theme.dimText; font: supInput.font }
                }
                MouseArea { anchors.fill: parent; acceptedButtons: Qt.RightButton
                            onClicked: { supInput.forceActiveFocus(); supInput.selectAll(); supInput.paste() } }
            }
            LitButton {
                id: supCheck
                width: 200 * supPanel.s; height: parent.height; centered: true
                title: "CHECK CODE"
                onActivated: supPanel.check()
            }
            LitButton {
                id: supRemove
                width: bridge.supporterOk ? 160 * supPanel.s : 0; visible: bridge.supporterOk; height: parent.height; centered: true
                title: "REMOVE"
                tooltip: "Takes your codes off this PC. You can paste them again any time."
                onActivated: { bridge.setSetupValue("supporter_code", ""); supPanel.tried = ""; supPanel.notice("SUPPORTER CODES REMOVED", "PASTE THEM AGAIN ANY TIME", "info") }
            }
        }
    }
}
