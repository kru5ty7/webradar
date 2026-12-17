import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from tests.context import DATA
from mapgrid import Area, MapAreas

CELL = 10.0


def ascii_area(rows, name="a", x=0.0):
    """'#' wall, '.' floor. Top-left corner at world (x, len(rows) * CELL)."""
    size = len(rows)
    walkable = bytearray(1 if ch == "." else 0 for row in rows for ch in row)
    return Area.from_mask(name, x, size * CELL, CELL, size, walkable)


class AreaTest(unittest.TestCase):
    def test_world_and_cell_coordinates_round_trip(self):
        area = ascii_area(["....", "....", "....", "...."], x=100.0)
        self.assertEqual(area.to_cell(100.0, 40.0), (0, 0))
        self.assertEqual(area.to_cell(139.9, 0.1), (3, 3))
        self.assertEqual(area.to_world(0, 0), (105.0, 35.0))
        self.assertEqual(area.to_cell(*area.to_world(2, 1)), (2, 1))

    def test_outside_the_image_is_not_a_cell(self):
        area = ascii_area(["..", ".."])
        self.assertIsNone(area.to_cell(-0.1, 10.0))
        self.assertIsNone(area.to_cell(10.0, 20.1))
        self.assertIsNone(area.to_cell(20.0, 10.0))

    def test_distance_to_the_nearest_wall_counts_cells(self):
        area = ascii_area(["#######",
                           "#.....#",
                           "#.....#",
                           "#.....#",
                           "#######",
                           "#######",
                           "#######"])
        self.assertEqual(area.dist_at(0, 0), 0)
        self.assertEqual(area.dist_at(1, 1), 1)
        self.assertEqual(area.dist_at(3, 2), 2)

    def test_the_picture_edge_counts_as_a_wall(self):
        area = ascii_area(["...", "...", "..."])
        self.assertEqual(area.dist_at(0, 0), 1)
        self.assertEqual(area.dist_at(1, 1), 2)


class MapAreasTest(unittest.TestCase):
    def make_map(self, tmp, data, images):
        folder = Path(tmp) / "m"
        folder.mkdir()
        (folder / "data.json").write_text(json.dumps(data))
        for name, img in images.items():
            img.save(folder / name)

    def floor_image(self, size=64, wall=(0, 0, 0, 255)):
        img = Image.new("RGBA", (size, size), (120, 110, 90, 255))
        for i in range(size):               # a wall down the middle with a gap
            if not 28 <= i <= 36:
                img.putpixel((size // 2, i), wall)
        return img

    def test_single_map_reads_floor_from_radar_png(self):
        with tempfile.TemporaryDirectory() as tmp:
            img = self.floor_image()
            for px in range(4):                 # a 4 px block of transparent = void
                for py in range(4):
                    img.putpixel((px, py), (0, 0, 0, 0))
            self.make_map(tmp, {"x": 0, "y": 1024, "scale": 1}, {"radar.png": img})
            maps = MapAreas(Path(tmp), "m")
            self.assertEqual([i.name for i in maps.infos], ["m"])
            area = maps.build(maps.infos[0])
            self.assertEqual(area.size, 16)          # 64 px / 4 px per cell
            self.assertEqual(area.cell, 64.0)        # 1024 units / 16 cells
            self.assertFalse(area.walkable[0])       # void
            self.assertTrue(area.walkable[8 * 16 + 2])
            self.assertFalse(area.walkable[2 * 16 + 8])   # the wall
            self.assertTrue(area.walkable[8 * 16 + 8])    # the gap

    def test_rooms_become_one_area_each(self):
        with tempfile.TemporaryDirectory() as tmp:
            rooms = [
                {"name": "a", "x": 0, "y": 1024, "scale": 1, "bounds": {"minX": 0, "maxX": 500, "minY": 600, "maxY": 1024}},
                {"name": "b", "x": 2000, "y": 1024, "scale": 1, "bounds": {"minX": 2000, "maxX": 2500, "minY": 600, "maxY": 1024}},
            ]
            self.make_map(tmp, {"x": -5, "y": 5, "scale": 18, "rooms": rooms},
                          {"radar_a.png": self.floor_image(), "radar_b.png": self.floor_image()})
            maps = MapAreas(Path(tmp), "m")
            self.assertEqual([i.name for i in maps.infos], ["a", "b"])
            self.assertEqual(maps.pick(100, 900).name, "a")
            self.assertEqual(maps.pick(2100, 900).name, "b")
            self.assertIsNone(maps.pick(1500, 900))
            self.assertIs(maps.build(maps.infos[0]), maps.build(maps.infos[0]))   # built once

    def test_where_images_overlap_the_nearer_floor_wins(self):
        with tempfile.TemporaryDirectory() as tmp:
            rooms = [
                {"name": "c", "x": 0, "y": 1024, "scale": 1, "bounds": {"minX": 0, "maxX": 700, "minY": 0, "maxY": 1024}},
                {"name": "d", "x": 900, "y": 1024, "scale": 1, "bounds": {"minX": 1300, "maxX": 1900, "minY": 0, "maxY": 1024}},
            ]
            self.make_map(tmp, {"x": 0, "y": 0, "scale": 1, "rooms": rooms},
                          {"radar_c.png": self.floor_image(), "radar_d.png": self.floor_image()})
            maps = MapAreas(Path(tmp), "m")
            self.assertEqual(maps.pick(950, 500).name, "c")    # 250 from c's floor, 350 from d's
            self.assertEqual(maps.pick(1010, 500).name, "d")   # 310 from c, 290 from d

    def test_unknown_map_has_no_areas(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(MapAreas(Path(tmp), "nope").infos, [])


@unittest.skipUnless((DATA / "rush_001" / "data.json").exists(), "rush_001 data not present")
class RushDataTest(unittest.TestCase):
    def test_every_rush_arena_has_floor_to_walk_on(self):
        maps = MapAreas(DATA, "rush_001")
        self.assertEqual(len(maps.infos), 20)
        for info in maps.infos:
            area = maps.build(info)
            self.assertGreater(sum(area.walkable), 500, info.name)


if __name__ == "__main__":
    unittest.main()
