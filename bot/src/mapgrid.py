"""Walkable grids built from the webapp's radar images.

A radar image is a 1024-unit-per-pixel-scale picture of the floor: black (or
transparent) pixels are walls and void, everything else is floor. Maps made of
arenas (Rush) list them under `rooms` in data.json, one image each.

Limits: props such as crates look like floor on the picture, and stacked maps
(nuke, vertigo) only get their upper level.
"""
from __future__ import annotations

import json
import math
from collections import deque
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageChops

IMAGE_UNITS = 1024      # a radar image spans 1024 * scale world units
CELL_PX = 4             # image pixels per grid cell
FLOOR_BRIGHTNESS = 8    # pixels this dark or darker are not floor
FLOOR_COVERAGE = 224    # a cell is floor if at least this much of it (of 255) is: even a thin wall blocks


class Area:
    """One radar image as a grid. Row 0 is the top (largest y) of the picture."""

    def __init__(self, name, x, y, cell, size, walkable, dist):
        self.name, self.x, self.y = name, x, y      # x, y: world position of the top-left corner
        self.cell, self.size = cell, size           # world units per cell, cells per side
        self.walkable, self.dist = walkable, dist

    @classmethod
    def from_mask(cls, name, x, y, cell, size, walkable):
        return cls(name, x, y, cell, size, walkable, _wall_distance(size, walkable))

    def to_cell(self, x, y):
        cx = math.floor((x - self.x) / self.cell)
        cy = math.floor((self.y - y) / self.cell)
        return (cx, cy) if 0 <= cx < self.size and 0 <= cy < self.size else None

    def to_world(self, cx, cy):
        return (self.x + (cx + 0.5) * self.cell, self.y - (cy + 0.5) * self.cell)

    def dist_at(self, cx, cy):
        return self.dist[cy * self.size + cx]


def _wall_distance(size, walkable):
    """Cells to the nearest wall (0 on a wall). The picture's edge counts as one."""
    dist = [-1] * (size * size)
    queue = deque()
    for i in range(size * size):
        if not walkable[i]:
            dist[i] = 0
            queue.append(i)
    for i in range(size * size):
        cx, cy = i % size, i // size
        if walkable[i] and (cx in (0, size - 1) or cy in (0, size - 1)):
            dist[i] = 1
            queue.append(i)
    while queue:
        i = queue.popleft()
        cx, cy = i % size, i // size
        d = dist[i] + 1
        for ny in range(max(0, cy - 1), min(size, cy + 2)):
            for nx in range(max(0, cx - 1), min(size, cx + 2)):
                j = ny * size + nx
                if dist[j] < 0:
                    dist[j] = d
                    queue.append(j)
    return dist


def area_from_image(img, name, x, y, scale, size=None):
    img = img.convert("RGBA")
    r, g, b, a = img.split()
    bright = ImageChops.lighter(ImageChops.lighter(r, g), b).point(lambda v: 255 if v > FLOOR_BRIGHTNESS else 0)
    floor = ImageChops.darker(bright, a.point(lambda v: 255 if v > 0 else 0))
    size = size or img.width // CELL_PX
    coverage = floor.resize((size, size), Image.BOX)
    walkable = bytearray(1 if v >= FLOOR_COVERAGE else 0 for v in coverage.tobytes())
    return Area.from_mask(name, x, y, IMAGE_UNITS * scale / size, size, walkable)


@dataclass
class AreaInfo:
    name: str
    x: float
    y: float
    scale: float
    image: Path
    bounds: dict | None = None

    def contains(self, px, py):
        span = IMAGE_UNITS * self.scale
        return self.x <= px <= self.x + span and self.y - span <= py <= self.y

    def floor_distance(self, px, py):
        b = self.bounds
        if not b:
            return 0.0
        return math.hypot(max(b["minX"] - px, 0, px - b["maxX"]), max(b["minY"] - py, 0, py - b["maxY"]))


class MapAreas:
    """The areas of one map. Grids are built the first time they are needed."""

    def __init__(self, data_dir, map_name):
        folder = Path(data_dir) / map_name
        self.infos: list[AreaInfo] = []
        self._built: dict[str, Area] = {}
        try:
            data = json.loads((folder / "data.json").read_text())
        except (OSError, ValueError):
            return
        try:
            if data.get("rooms"):
                for r in data["rooms"]:
                    self.infos.append(AreaInfo(r["name"], float(r["x"]), float(r["y"]), float(r["scale"]),
                                               folder / f"radar_{r['name']}.png", r.get("bounds")))
            else:
                self.infos.append(AreaInfo(map_name, float(data["x"]), float(data["y"]), float(data["scale"]),
                                           folder / "radar.png"))
        except (KeyError, TypeError, ValueError):
            self.infos = []

    def pick(self, px, py):
        """The area a world position is in: any image it falls on, the nearest drawn floor first."""
        found = [i for i in self.infos if i.contains(px, py)]
        return min(found, key=lambda i: i.floor_distance(px, py), default=None)

    def build(self, info):
        if info.name not in self._built:
            with Image.open(info.image) as img:
                self._built[info.name] = area_from_image(img, info.name, info.x, info.y, info.scale)
        return self._built[info.name]
