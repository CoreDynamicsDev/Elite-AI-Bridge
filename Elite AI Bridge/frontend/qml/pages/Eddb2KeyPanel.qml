// MARKET DATA KEY panel (Lab v193, 2026-12-21). Setup > Status.
// Optional: the commander's own free eddb2 API key. With it, Find Routes asks eddb2 first.
// The key is checked with one eddb2 search, then saved for this Windows user only.
// It never goes in the settings file or in support files.
import QtQuick
import "../skin"

Item {
    id: ekPanel
    property bool open: false
    signal notice(string title, string detail, string level)
    signal closeRequested()
    readonly property real s: Theme.s
    component Blurb: Text {
        color: Theme.plateText; opacity: 0.85; font.family: Theme.labelFont; font.pixelSize: Math.max(14, 16 * ekPanel.s); wrapMode: Text.WordWrap; lineHeight: 1.1
    }
    visible: ekPanel.open
    z: 51
    property bool tried: false
    onVisibleChanged: if (visible) { ekInput.text = ""; tried = false; ekInput.forceActiveFocus() }
    function save() {
        var k = String(ekInput.text || "").trim()
        if (k === "") return
        tried = true
        bridge.saveEddb2Key(k)
        ekInput.text = ""
    }
    Rectangle { anchors.fill: parent; color: "#000000"; opacity: 0.72 }
    MouseArea { anchors.fill: parent; onClicked: ekPanel.closeRequested() }
    Plate {
        anchors.centerIn: parent
        width: Math.min(parent.width * 0.7, 1100 * ekPanel.s); height: Math.min(parent.height * 0.62, 560 * ekPanel.s)
        screwSize: 13 * ekPanel.s
        MouseArea { anchors.fill: parent }
        Dymo { x: 26 * ekPanel.s; y: 14 * ekPanel.s; text: "MARKET DATA KEY // OPTIONAL" }
        LitButton {
            anchors.right: parent.right; anchors.rightMargin: 26 * ekPanel.s; y: 10 * ekPanel.s
            width: 170 * ekPanel.s; height: 44 * ekPanel.s; centered: true
            title: "CLOSE"
            onActivated: ekPanel.closeRequested()
        }
        Blurb { id: ekBlurb; x: 26 * ekPanel.s; y: 66 * ekPanel.s; width: parent.width - 52 * ekPanel.s
                text: "Got a free eddb2.io key? Paste it here and Find Routes asks eddb2 first. Without one, the Bridge uses its other market sources. The key is saved for this Windows user only and never goes in support files." }
        Bezel {
            id: ekBezel
            x: 16 * ekPanel.s; y: ekBlurb.y + ekBlurb.height + 14 * ekPanel.s
            width: parent.width - 32 * ekPanel.s; height: ekRow.y - y - 16 * ekPanel.s
            pad: 12 * ekPanel.s
            readonly property real fs: Math.max(Theme.minCrt, Math.min(28 * ekPanel.s, height / 5))
            readonly property string st: String(bridge.eddb2KeyStatus || "")
            Text {
                x: ekBezel.width * 0.05 + 18 * ekPanel.s; anchors.verticalCenter: parent.verticalCenter
                width: ekBezel.width - 2 * x; wrapMode: Text.WordWrap
                font.family: Theme.crtFont; font.pixelSize: ekBezel.fs
                color: ekBezel.st.indexOf("NOT SAVED") >= 0 || ekBezel.st.indexOf("COULD NOT") >= 0 ? Theme.bad
                       : (ekBezel.st.indexOf("CHECKING") >= 0 ? Theme.info : (bridge.eddb2KeySet ? Theme.ok : Theme.dimText))
                text: ekBezel.st !== "" ? ekBezel.st : (bridge.eddb2KeySet ? "● KEY SAVED // FIND ROUTES ASKS EDDB2 FIRST" : "NO KEY // THAT'S FINE, THE OTHER SOURCES STILL WORK")
            }
        }
        Row {
            id: ekRow
            x: 26 * ekPanel.s; y: parent.height - height - 22 * ekPanel.s
            width: parent.width - 52 * ekPanel.s; height: 54 * ekPanel.s; spacing: 14 * ekPanel.s
            Rectangle {
                width: parent.width - ekSave.width - ekRemove.width - parent.spacing * 2; height: parent.height
                radius: 6 * ekPanel.s; color: Theme.t("#06140b"); border.color: ekInput.activeFocus ? Theme.ok : Theme.t("#2e4a36"); border.width: 1
                clip: true
                TextInput {
                    id: ekInput
                    anchors.fill: parent; anchors.margins: 12 * ekPanel.s
                    verticalAlignment: TextInput.AlignVCenter
                    color: Theme.phosphor; font.family: Theme.crtFont; font.pixelSize: Theme.crt(20)
                    selectByMouse: true; maximumLength: 200
                    echoMode: TextInput.Password
                    Keys.onReturnPressed: (e) => { if (!e.isAutoRepeat) ekPanel.save() }
                    Keys.onEnterPressed: (e) => { if (!e.isAutoRepeat) ekPanel.save() }
                    Text { anchors.verticalCenter: parent.verticalCenter; visible: ekInput.text === ""
                           text: "PASTE YOUR EDDB2 KEY"; color: Theme.dimText; font.family: Theme.crtFont; font.pixelSize: ekInput.font.pixelSize }
                }
                MouseArea { anchors.fill: parent; acceptedButtons: Qt.RightButton
                            onClicked: { ekInput.forceActiveFocus(); ekInput.selectAll(); ekInput.paste() } }
            }
            LitButton {
                id: ekSave
                width: 200 * ekPanel.s; height: parent.height; centered: true
                title: "SAVE KEY"
                onActivated: ekPanel.save()
            }
            LitButton {
                id: ekRemove
                width: bridge.eddb2KeySet ? 160 * ekPanel.s : 0; visible: bridge.eddb2KeySet; height: parent.height; centered: true
                title: "REMOVE"
                tooltip: "Takes the eddb2 key off this PC."
                onActivated: { bridge.saveEddb2Key(""); ekPanel.notice("MARKET DATA KEY REMOVED", "FIND ROUTES USES THE OTHER SOURCES", "info") }
            }
        }
    }
}
