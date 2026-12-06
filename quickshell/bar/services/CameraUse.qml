pragma Singleton

import QtQuick
import Quickshell
import Quickshell.Io
import qs.services

// Whether a camera is taking pictures, for the camera light: a green dot on
// the island (MediaChip.qml) and a green pill at the head of the status
// items (StatusItems.qml), after the user's reference (2026-12-06: a
// laptop's menu bar with its camera in use). scripts/camera-use.py reads it
// from what the kernel shows, whatever program reads the camera; nothing
// here opens a camera or sees a picture.
//
// The helper runs only while there is a camera to read: while the camera
// switch (Camera.qml) reads one with capture nodes, or always where no
// switch is installed. With the cameras off, as they mostly are, nothing
// runs.
Singleton {
    id: root

    property bool capturing: false

    readonly property bool wanted: !Camera.installed
        || (Camera.reading?.cameras ?? []).some(c => (c.nodes ?? []).length > 0)

    onWantedChanged: {
        if (!root.wanted) {
            supervisor.stop();
            supervisor.delay = 2000;
            root.capturing = false;
        }
    }

    function take(line: string): void {
        const t = line.trim();
        if (t === "capturing 1" || t === "capturing 0") {
            supervisor.delay = 2000;
            root.capturing = t === "capturing 1";
        } else if (t !== "") {
            console.warn("[camera-use] unexpected line:", t.slice(0, 80));
        }
    }

    Process {
        id: helper

        running: root.wanted
        // -S: no site module, which the helper never uses.
        command: ["python3", "-I", "-S", Quickshell.shellPath("scripts/camera-use.py")]
        // The end of its stdin, the bar gone, ends it.
        stdinEnabled: true

        stdout: SplitParser {
            onRead: line => root.take(line)
        }

        stderr: SplitParser {
            onRead: line => {
                if (line.trim() !== "")
                    console.warn("[camera-use]", line.trim());
            }
        }

        // A light left on after the helper is gone would say a camera is in
        // use that no one is watching.
        onExited: code => {
            root.capturing = false;
            if (!root.wanted)
                return;
            console.warn("[camera-use] helper exited with", code, "- restarting");
            supervisor.restart();
        }
    }

    // As the camera switch's monitor: 2 s, doubling to a minute.
    Timer {
        id: supervisor

        property int delay: 2000

        interval: supervisor.delay
        onTriggered: {
            if (!root.wanted)
                return;
            supervisor.delay = Math.min(supervisor.delay * 2, 60000);
            helper.running = true;
            // Restored, or the helper would outlive the cameras going off.
            helper.running = Qt.binding(() => root.wanted);
        }
    }
}
