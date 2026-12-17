"""Bot service: reads the helper's live feed, answers the webapp on ws://127.0.0.1:22007/cs2_bot.

The webapp sends {"type": "set_target", "x", "y"} (world units) or {"type": "clear_target"} and receives
{"type": "plan", ...} about five times a second. It listens on this machine only, and refuses pages from
other sites (a web page can open ws://localhost too).
"""
from __future__ import annotations

import asyncio
import ipaddress
import json
import logging
from http import HTTPStatus
from urllib.parse import urlsplit

import websockets
from websockets.asyncio.server import serve

from brain import Brain

log = logging.getLogger("bot")
PATH = "/cs2_bot"


def _hostname(value: str) -> str:
    try:
        return (urlsplit("//" + value).hostname or "").lower().rstrip(".")
    except ValueError:
        return ""


def origin_ok(headers) -> bool:
    """Host must be localhost or an IP (blocks DNS rebinding); a browser's Origin must be the same host."""
    host = _hostname(headers.get("Host", ""))
    if not host:
        return False
    if host != "localhost" and not host.endswith(".localhost"):
        try:
            ipaddress.ip_address(host)
        except ValueError:
            return False
    origin = headers.get("Origin")
    if not origin:
        return True
    try:
        return (urlsplit(origin).hostname or "").lower().rstrip(".") == host
    except ValueError:
        return False


class BotServer:
    def __init__(self, data_dir, helper_url, port=22007, plan_interval=0.2):
        self.brain = Brain(data_dir)
        self.helper_url = helper_url
        self.port = port
        self.plan_interval = plan_interval
        self.clients = set()
        self._server = None
        self._tasks = []

    async def start(self):
        self._server = await serve(self._handler, "127.0.0.1", self.port, process_request=self._check,
                                   max_size=4096)
        self.port = self._server.sockets[0].getsockname()[1]
        self._tasks = [asyncio.create_task(self._feed()), asyncio.create_task(self._planner())]
        log.info("bot listening on ws://127.0.0.1:%d%s, reading %s", self.port, PATH, self.helper_url)

    async def stop(self):
        for task in self._tasks:
            task.cancel()
        await asyncio.gather(*self._tasks, return_exceptions=True)
        if self._server:
            self._server.close()
            await self._server.wait_closed()

    def _check(self, connection, request):
        if request.path != PATH:
            return connection.respond(HTTPStatus.NOT_FOUND, "not found\n")
        if not origin_ok(request.headers):
            return connection.respond(HTTPStatus.FORBIDDEN, "forbidden\n")
        return None

    async def _handler(self, ws):
        self.clients.add(ws)
        try:
            await ws.send(json.dumps(self.brain.plan()))
            async for raw in ws:
                self._on_message(raw)
        finally:
            self.clients.discard(ws)

    def _on_message(self, raw):
        try:
            msg = json.loads(raw)
        except (TypeError, ValueError):
            return
        if not isinstance(msg, dict):
            return
        if msg.get("type") == "set_target":
            self.brain.set_target(msg.get("x"), msg.get("y"))
        elif msg.get("type") == "clear_target":
            self.brain.clear_target()

    async def _feed(self):
        async for ws in websockets.connect(self.helper_url):       # reconnects when the helper restarts
            try:
                async for raw in ws:
                    try:
                        msg = json.loads(raw)
                        if isinstance(msg, dict):
                            if "m_players" in msg:
                                self.brain.on_frame(msg)
                            elif msg.get("type") == "status":
                                self.brain.on_no_game()
                    except Exception:
                        log.exception("bad frame")
            except websockets.ConnectionClosed:
                continue

    async def _planner(self):
        last, last_sent, loop = None, 0.0, asyncio.get_running_loop()
        while True:
            await asyncio.sleep(self.plan_interval)
            try:
                await asyncio.to_thread(self.brain.tick)
                text = json.dumps(self.brain.plan())
            except Exception:
                log.exception("planning failed")
                continue
            if text != last or loop.time() - last_sent > 1.0:
                websockets.broadcast(self.clients, text)
                last, last_sent = text, loop.time()
