"""Tests for tools/wii_viewport.py, with a DOL built in memory (no game data)."""

from __future__ import annotations

import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import wii_viewport as wv  # noqa: E402


def mode(tv: int, fb_w: int, efb_h: int, xfb_h: int, vx: int, vy: int, vw: int, vh: int) -> bytes:
    """Pack one GXRModeObj."""
    return struct.pack(wv.MODE_FORMAT, tv, fb_w, efb_h, xfb_h, vx, vy, vw, vh, 1)


def make_dol(data: bytes) -> bytes:
    """A DOL with one data section holding ``data`` at address 0x80361b60."""
    header = bytearray(wv.DOL_HEADER)
    struct.pack_into(">I", header, 4 * 7, wv.DOL_HEADER)  # file offset of data section 0
    struct.pack_into(">I", header, 0x48 + 4 * 7, 0x80361B60)
    struct.pack_into(">I", header, 0x90 + 4 * 7, len(data))
    return bytes(header) + data


# the four tables measured in Fire Emblem: Radiant Dawn (RFEP01)
RADIANT_DAWN = (mode(0, 640, 480, 480, 40, 0, 640, 480) + mode(8, 640, 480, 480, 40, 0, 640, 480)
                + mode(4, 640, 528, 528, 40, 23, 640, 528) + mode(0x14, 640, 480, 480, 40, 0, 640, 480))


class FindModes(unittest.TestCase):
    """find_modes reads the tables and ignores everything else."""

    def test_radiant_dawn_tables_fit_640_wide_at_40(self) -> None:
        modes = wv.find_modes(make_dol(RADIANT_DAWN))
        self.assertEqual(len(modes), 4)
        self.assertTrue(all(m.viewport_x == (40, 640, 720) for m in modes))

    def test_688_wide_viewport_is_not_this_game(self) -> None:
        """16/688 (the Nintendont width) leaves 24 black pixels per side of a 640 wide picture."""
        m = wv.find_modes(make_dol(RADIANT_DAWN))[0]
        self.assertNotEqual(m.viewport_x, (16, 688, 720))
        self.assertEqual((m.x_origin - 16), 24)

    def test_pal_height_is_centered_with_even_start(self) -> None:
        pal = [m for m in wv.find_modes(make_dol(RADIANT_DAWN)) if m.name == "PAL 576i"][0]
        self.assertEqual(pal.viewport_y, (24, 528, 576))  # the game's 23 rounds up to an even start

    def test_noise_is_ignored(self) -> None:
        self.assertEqual(wv.find_modes(make_dol(bytes(range(256)) * 8)), [])

    def test_off_center_table_is_ignored(self) -> None:
        self.assertEqual(wv.find_modes(make_dol(mode(0, 640, 480, 480, 10, 0, 640, 480))), [])

    def test_short_file_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            wv.find_modes(b"\0" * 16)


if __name__ == "__main__":
    unittest.main()
