#!/usr/bin/env python3
"""Tell which evWii TV viewport fits a Wii game, from its main.dol.

evWii crops the 720 pixel wide video signal to the TV viewport and the scaler
stretches what is left to the screen. Anything of the viewport that the game
does not draw on stays black. So the viewport that fills the screen is the one
that matches the picture the game sends: the ``viXOrigin`` and ``viWidth`` of
its ``GXRModeObj`` video mode tables (libogc and the Nintendo SDK).

Usage:
    wii_viewport.py main.dol [main.dol ...]

The DOL is only read. Extract it from the disc with ``wit extract``.
"""

from __future__ import annotations

import argparse
import logging
import struct
import sys
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger("wii_viewport")

DOL_SECTIONS = 18
DOL_HEADER = 0x100
SIGNAL_WIDTH = 720  # pixels per line of the signal evWii crops
MODE_FORMAT = ">IHHHHHHHxxI"  # viTVmode, fbWidth, efbHeight, xfbHeight, viXOrigin, viYOrigin, viWidth, viHeight, xFBmode
MODE_SIZE = struct.calcsize(MODE_FORMAT)
TV_MODES = {0: "NTSC 480i", 4: "PAL 576i", 8: "NTSC 480p", 20: "EURGB60 480i", 24: "EURGB60 480p"}  # viTVmode >> 2 and so on


@dataclass(frozen=True)
class VideoMode:
    """One GXRModeObj found in a DOL."""

    address: int
    tv_mode: int
    fb_width: int
    xfb_height: int
    x_origin: int
    y_origin: int
    width: int
    height: int

    @property
    def name(self) -> str:
        """Human name of the TV mode."""
        return TV_MODES.get(self.tv_mode, f"mode {self.tv_mode:#x}")

    @property
    def total_lines(self) -> int:
        """Lines of the signal this mode lives in (480 or 576)."""
        return 576 if self.height > 480 else 480

    @property
    def viewport_x(self) -> tuple[int, int, int]:
        """The evWii width (start, size, end) that shows exactly this picture."""
        return self.x_origin, self.width, SIGNAL_WIDTH

    @property
    def viewport_y(self) -> tuple[int, int, int]:
        """The evWii height (start, size, end), centered with an even start.

        An odd start could swap the fields of an interlaced picture.
        """
        start = (self.total_lines - self.height) // 2
        return start - start % 2, self.height, self.total_lines


def _sections(dol: bytes) -> list[tuple[int, int, int]]:
    """Return (file offset, memory address, size) of each used DOL section."""
    offsets = struct.unpack_from(f">{DOL_SECTIONS}I", dol, 0)
    addresses = struct.unpack_from(f">{DOL_SECTIONS}I", dol, 0x48)
    sizes = struct.unpack_from(f">{DOL_SECTIONS}I", dol, 0x90)
    return [(o, a, s) for o, a, s in zip(offsets, addresses, sizes) if s]


def find_modes(dol: bytes) -> list[VideoMode]:
    """Find the video mode tables of a DOL.

    A table is accepted when its picture is centered in the 720 pixel signal
    (``2 * viXOrigin + viWidth == 720``), which every SDK table is.

    Args:
        dol: The bytes of a main.dol.

    Returns:
        The tables found, in file order.

    Raises:
        ValueError: If the data is too short to be a DOL.
    """
    if len(dol) < DOL_HEADER:
        raise ValueError("not a DOL: shorter than its header")
    found: list[VideoMode] = []
    for offset, address, size in _sections(dol):
        end = min(offset + size, len(dol)) - MODE_SIZE
        for pos in range(offset, end + 1, 4):
            tv, fb_w, efb_h, xfb_h, vx, vy, vw, vh, xfb_mode = struct.unpack_from(MODE_FORMAT, dol, pos)
            if (tv < 0x20 and xfb_mode < 4 and 320 <= fb_w <= SIGNAL_WIDTH and 200 <= efb_h <= 576 and 200 <= xfb_h <= 576
                    and 2 * vx + vw == SIGNAL_WIDTH and 200 <= vh <= 576):
                found.append(VideoMode(address + pos - offset, tv, fb_w, xfb_h, vx, vy, vw, vh))
    return found


def report(path: Path) -> str:
    """Describe the viewports that fit the game of ``path``."""
    modes = find_modes(path.read_bytes())
    if not modes:
        return f"{path}: no video mode table found"
    lines = [f"{path}:"]
    for m in modes:
        x, y = m.viewport_x, m.viewport_y
        lines.append(f"  {m.address:#010x} {m.name:<13} picture {m.width}x{m.height} at x={m.x_origin}"
                     f" -> width {x[1]} ({x[0]}/{x[1]}/{x[2]}), height {y[1]} ({y[0]}/{y[1]}/{y[2]})")
    widths = sorted({m.width for m in modes})
    lines.append(f"  widths used: {', '.join(map(str, widths))}")
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    """Run the command line; return the exit status."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("dol", nargs="+", type=Path, help="main.dol of a Wii game")
    args = parser.parse_args(argv)
    status = 0
    for path in args.dol:
        try:
            print(report(path))
        except (OSError, ValueError) as err:
            logger.error("%s: %s", path, err)
            status = 1
    return status


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    sys.exit(main(sys.argv[1:]))
