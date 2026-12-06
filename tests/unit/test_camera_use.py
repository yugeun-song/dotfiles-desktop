"""Tests for quickshell/bar/scripts/camera-use.py, which tells the bar whether
a camera is taking pictures.

The script runs whole against a /dev, a sysfs and a udev record built here:
regular files stand in for the capture nodes, and the tests open and close
them as a camera program would. inotify reports those opens as it does a
device's, and /proc shows them held. Nothing here opens a real camera or
reads the machine's.
"""

import os
import pathlib
import select
import subprocess
import sys
import tempfile
import time
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[2] / "quickshell/bar/scripts/camera-use.py"
WAIT = 3.0


def device_descriptor():
    return bytes([18, 1] + [0] * 16)


def config_descriptor():
    return bytes([9, 2, 0, 0, 2, 1, 0, 0x80, 50])


def interface(number, alternate, subclass, endpoints):
    return bytes([9, 4, number, alternate, endpoints, 0x0E, subclass, 0, 0])


def endpoint(address, transfer):
    return bytes([7, 5, address, transfer, 0x00, 0x02, 1])


def descriptors(streaming_transfer):
    """A webcam's: control interface 0, streaming interface 1 with no
    endpoint at rest and one of the given transfer type at setting 1."""
    data = device_descriptor() + config_descriptor()
    data += interface(0, 0, 0x01, 1) + endpoint(0x81, 3)
    data += interface(1, 0, 0x02, 0)
    data += interface(1, 1, 0x02, 1) + endpoint(0x82, streaming_transfer)
    return data


ISOCHRONOUS = 1
BULK = 2


class Tree:
    def __init__(self, root):
        self.root = pathlib.Path(root)
        self.dev = self.root / "dev"
        self.sys = self.root / "sys"
        self.udev = self.root / "udev"
        for d in (self.dev, self.sys / "class/video4linux", self.udev):
            d.mkdir(parents=True)

    def usb_camera(self, bus, node, minor, transfer, caps=":capture:"):
        device = self.sys / f"devices/pci0/usb{bus}/{bus}-1"
        device.mkdir(parents=True)
        (device / "descriptors").write_bytes(descriptors(transfer))
        for number in (0, 1):
            iface = device / f"{bus}-1:1.{number}"
            iface.mkdir()
            (iface / "bInterfaceClass").write_text("0e\n")
            (iface / "bInterfaceNumber").write_text(f"{number:02x}\n")
            (iface / "bAlternateSetting").write_text(" 0\n")
        self.node(node, minor, device / f"{bus}-1:1.0", caps)
        return device / f"{bus}-1:1.1/bAlternateSetting"

    def node(self, node, minor, owner, caps):
        v4l = self.sys / "class/video4linux" / node
        v4l.mkdir()
        if owner is not None:
            (v4l / "device").symlink_to(owner)
        (v4l / "dev").write_text(f"81:{minor}\n")
        (self.udev / f"c81:{minor}").write_text(f"E:ID_V4L_CAPABILITIES={caps}\n")
        (self.dev / node).write_text("")


class Helper:
    def __init__(self, tree):
        env = dict(os.environ, CAMERA_USE_DEV=str(tree.dev), CAMERA_USE_SYS=str(tree.sys),
                   CAMERA_USE_UDEV=str(tree.udev), CAMERA_USE_POLL="0.05", CAMERA_USE_SETTLE="0.1")
        self.proc = subprocess.Popen([sys.executable, "-I", "-S", str(SCRIPT)], env=env,
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.pending = b""

    def line(self, within=WAIT):
        end = time.monotonic() + within
        while b"\n" not in self.pending:
            left = end - time.monotonic()
            if left <= 0 or not select.select([self.proc.stdout], [], [], left)[0]:
                return None
            data = os.read(self.proc.stdout.fileno(), 4096)
            if not data:
                return None
            self.pending += data
        line, self.pending = self.pending.split(b"\n", 1)
        return line.decode()

    def quiet(self, within=0.4):
        return self.line(within) is None

    def stop(self):
        if not self.proc.stdin.closed:
            self.proc.stdin.close()
        try:
            self.proc.wait(timeout=WAIT)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()
        self.proc.stdout.close()
        self.proc.stderr.close()


class CameraUseTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.tree = Tree(self.tmp.name)
        self.helpers = []

    def tearDown(self):
        for helper in self.helpers:
            helper.stop()
        self.tmp.cleanup()

    def start(self):
        helper = Helper(self.tree)
        self.helpers.append(helper)
        return helper

    def test_an_isochronous_camera_counts_while_it_streams_not_while_it_is_open(self):
        setting = self.tree.usb_camera(1, "video0", 0, ISOCHRONOUS)
        helper = self.start()
        self.assertEqual(helper.line(), "capturing 0")
        with open(self.tree.dev / "video0"):
            self.assertTrue(helper.quiet(), "opened without streaming is no picture")
            setting.write_text(" 5\n")
            self.assertEqual(helper.line(), "capturing 1")
            setting.write_text(" 0\n")
            self.assertEqual(helper.line(), "capturing 0")
            setting.write_text(" 3\n")
            self.assertEqual(helper.line(), "capturing 1")
        setting.write_text(" 0\n")
        self.assertEqual(helper.line(), "capturing 0")

    def test_nothing_is_read_while_no_node_is_open(self):
        setting = self.tree.usb_camera(1, "video0", 0, ISOCHRONOUS)
        helper = self.start()
        self.assertEqual(helper.line(), "capturing 0")
        # A setting no open came with is not looked at: no timer runs.
        setting.write_text(" 5\n")
        self.assertTrue(helper.quiet(0.5))

    def test_a_node_held_before_the_start_is_found(self):
        setting = self.tree.usb_camera(1, "video0", 0, ISOCHRONOUS)
        setting.write_text(" 2\n")
        with open(self.tree.dev / "video0"):
            helper = self.start()
            self.assertEqual(helper.line(), "capturing 1")
            setting.write_text(" 0\n")
            self.assertEqual(helper.line(), "capturing 0")

    def test_a_second_holder_from_before_the_start_keeps_the_watch(self):
        # Both found in /proc count as one open: the first close takes the
        # count to 0, and only a look at /proc finds the second still there.
        setting = self.tree.usb_camera(1, "video0", 0, ISOCHRONOUS)
        first = open(self.tree.dev / "video0")
        with open(self.tree.dev / "video0"):
            helper = self.start()
            self.assertEqual(helper.line(), "capturing 0")
            first.close()
            time.sleep(0.2)
            setting.write_text(" 1\n")
            self.assertEqual(helper.line(), "capturing 1")
            setting.write_text(" 0\n")
            self.assertEqual(helper.line(), "capturing 0")

    def test_a_bulk_camera_counts_while_its_node_is_held(self):
        self.tree.usb_camera(2, "video2", 2, BULK)
        helper = self.start()
        self.assertEqual(helper.line(), "capturing 0")
        with open(self.tree.dev / "video2"):
            self.assertEqual(helper.line(), "capturing 1")
        self.assertEqual(helper.line(), "capturing 0")

    def test_a_node_that_is_no_camera_is_left_alone(self):
        self.tree.node("video7", 7, None, ":capture:")
        codec = self.tree.sys / "devices/platform/codec"
        codec.mkdir(parents=True)
        self.tree.node("video8", 8, codec, ":video_m2m:")
        virtual = self.tree.sys / "devices/virtual/video4linux/video9"
        virtual.mkdir(parents=True)
        self.tree.node("video9", 9, virtual, ":capture:")
        helper = self.start()
        self.assertEqual(helper.line(), "capturing 0")
        with open(self.tree.dev / "video7"), open(self.tree.dev / "video8"), open(self.tree.dev / "video9"):
            self.assertTrue(helper.quiet())

    def test_a_camera_that_appears_later_is_watched(self):
        helper = self.start()
        self.assertEqual(helper.line(), "capturing 0")
        setting = self.tree.usb_camera(1, "video0", 0, ISOCHRONOUS)
        time.sleep(0.4)
        with open(self.tree.dev / "video0"):
            setting.write_text(" 4\n")
            self.assertEqual(helper.line(), "capturing 1")
        self.assertEqual(helper.line(), "capturing 0")

    def test_the_end_of_stdin_ends_it(self):
        helper = self.start()
        self.assertEqual(helper.line(), "capturing 0")
        helper.proc.stdin.close()
        self.assertEqual(helper.proc.wait(timeout=WAIT), 0)

    def test_a_dev_it_cannot_watch_stops_it_with_the_reason(self):
        self.tree.dev.rmdir()
        helper = self.start()
        self.assertEqual(helper.proc.wait(timeout=WAIT), 1)
        self.assertIn("cannot watch", helper.proc.stderr.read().decode())


if __name__ == "__main__":
    unittest.main()
