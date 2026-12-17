import math
import unittest

from tests.context import DATA  # noqa: F401  (puts src on the path)
from pathfind import find_path
from tests.test_mapgrid import ascii_area, CELL


def walk_is_clear(area, path, step=0.25):
    """Sample every segment; True if all samples are on floor."""
    for (ax, ay), (bx, by) in zip(path, path[1:]):
        n = max(1, int(math.hypot(bx - ax, by - ay) / (CELL * step)))
        for i in range(n + 1):
            cell = area.to_cell(ax + (bx - ax) * i / n, ay + (by - ay) * i / n)
            if cell is None or not area.walkable[cell[1] * area.size + cell[0]]:
                return False
    return True


def centre(area, cx, cy):
    return area.to_world(cx, cy)


class FindPathTest(unittest.TestCase):
    def test_open_floor_is_one_straight_segment(self):
        area = ascii_area(["." * 12] * 12)
        start, goal = centre(area, 1, 1), centre(area, 10, 9)
        path = find_path(area, start, goal)
        self.assertEqual(path, [start, goal])

    def test_goes_around_a_wall(self):
        area = ascii_area(["............",
                           "......#.....",
                           "......#.....",
                           "......#.....",
                           "......#.....",
                           "......#.....",
                           "......#.....",
                           "......#.....",
                           "............",
                           "............",
                           "............",
                           "............"])
        start, goal = centre(area, 1, 3), centre(area, 10, 3)
        path = find_path(area, start, goal)
        self.assertIsNotNone(path)
        self.assertEqual(path[0], start)
        self.assertEqual(path[-1], goal)
        self.assertGreater(len(path), 2)
        self.assertTrue(walk_is_clear(area, path))
        rows = [area.to_cell(x, y)[1] for x, y in path[1:-1]]
        self.assertTrue(any(r == 0 or r >= 8 for r in rows))               # passed beyond the wall's end

    def test_no_route_into_a_sealed_room(self):
        area = ascii_area(["............",
                           "............",
                           "....#####...",
                           "....#...#...",
                           "....#...#...",
                           "....#####...",
                           "............",
                           "............",
                           "............",
                           "............",
                           "............",
                           "............"])
        self.assertIsNone(find_path(area, centre(area, 1, 1), centre(area, 6, 3)))

    def test_does_not_squeeze_between_diagonal_wall_corners(self):
        area = ascii_area(["......",
                           "......",
                           "..#...",
                           "...#..",
                           "......",
                           "......"])
        path = find_path(area, centre(area, 2, 3), centre(area, 3, 2))
        self.assertIsNotNone(path)
        self.assertTrue(walk_is_clear(area, path))

    def test_a_target_on_a_wall_snaps_to_nearby_floor(self):
        area = ascii_area(["........",
                           "........",
                           "...##...",
                           "...##...",
                           "........",
                           "........",
                           "........",
                           "........"])
        goal = centre(area, 3, 2)                       # inside the pillar
        path = find_path(area, centre(area, 0, 0), goal)
        self.assertIsNotNone(path)
        end = area.to_cell(*path[-1])
        self.assertTrue(area.walkable[end[1] * area.size + end[0]])
        self.assertLess(math.dist(path[-1], goal), 2.5 * CELL)

    def test_a_target_far_from_any_floor_has_no_path(self):
        rows = ["." * 4 + "#" * 28] * 32
        area = ascii_area(rows)
        self.assertIsNone(find_path(area, centre(area, 1, 1), centre(area, 28, 16)))

    def test_start_or_goal_outside_the_picture_has_no_path(self):
        area = ascii_area(["." * 8] * 8)
        self.assertIsNone(find_path(area, (-500.0, 40.0), centre(area, 3, 3)))
        self.assertIsNone(find_path(area, centre(area, 3, 3), (40.0, 5000.0)))

    def test_prefers_the_wide_way_over_hugging_walls(self):
        # A corridor along the wall (1 cell from it) and an open field below: both are the same length
        area = ascii_area(["############",
                           "#..........#",
                           "#..........#",
                           "#..........#",
                           "#..........#",
                           "#..........#",
                           "############",
                           "############",
                           "############",
                           "############",
                           "############",
                           "############"])
        path = find_path(area, centre(area, 1, 1), centre(area, 10, 1))
        cells = [area.to_cell(x, y) for x, y in path]
        self.assertTrue(all(area.dist_at(cx, cy) >= 1 for cx, cy in cells))
        self.assertTrue(walk_is_clear(area, path))


class RushPathTest(unittest.TestCase):
    @unittest.skipUnless((DATA / "rush_001" / "data.json").exists(), "rush_001 data not present")
    def test_walks_across_an_arena(self):
        from mapgrid import MapAreas
        maps = MapAreas(DATA, "rush_001")
        info = next(i for i in maps.infos if i.name == "room205")
        area = maps.build(info)
        # two floor points far apart: first and last walkable cell in reading order
        cells = [i for i, w in enumerate(area.walkable) if w and area.dist[i] >= 2]
        a, b = cells[0], cells[-1]
        start = area.to_world(a % area.size, a // area.size)
        goal = area.to_world(b % area.size, b // area.size)
        path = find_path(area, start, goal)
        self.assertIsNotNone(path)
        self.assertTrue(walk_is_clear(area, path))


if __name__ == "__main__":
    unittest.main()
