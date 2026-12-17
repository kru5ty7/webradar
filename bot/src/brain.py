"""What the bot wants and how to get there. No network in here: feed it the
helper's frames, ask it for a plan."""
from __future__ import annotations

import math
import threading
from pathlib import Path

from mapgrid import CELL_PX, MapAreas
from pathfind import find_path

ARRIVED_WITHIN = 48.0     # world units from the target that count as being there


def _valid_map(name) -> bool:
    return isinstance(name, str) and name not in ("", "invalid")


def _number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


class Brain:
    def __init__(self, data_dir):
        self.data_dir = Path(data_dir)
        self._lock = threading.RLock()        # frames and clicks arrive while a route is being worked out
        self._tick_lock = threading.Lock()
        self.map_name = None
        self.maps: MapAreas | None = None
        self.me = None                        # (x, y) of the local player, if alive
        self.area = None                      # the AreaInfo they stand in
        self.target = None                    # (x, y, area name)
        self.arrived = False
        self._reset_path()

    def _reset_path(self):
        self.path = []
        self._path_key = None
        self._route_found = True

    # ── input ────────────────────────────────────────────────────────────────
    def on_no_game(self):
        with self._lock:
            self.map_name, self.maps, self.me, self.area = None, None, None, None
            self.target, self.arrived = None, False
            self._reset_path()

    def on_frame(self, frame):
        name = frame.get("m_map")
        if not _valid_map(name):
            return self.on_no_game()
        with self._lock:
            if name != self.map_name:
                self.map_name, self.maps = name, MapAreas(self.data_dir, name)
                self.target, self.arrived = None, False
                self._reset_path()
            self.me = None
            for p in frame.get("m_players") or []:
                pos = p.get("m_position") or {}
                if p.get("m_is_local") and not p.get("m_is_dead") and _number(pos.get("x")) and _number(pos.get("y")):
                    self.me = (float(pos["x"]), float(pos["y"]))
                    break
            self.area = self.maps.pick(*self.me) if self.me else None
            if self.me and self.target and (self.area is None or self.area.name != self.target[2]):
                self.target = None            # a new arena: the old click means nothing here
                self._reset_path()

    def set_target(self, x, y) -> bool:
        if not (_number(x) and _number(y)):
            return False
        with self._lock:
            if not (self.maps and self.me and self.area):
                return False
            info = self.maps.pick(x, y)
            if info is None or info.name != self.area.name:
                return False
            self.target, self.arrived = (float(x), float(y), info.name), False
            self._reset_path()
            return True

    def clear_target(self):
        with self._lock:
            self.target, self.arrived = None, False
            self._reset_path()

    # ── thinking ─────────────────────────────────────────────────────────────
    def tick(self):
        """Work out the route if the player or target moved. Slow, so call it off the main loop."""
        with self._tick_lock:
            with self._lock:
                if self.target and self.me and math.dist(self.me, self.target[:2]) <= ARRIVED_WITHIN:
                    self.target, self.arrived = None, True
                    self._reset_path()
                if not (self.target and self.me and self.area):
                    return
                q = self.area.scale * CELL_PX
                key = (self.area.name, round(self.me[0] / q), round(self.me[1] / q), self.target)
                if key == self._path_key:
                    return
                maps, info, me, target = self.maps, self.area, self.me, self.target
            path = find_path(maps.build(info), me, target[:2])
            with self._lock:
                if self.target == target:
                    self.path, self._route_found, self._path_key = path or [], path is not None, key

    def plan(self) -> dict:
        with self._lock:
            if self.map_name is None:
                state = "no_game"
            elif not self.maps.infos:
                state = "no_map"
            elif self.me is None:
                state = "no_player"
            elif self.area is None:
                state = "off_map"
            elif self.arrived:
                state = "arrived"
            elif self.target is None:
                state = "idle"
            elif self._path_key is None:
                state = "planning"
            else:
                state = "walking" if self._route_found else "no_path"
            point = lambda p: {"x": round(p[0], 1), "y": round(p[1], 1)}
            return {
                "type": "plan",
                "map": self.map_name,
                "area": self.area.name if self.area else None,
                "state": state,
                "me": point(self.me) if self.me else None,
                "target": point(self.target) if self.target else None,
                "path": [point(p) for p in self.path],
            }
