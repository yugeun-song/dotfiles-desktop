#!/usr/bin/env python3
"""Whether a camera is taking pictures, for the bar's camera light
(services/CameraUse.qml): a green dot on the island and a green pill among
the status items while one is.

stdout, one line per change, the first at start:
  capturing 1 | capturing 0
stdin is read only for its end, which ends the helper.

Told from what the kernel shows, whatever program reads the camera, and
without opening one:
  - A USB camera that streams over isochronous endpoints (the usual webcam,
    and the infrared one beside it) sets its streaming interface to an
    alternate setting above 0 while frames flow, and back to 0 when they
    stop: an exact reading.
  - Any other camera (a USB one that streams in bulk, a laptop's image
    processor) counts while one of its capture nodes is held open, which
    also counts a program that holds a camera without streaming from it.

Nothing is read on a timer while no capture node is open: inotify reports
every open and close of the nodes, by any program. From an open to the last
close the alternate settings are read once a second, since sysfs tells no
one when they change. Nodes held before the helper started are found in
/proc, among the user's own programs.

Standard library only. The paths can be pointed elsewhere for tests.
"""

import ctypes
import os
import select
import struct
import sys
import time

DEV = os.environ.get("CAMERA_USE_DEV", "/dev")
SYS = os.environ.get("CAMERA_USE_SYS", "/sys")
PROC = os.environ.get("CAMERA_USE_PROC", "/proc")
UDEV_DATA = os.environ.get("CAMERA_USE_UDEV", "/run/udev/data")
# How often the alternate settings are read while a node is held.
POLL_EVERY = float(os.environ.get("CAMERA_USE_POLL", "1.0"))
# A node appears before udev has given it its permissions and its record:
# it is looked at this long after the last change in /dev.
SETTLE = float(os.environ.get("CAMERA_USE_SETTLE", "0.5"))

IN_CLOSE_WRITE = 0x08
IN_CLOSE_NOWRITE = 0x10
IN_OPEN = 0x20
IN_MOVED_FROM = 0x40
IN_MOVED_TO = 0x80
IN_CREATE = 0x100
IN_DELETE = 0x200
IN_Q_OVERFLOW = 0x4000
IN_IGNORED = 0x8000
NODE_EVENTS = IN_OPEN | IN_CLOSE_WRITE | IN_CLOSE_NOWRITE
DEV_EVENTS = IN_CREATE | IN_DELETE | IN_MOVED_FROM | IN_MOVED_TO
EVENT = struct.Struct("iIII")

# USB descriptor types and the video streaming interface's class.
INTERFACE = 4
ENDPOINT = 5
VIDEO = 0x0E
STREAMING = 0x02
ISOCHRONOUS = 1
# Capture capabilities that are no camera, as camera-switch counts them.
NOT_A_CAMERA = frozenset({"video_output", "tuner", "radio"})


def read(path):
    try:
        with open(path) as f:
            return f.read().strip()
    except OSError:
        return None


def video_nodes():
    try:
        names = os.listdir(DEV)
    except OSError:
        return []
    return sorted(n for n in names if n.startswith("video") and n[5:].isdigit())


def camera_owner(node):
    """The hardware device a capture node belongs to, or None for a node
    that is no camera: a virtual one (a loopback another program feeds), a
    codec, an output."""
    link = f"{SYS}/class/video4linux/{node}/device"
    if not os.path.exists(link):
        return None
    owner = os.path.realpath(link)
    if owner.startswith(os.path.realpath(SYS) + "/devices/virtual/"):
        return None
    dev = read(f"{SYS}/class/video4linux/{node}/dev")
    record = read(f"{UDEV_DATA}/c{dev}") if dev else None
    for line in (record or "").splitlines():
        if line.startswith("E:ID_V4L_CAPABILITIES="):
            caps = {word for word in line.split("=", 1)[1].split(":") if word}
            if "capture" not in caps or caps & NOT_A_CAMERA:
                return None
    return owner


def isochronous_interfaces(device):
    """The numbers of a USB device's video streaming interfaces that stream
    over an isochronous endpoint, from the descriptors sysfs keeps."""
    try:
        with open(device + "/descriptors", "rb") as f:
            data = f.read()
    except OSError:
        return set()
    found = set()
    interface = None
    at = 0
    while at + 2 <= len(data):
        length, kind = data[at], data[at + 1]
        if length < 2 or at + length > len(data):
            break
        if kind == INTERFACE and length >= 9:
            interface = (data[at + 2], data[at + 5], data[at + 6])
        elif kind == ENDPOINT and length >= 7 and interface is not None:
            number, cls, subclass = interface
            if cls == VIDEO and subclass == STREAMING and data[at + 3] & 3 == ISOCHRONOUS:
                found.add(number)
        at += length
    return found


def setting_files(device, numbers):
    """The current alternate setting of each of those interfaces."""
    files = []
    try:
        names = os.listdir(device)
    except OSError:
        return files
    for name in names:
        number = read(f"{device}/{name}/bInterfaceNumber") if ":" in name else None
        if number is not None and int(number, 16) in numbers:
            files.append(f"{device}/{name}/bAlternateSetting")
    return files


def survey():
    """The camera nodes, the alternate settings that tell whether an
    isochronous camera streams, and the nodes of every other camera."""
    nodes, settings, others = [], set(), set()
    for node in video_nodes():
        owner = camera_owner(node)
        if owner is None:
            continue
        nodes.append(node)
        # A USB camera's node hangs off one of its interfaces.
        if os.path.exists(owner + "/bInterfaceClass"):
            device = os.path.dirname(owner)
            files = setting_files(device, isochronous_interfaces(device))
            if files:
                settings.update(files)
                continue
        others.add(node)
    return nodes, sorted(settings), others


def held(nodes):
    """Those of the nodes some program of the user's holds open now."""
    prefix = os.path.realpath(DEV) + "/"
    wanted = {prefix + node: node for node in nodes}
    found = set()
    if not wanted:
        return found
    try:
        pids = [p for p in os.listdir(PROC) if p.isdigit()]
    except OSError:
        return found
    for pid in pids:
        fds = f"{PROC}/{pid}/fd"
        try:
            entries = os.listdir(fds)
        except OSError:
            continue
        for fd in entries:
            try:
                target = os.readlink(f"{fds}/{fd}")
            except OSError:
                continue
            if target in wanted:
                found.add(wanted[target])
    return found


def streaming(settings):
    for path in settings:
        value = read(path)
        if value is not None and value.isdigit() and int(value) > 0:
            return True
    return False


class Inotify:
    def __init__(self):
        self.libc = ctypes.CDLL(None, use_errno=True)
        self.fd = self.libc.inotify_init1(os.O_CLOEXEC | os.O_NONBLOCK)
        if self.fd < 0:
            raise OSError(ctypes.get_errno(), "inotify_init1 failed")

    def watch(self, path, mask):
        wd = self.libc.inotify_add_watch(self.fd, os.fsencode(path), mask)
        return wd if wd >= 0 else None

    def unwatch(self, wd):
        self.libc.inotify_rm_watch(self.fd, wd)

    def events(self):
        try:
            data = os.read(self.fd, 65536)
        except BlockingIOError:
            return []
        found = []
        at = 0
        while at + EVENT.size <= len(data):
            wd, mask, _cookie, length = EVENT.unpack_from(data, at)
            name = data[at + EVENT.size:at + EVENT.size + length].rstrip(b"\0")
            found.append((wd, mask, os.fsdecode(name)))
            at += EVENT.size + length
        return found


class Watch:
    """The camera nodes as inotify reports them: each one's opens not yet
    closed, counted from the user's own holders found at the start."""

    def __init__(self, inotify):
        self.inotify = inotify
        self.wd = {}
        self.node_of = {}
        self.unwatched = set()
        self.open = {}
        self.nodes, self.settings, self.others = [], [], set()

    def survey(self):
        self.nodes, self.settings, self.others = survey()
        for node in list(self.wd):
            if node not in self.nodes:
                wd = self.wd.pop(node)
                self.node_of.pop(wd, None)
                self.inotify.unwatch(wd)
        self.unwatched &= set(self.nodes)
        for node in self.nodes:
            self.add(node)
        found = held(self.nodes)
        self.open = {node: max(self.open.get(node, 0), int(node in found)) for node in self.nodes}

    def add(self, node):
        if node in self.wd:
            return
        # Refused while udev has not yet given the user the node: tried
        # again at every poll, and read through /proc meanwhile.
        wd = self.inotify.watch(f"{DEV}/{node}", NODE_EVENTS)
        if wd is None:
            self.unwatched.add(node)
            return
        self.unwatched.discard(node)
        self.wd[node] = wd
        self.node_of[wd] = node

    def retry(self):
        for node in sorted(self.unwatched):
            self.add(node)

    def opened(self, wd):
        node = self.node_of.get(wd)
        if node is not None:
            self.open[node] = self.open.get(node, 0) + 1

    def closed(self, wd):
        node = self.node_of.get(wd)
        if node is None:
            return
        self.open[node] = self.open.get(node, 0) - 1
        # A count that reaches 0 while a holder from before the start
        # remains is held up by it.
        if self.open[node] <= 0:
            self.open[node] = int(node in held([node]))

    def forget(self, wd):
        node = self.node_of.pop(wd, None)
        if node is not None:
            self.wd.pop(node, None)

    def any_open(self):
        return any(self.open.get(node, 0) > 0 for node in self.nodes) or bool(self.unwatched)

    def capturing(self):
        if not self.any_open():
            return False
        if streaming(self.settings):
            return True
        if any(self.open.get(node, 0) > 0 for node in self.others):
            return True
        return bool(held(self.others & self.unwatched))


def main():
    inotify = Inotify()
    if inotify.watch(DEV, DEV_EVENTS) is None:
        print(f"camera-use: cannot watch {DEV}: {os.strerror(ctypes.get_errno())}", file=sys.stderr)
        return 1
    watch = Watch(inotify)
    watch.survey()
    said = None
    settle_at = None
    stdin = sys.stdin.fileno()
    while True:
        now = time.monotonic()
        if settle_at is not None and now >= settle_at:
            settle_at = None
            watch.survey()
        if watch.unwatched:
            watch.retry()
        capturing = watch.capturing()
        if capturing != said:
            print(f"capturing {int(capturing)}", flush=True)
            said = capturing
        timeouts = []
        if settle_at is not None:
            timeouts.append(max(0.0, settle_at - now))
        if watch.any_open():
            timeouts.append(POLL_EVERY)
        timeout = min(timeouts) if timeouts else None
        ready = select.select([inotify.fd, stdin], [], [], timeout)[0]
        if stdin in ready and not os.read(stdin, 4096):
            return 0
        if inotify.fd not in ready:
            continue
        for wd, mask, name in inotify.events():
            if mask & IN_Q_OVERFLOW:
                settle_at = time.monotonic()
            elif mask & DEV_EVENTS:
                if name.startswith("video"):
                    settle_at = time.monotonic() + SETTLE
            elif mask & IN_IGNORED:
                watch.forget(wd)
            elif mask & IN_OPEN:
                watch.opened(wd)
            elif mask & (IN_CLOSE_WRITE | IN_CLOSE_NOWRITE):
                watch.closed(wd)


if __name__ == "__main__":
    sys.exit(main())
