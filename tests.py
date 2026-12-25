from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from reading import dimensions, set_mode, LARGE, NATIVE
from panels import Panels


class Tests(unittest.TestCase):
    def test_restore(self):
        with TemporaryDirectory() as tmp:
            file = Path(tmp) / "settings.tml"
            marker = Path(tmp) / "flag"
            data = (
                b'[graphics.window]\r\nmode = "exclusive"\r\n'
                b"[graphics.window.fullscreen]\r\nheight = 1440\r\nwidth = 3440\r\n"
                b"[graphics.window.windowed]\r\nwidth = 1024\r\n"
            )
            self.assertEqual(dimensions(data)[0], NATIVE)
            file.write_bytes(data)
            set_mode(file, marker, True)
            self.assertEqual(dimensions(file.read_bytes())[0], LARGE)
            file.write_bytes(file.read_bytes() + b"\n# other setting\n")
            set_mode(file, marker, False)
            self.assertEqual(file.read_bytes(), data + b"\n# other setting\n")
            self.assertFalse(marker.exists())

    def test_map_size(self):
        panel = Panels.__new__(Panels)
        panel.models = lambda scene: [1, 2]
        panel.model = lambda addr, scene: (b"PNL_MAPGEN_12x10", 0, 11, 1)
        self.assertEqual(panel.root((1,), "MAPGEN_6x5")[0], 2)

    def test_refresh_fonts(self):
        import struct

        panel = Panels.__new__(Panels)
        panel.fonts_count_addr = 0x1000
        panel.fonts_addr = 0x1008
        panel.nui_scale_addr = 0x2000
        panel.nui_dirty_addr = 0x2004
        mem = {
            (0x1000, 4): struct.pack("<i", 3),
            (0x1008, 8): struct.pack("<Q", 0x3000),
            (0x3000, 24): struct.pack("<3Q", 0x4000, 0x4100, 0x4200),
            (0x4040, 8): struct.pack("<Q", 0x5000),
            (0x4140, 8): struct.pack("<Q", 0x5100),
            (0x4240, 8): struct.pack("<Q", 0x5200),
            (0x5068, 2): b"\x01\x00",  # TTF, clean -> should mark dirty
            (0x5168, 2): b"\x00\x00",  # bitmap -> should skip
            (0x5268, 2): b"\x01\x01",  # TTF, already dirty -> should skip
        }
        writes = []
        panel.read = lambda addr, length: mem.get((addr, length), b"")
        panel.write = lambda addr, data: writes.append((addr, data))
        self.assertEqual(panel.refresh_fonts(1.3), 1)
        self.assertEqual(
            writes,
            [
                (0x5069, b"\x01"),
                (0x2000, struct.pack("<f", 1.3)),
                (0x2004, b"\x01"),
            ],
        )


from zoom_ui import Zoom, limit


class ZoomTests(unittest.TestCase):
    def test_session_default_and_map(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            size = (3440, 1440)
            zoom = Zoom(folder)

            def press(*keys, blocked=False):
                return zoom.update(set(keys).__contains__, size, 1.0, blocked)

            self.assertEqual(press(17, 187), (1.1, False))
            self.assertEqual(press(17, 187), (1.1, False))
            press()
            self.assertEqual(press(17, 107), (1.2, False))
            press()
            self.assertEqual(press(17, 16, 48), (1.2, True))
            self.assertEqual(press(17, 48), (1.2, False))
            self.assertEqual(press(blocked=True), (1.0, False))
            self.assertEqual(press(), (1.2, False))
            self.assertEqual(press(17, 109), (1.1, False))
            press()
            self.assertEqual(press(17, 48), (1.0, False))
            zoom = Zoom(folder)
            self.assertEqual(press(), (1.2, False))
            press(17, 48)
            press()
            self.assertEqual(press(17, 16, 48), (1.0, True))
            self.assertEqual(Zoom(folder).choice, 10)

    def test_limits(self):
        self.assertEqual(limit((3440, 1440)), 18)
        self.assertEqual(limit((2560, 1080)), 16)
        with TemporaryDirectory() as tmp:
            z = Zoom(Path(tmp))
            self.assertEqual(
                z.update({17, 189}.__contains__, (2560, 1080), 1.0, False), (1.0, False)
            )
            z.update(lambda key: False, (2560, 1080), 1.0, False)
            z = Zoom(Path(tmp))
            self.assertEqual(
                z.update({17, 187}.__contains__, (2560, 1080), 1.6, False), (1.6, False)
            )


if __name__ == "__main__":
    unittest.main()
