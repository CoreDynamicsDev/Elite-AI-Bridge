// v113: mini installer for the second voice engine (Kokoro). Opens from Setup > VOICE & AI
// (the NEW card's TRY IT, or KOKORO while it isn't installed). Covers the Bridge window so the
// one-time download reads as an install, not as something stuck. Only clicks in the window wait:
// hotkeys, HOTAS buttons and voice commands keep working underneath.
// Steps follow the backend's Kokoro state: intro, installing, done (hear a few voices, then pick),
// failed (reason + TRY AGAIN), not available in this runtime.
import QtQuick
import "../skin"

Item {
    id: ki
    property var app
    readonly property real s: Theme.s
    property bool requested: false          // INSTALL pressed; shows the progress step before the first poll
    property string picked: "HEART"
    // one preview at a time: locked from the click until the backend says it has finished
    property string localBusy: ""
    property bool sawBackendBusy: false
    readonly property string backendBusy: String(bridge.voicePreviewBusy || "")
    readonly property bool previewBusy: localBusy !== "" || backendBusy !== ""
    onBackendBusyChanged: {
        if (backendBusy !== "") sawBackendBusy = true
        else if (sawBackendBusy) { localBusy = ""; sawBackendBusy = false; previewSafety.stop() }
    }
    Timer { id: previewSafety; interval: 15000; onTriggered: { ki.localBusy = ""; ki.sawBackendBusy = false } }
    function preview(name) {
        if (previewBusy) return
        picked = name; localBusy = name; sawBackendBusy = false; previewSafety.restart()
        bridge.setVoiceTuning("preview", name)
    }
    readonly property string st: String(bridge.voiceKokoroState || "")
    readonly property string phase: {
        if (st === "DOWNLOADING" || st === "INSTALLING") return "running"     // v182: packages install first
        if (st === "READY") return "done"
        if (st === "FAILED") return requested ? "running" : "failed"
        return requested ? "running" : "intro"
    }
    readonly property var mb: bridge.voiceKokoroMb || [0, 354, -1]
    readonly property int pct: Math.max(0, Number(bridge.voiceKokoroProgress))
    function timeLeft() {
        var sec = Number(mb[2])
        if (!(sec >= 0)) return "WORKING OUT THE TIME LEFT"
        if (sec < 60) return "LESS THAN A MINUTE LEFT"
        var m = Math.round(sec / 60)
        return "ABOUT " + m + (m === 1 ? " MINUTE" : " MINUTES") + " LEFT"
    }
    function close() { requested = false; if (app) app.kokoroInstallerOpen = false }
    // "requested" only covers the gap between pressing INSTALL and the backend's next update:
    // it clears as soon as the state moves on, or after 8 s (a download that fails at once)
    property string stAtRequest: ""
    function request() { stAtRequest = st; requested = true; requestTimer.restart(); bridge.setVoiceTuning("kokoro_install", "1") }
    Timer { id: requestTimer; interval: 8000; onTriggered: ki.requested = false }
    onStChanged: if (requested && st !== stAtRequest) requested = false
    onVisibleChanged: if (visible) { requested = false; picked = "HEART"; localBusy = ""; sawBackendBusy = false }

    // everything behind is look-only while this is open
    Rectangle { anchors.fill: parent; color: "#000"; opacity: 0.78 }
    MouseArea { anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.AllButtons; onWheel: (w) => w.accepted = true }
    Keys.onEscapePressed: if (ki.phase !== "running") ki.close()

    Plate {
        id: box
        width: Math.min(parent.width - 80 * ki.s, 1500 * ki.s); height: 860 * ki.s
        anchors.centerIn: parent
        screwSize: 14 * ki.s
        Dymo { x: 34 * ki.s; y: 18 * ki.s; text: "VOICE ENGINE // INSTALL" }
        Bezel {
            id: bez
            x: 34 * ki.s; y: 70 * ki.s; width: parent.width - 68 * ki.s; height: 600 * ki.s
            pad: 20 * ki.s
            Column {
                x: 70 * ki.s; width: bez.width - 140 * ki.s
                anchors.verticalCenter: parent.verticalCenter
                spacing: 18 * ki.s
                Text {
                    width: parent.width; color: Theme.phosphor; opacity: 0.6
                    font.family: Theme.crtFont; font.pixelSize: 38 * ki.s
                    text: ki.phase === "running" ? "INSTALLING" : ki.phase === "done" ? "INSTALLED"
                          : ki.phase === "failed" ? "INSTALL STOPPED" : "NEW FOR YOUR SHIP"
                }
                Text {
                    width: parent.width; wrapMode: Text.WordWrap; lineHeight: 0.95
                    color: ki.phase === "failed" || ki.phase === "nopkg" ? Theme.t("#ffcf6e") : Theme.t("#bfffd0")
                    font.family: Theme.crtFont; font.pixelSize: 86 * ki.s
                    text: ki.st === "INSTALLING" ? "SETTING UP KOKORO"
                          : ki.phase === "running" ? "KOKORO VOICES " + ki.pct + "%"
                          : ki.phase === "done" ? "KOKORO IS READY"
                          : ki.phase === "failed" ? "THE DOWNLOAD DIDN'T FINISH"
                          : ki.phase === "nopkg" ? "KOKORO ISN'T IN THIS COPY YET"
                          : "KOKORO VOICE ENGINE"
                }
                // ---- intro
                Column {
                    visible: ki.phase === "intro"
                    width: parent.width; spacing: 10 * ki.s
                    Repeater {
                        model: ["10 more ship voices, American and British, men and women.",
                                "Free. Runs on this PC, offline, like your current voice.",
                                "One-time download: " + Number(ki.mb[1]) + " MB, a few minutes on most connections.",
                                "Your pitch and character settings work on these voices too."]
                        delegate: Text { required property string modelData; width: parent.width; wrapMode: Text.WordWrap
                                         text: "> " + modelData; color: Theme.t("#bfffd0"); opacity: 0.85
                                         font.family: Theme.crtFont; font.pixelSize: 42 * ki.s }
                    }
                }
                // ---- installing
                Column {
                    visible: ki.phase === "running"
                    width: parent.width; spacing: 14 * ki.s
                    Rectangle {
                        width: parent.width; height: 56 * ki.s
                        color: Theme.t("#061309"); border.color: Theme.t(Qt.rgba(0.62, 1, 0.71, 0.6)); border.width: 2
                        Rectangle {
                            x: 6 * ki.s; y: 6 * ki.s; height: parent.height - 12 * ki.s
                            width: Math.max(0, (parent.width - 12 * ki.s) * ki.pct / 100)
                            color: Theme.ok
                            Behavior on width { NumberAnimation { duration: 400 } }
                        }
                    }
                    Text { width: parent.width; color: Theme.t("#bfffd0"); opacity: 0.85
                           font.family: Theme.crtFont; font.pixelSize: 42 * ki.s
                           text: ki.st === "INSTALLING" ? "STEP 1 OF 2 // INSTALLING THE VOICE ENGINE // A MINUTE OR TWO"
                                 : "STEP 2 OF 2 // " + Number(ki.mb[0]) + " OF " + Number(ki.mb[1]) + " MB // " + ki.timeLeft() }
                    Text { width: parent.width; wrapMode: Text.WordWrap; color: Theme.t("#bfffd0"); opacity: 0.7
                           font.family: Theme.crtFont; font.pixelSize: 36 * ki.s
                           text: "Your ship voice keeps working while this runs, and so do your hotkeys and voice commands. When it's done you can try the new voices right here." }
                }
                // ---- done: hear a few voices
                Column {
                    visible: ki.phase === "done"
                    width: parent.width; spacing: 16 * ki.s
                    Text { width: parent.width; wrapMode: Text.WordWrap
                           color: ki.previewBusy ? Theme.t("#ffcf6e") : Theme.t("#bfffd0"); opacity: 0.9
                           font.family: Theme.crtFont; font.pixelSize: 40 * ki.s
                           text: ki.previewBusy ? "PLAYING " + (ki.backendBusy || ki.localBusy) + "..."
                                 : "Tap a voice to hear it with your pitch and character. Pick one, then USE KOKORO." }
                    Grid {
                        columns: 5; spacing: 14 * ki.s
                        Repeater {
                            model: [["HEART", "US // WOMAN"], ["BELLA", "US // WOMAN"], ["SARAH", "US // WOMAN"], ["NICOLE", "US // WHISPER"], ["EMMA", "UK // WOMAN"],
                                    ["MICHAEL", "US // MAN"], ["FENRIR", "US // MAN"], ["PUCK", "US // MAN"], ["GEORGE", "UK // MAN"], ["FABLE", "UK // MAN"]]
                            delegate: LitButton {
                                required property var modelData
                                width: (bez.width - 140 * ki.s - 56 * ki.s) / 5; height: 84 * ki.s
                                title: modelData[0]; sub: modelData[1]
                                on: ki.picked === modelData[0]; pressWhenOn: true
                                opacity: ki.previewBusy && !on ? 0.4 : 1.0     // clicks are ignored while one plays
                                onActivated: ki.preview(modelData[0])
                            }
                        }
                    }
                }
                // ---- failed / not available
                Text {
                    visible: ki.phase === "failed" || ki.phase === "nopkg"
                    width: parent.width; wrapMode: Text.WordWrap; color: Theme.t("#bfffd0"); opacity: 0.85
                    font.family: Theme.crtFont; font.pixelSize: 40 * ki.s
                    text: ki.phase === "nopkg"
                          ? "The Kokoro package isn't installed in this Bridge's runtime. Lab copy: close the Bridge, run INSTALL_KOKORO_LAB.bat, then try again. Your current voice is unchanged."
                          : "Check the internet connection and try again. Anything already downloaded is checked, and your current voice is unchanged."
                          + (String(bridge.voiceKokoroError || "") !== "" ? "\n\nREASON: " + String(bridge.voiceKokoroError).toUpperCase() : "")
                }
            }
        }
        // keys under the screen
        Row {
            anchors.horizontalCenter: parent.horizontalCenter
            y: bez.y + bez.height + 36 * ki.s
            spacing: 24 * ki.s
            LitButton {
                visible: ki.phase === "intro"
                width: 360 * ki.s; height: 96 * ki.s; centered: true; on: true; pressWhenOn: true; title: "INSTALL"
                onActivated: { bridge.playUiCue("confirm"); ki.request() }
            }
            LitButton {
                visible: ki.phase === "failed"
                width: 360 * ki.s; height: 96 * ki.s; centered: true; on: true; pressWhenOn: true; title: "TRY AGAIN"
                onActivated: ki.request()
            }
            LitButton {
                visible: ki.phase === "done"
                width: 420 * ki.s; height: 96 * ki.s; centered: true; on: true; pressWhenOn: true; title: "USE KOKORO"
                onActivated: {
                    bridge.playUiCue("confirm")
                    bridge.setVoiceTuning("engine", "KOKORO")
                    bridge.setVoiceTuning("name", ki.picked)
                    ki.close()
                }
            }
            LitButton {
                visible: ki.phase !== "running"
                width: 360 * ki.s; height: 96 * ki.s; centered: true
                title: ki.phase === "intro" ? "NOT NOW" : ki.phase === "done" ? "KEEP CURRENT VOICE" : "CLOSE"
                onActivated: ki.close()
            }
        }
    }
}
