import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from tests.context import DATA  # noqa: F401
from brain import Brain, ARRIVED_WITHIN


def write_map(root, name="m", rooms=False):
    folder = Path(root) / name
    folder.mkdir()
    img = Image.new("RGBA", (64, 64), (120, 110, 90, 255))
    for i in range(64):                      # wall at x=32 with a gap in the middle
        if not 24 <= i <= 40:
            img.putpixel((32, i), (0, 0, 0, 255))
    if rooms:
        data = {"x": -9, "y": 9, "scale": 9, "rooms": [
            {"name": "a", "x": 0, "y": 1024, "scale": 1, "bounds": {"minX": 0, "maxX": 1024, "minY": 0, "maxY": 1024}},
            {"name": "b", "x": 5000, "y": 1024, "scale": 1, "bounds": {"minX": 5000, "maxX": 6024, "minY": 0, "maxY": 1024}}]}
        img.save(folder / "radar_a.png")
        img.save(folder / "radar_b.png")
    else:
        data = {"x": 0, "y": 1024, "scale": 1}
        img.save(folder / "radar.png")
    (folder / "data.json").write_text(json.dumps(data))


def frame(map_name="m", x=100.0, y=500.0, dead=False, local=True):
    players = [{"m_idx": 1, "m_is_local": local, "m_is_dead": dead, "m_team": 2, "m_position": {"x": x, "y": y, "z": 0}}]
    return {"m_map": map_name, "m_players": players}


class BrainTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        write_map(self.tmp.name)
        self.brain = Brain(Path(self.tmp.name))

    def test_idle_until_there_is_a_game_and_a_target(self):
        self.assertEqual(self.brain.plan()["state"], "no_game")
        self.brain.on_frame(frame())
        self.assertEqual(self.brain.plan()["state"], "idle")
        self.assertEqual(self.brain.plan()["me"], {"x": 100.0, "y": 500.0})

    def test_a_map_without_data_is_reported(self):
        self.brain.on_frame(frame("unknown_map"))
        self.assertEqual(self.brain.plan()["state"], "no_map")

    def test_walks_to_a_target_through_the_gap(self):
        self.brain.on_frame(frame(x=100, y=500))
        self.assertTrue(self.brain.set_target(900, 500))
        self.brain.tick()
        plan = self.brain.plan()
        self.assertEqual(plan["state"], "walking")
        self.assertEqual(plan["target"], {"x": 900.0, "y": 500.0})
        self.assertEqual(plan["path"][0], {"x": 100.0, "y": 500.0})
        self.assertEqual(plan["path"][-1], {"x": 900.0, "y": 500.0})

    def test_arrives_and_stops(self):
        self.brain.on_frame(frame())
        self.brain.set_target(300, 500)
        self.brain.on_frame(frame(x=300 - ARRIVED_WITHIN + 1, y=500))
        self.brain.tick()
        self.assertEqual(self.brain.plan()["state"], "arrived")
        self.assertIsNone(self.brain.plan()["target"])
        self.assertEqual(self.brain.plan()["path"], [])

    def test_a_target_outside_the_map_is_refused(self):
        self.brain.on_frame(frame())
        self.assertFalse(self.brain.set_target(5000, 500))
        self.assertFalse(self.brain.set_target(float("nan"), 500))
        self.assertFalse(self.brain.set_target(float("inf"), 500))
        self.assertFalse(self.brain.set_target("5", 500))
        self.assertIsNone(self.brain.plan()["target"])

    def test_no_target_without_a_player_to_start_from(self):
        self.assertFalse(self.brain.set_target(300, 500))
        self.brain.on_frame(frame(dead=True))
        self.assertFalse(self.brain.set_target(300, 500))
        self.assertEqual(self.brain.plan()["state"], "no_player")

    def test_clear_target(self):
        self.brain.on_frame(frame())
        self.brain.set_target(900, 500)
        self.brain.tick()
        self.brain.clear_target()
        self.assertEqual(self.brain.plan()["state"], "idle")
        self.assertEqual(self.brain.plan()["path"], [])

    def test_a_new_map_drops_the_target(self):
        write_map(self.tmp.name, "other")
        self.brain.on_frame(frame())
        self.brain.set_target(900, 500)
        self.brain.on_frame(frame("other"))
        self.assertIsNone(self.brain.plan()["target"])

    def test_the_path_follows_the_player_as_they_move(self):
        self.brain.on_frame(frame(x=100, y=500))
        self.brain.set_target(900, 500)
        self.brain.tick()
        self.brain.on_frame(frame(x=400, y=520))
        self.brain.tick()
        self.assertEqual(self.brain.plan()["path"][0], {"x": 400.0, "y": 520.0})

    def test_no_route_is_reported(self):
        folder = Path(self.tmp.name) / "sealed"
        folder.mkdir()
        img = Image.new("RGBA", (64, 64), (120, 110, 90, 255))
        for i in range(64):
            img.putpixel((32, i), (0, 0, 0, 255))      # a wall with no gap
        img.save(folder / "radar.png")
        (folder / "data.json").write_text(json.dumps({"x": 0, "y": 1024, "scale": 1}))
        self.brain.on_frame(frame("sealed", x=100, y=500))
        self.assertTrue(self.brain.set_target(900, 500))
        self.brain.tick()
        self.assertEqual(self.brain.plan()["state"], "no_path")


class RoomsBrainTest(unittest.TestCase):
    def test_a_target_from_an_earlier_arena_is_dropped(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_map(tmp, "r", rooms=True)
            brain = Brain(Path(tmp))
            brain.on_frame(frame("r", x=100, y=500))
            self.assertTrue(brain.set_target(900, 500))
            self.assertFalse(brain.set_target(5500, 500))        # other arena than yours
            brain.on_frame(frame("r", x=5100, y=500))           # next round, new arena
            self.assertIsNone(brain.plan()["target"])


if __name__ == "__main__":
    unittest.main()
