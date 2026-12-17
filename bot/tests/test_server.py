import asyncio
import json
import tempfile
import unittest
from pathlib import Path

import websockets

from tests.context import DATA  # noqa: F401
from server import origin_ok, BotServer
from tests.test_brain import write_map, frame


class OriginTest(unittest.TestCase):
    def test_pages_from_other_sites_are_refused(self):
        self.assertTrue(origin_ok({"Host": "localhost:22007", "Origin": "http://localhost:5173"}))
        self.assertTrue(origin_ok({"Host": "127.0.0.1:22007", "Origin": "http://127.0.0.1:5173"}))
        self.assertTrue(origin_ok({"Host": "localhost:22007"}))                      # tools send no Origin
        self.assertFalse(origin_ok({"Host": "localhost:22007", "Origin": "https://evil.example"}))
        self.assertFalse(origin_ok({"Host": "evil.example:22007", "Origin": "http://evil.example"}))   # DNS rebinding
        self.assertFalse(origin_ok({"Host": "localhost:22007", "Origin": "null"}))
        self.assertFalse(origin_ok({}))


class ServerTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        write_map(self.tmp.name)
        self.sent = []                                            # what the "helper" feeds
        self.helper = await websockets.serve(self.helper_handler, "127.0.0.1", 0)
        helper_port = self.helper.sockets[0].getsockname()[1]
        self.bot = BotServer(Path(self.tmp.name), f"ws://127.0.0.1:{helper_port}/cs2_webradar",
                             port=0, plan_interval=0.02)
        await self.bot.start()
        self.addAsyncCleanup(self.bot.stop)
        self.addAsyncCleanup(self.close_helper)

    async def close_helper(self):
        self.helper.close()
        await self.helper.wait_closed()

    async def helper_handler(self, ws):
        try:
            while True:
                await ws.send(json.dumps(frame(x=100, y=500)))
                await asyncio.sleep(0.02)
        except websockets.ConnectionClosed:
            pass

    async def next_plan(self, ws, want):
        for _ in range(100):
            msg = json.loads(await asyncio.wait_for(ws.recv(), 2))
            if want(msg):
                return msg
        self.fail("no matching plan arrived")

    async def test_clicking_a_target_produces_a_path(self):
        async with websockets.connect(f"ws://127.0.0.1:{self.bot.port}/cs2_bot") as ws:
            first = await self.next_plan(ws, lambda m: m["state"] == "idle")
            self.assertEqual(first["type"], "plan")
            await ws.send(json.dumps({"type": "set_target", "x": 900, "y": 500}))
            walking = await self.next_plan(ws, lambda m: m["state"] == "walking")
            self.assertEqual(walking["path"][-1], {"x": 900.0, "y": 500.0})
            await ws.send(json.dumps({"type": "clear_target"}))
            await self.next_plan(ws, lambda m: m["state"] == "idle" and m["target"] is None)

    async def test_junk_messages_are_ignored(self):
        async with websockets.connect(f"ws://127.0.0.1:{self.bot.port}/cs2_bot") as ws:
            await self.next_plan(ws, lambda m: m["state"] == "idle")
            for junk in ["not json", "[]", '{"type": "set_target"}', '{"type": "set_target", "x": "a", "y": 1}',
                         '{"type": "rm -rf"}', '{"type": "set_target", "x": 1e999, "y": 1}']:
                await ws.send(junk)
            await self.next_plan(ws, lambda m: m["state"] == "idle" and m["target"] is None)

    async def test_pages_from_other_sites_cannot_connect(self):
        with self.assertRaises(websockets.exceptions.InvalidStatus):
            async with websockets.connect(f"ws://127.0.0.1:{self.bot.port}/cs2_bot",
                                          origin="https://evil.example"):
                pass

    async def test_only_the_bot_path_is_served(self):
        with self.assertRaises(websockets.exceptions.InvalidStatus):
            async with websockets.connect(f"ws://127.0.0.1:{self.bot.port}/other"):
                pass


if __name__ == "__main__":
    unittest.main()
