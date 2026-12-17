"""A* over an Area grid, then straightened into a few waypoints."""
from __future__ import annotations

import heapq
import math

from mapgrid import Area

PLAYER_RADIUS = 18.0       # world units to keep from walls where there is room
SNAP_CELLS = 8             # how far a start or goal on a wall may be moved to find floor
SQRT2 = math.sqrt(2)


def _clear_cells(area: Area) -> int:
    return max(1, math.ceil(PLAYER_RADIUS / area.cell))


def _snap(area: Area, cell):
    """The closest floor cell to `cell` within SNAP_CELLS, or None."""
    cx, cy = cell
    best, best_d = None, None
    for ny in range(max(0, cy - SNAP_CELLS), min(area.size, cy + SNAP_CELLS + 1)):
        for nx in range(max(0, cx - SNAP_CELLS), min(area.size, cx + SNAP_CELLS + 1)):
            if area.dist[ny * area.size + nx] >= 1:
                d = math.hypot(nx - cx, ny - cy)
                if d <= SNAP_CELLS and (best_d is None or d < best_d):
                    best, best_d = (nx, ny), d
    return best


def _astar(area: Area, start, goal):
    n, dist = area.size, area.dist
    clear = _clear_cells(area)
    s, g = start[1] * n + start[0], goal[1] * n + goal[0]
    best = {s: 0.0}
    came = {}
    heap = [(0.0, s)]
    done = set()
    gx, gy = goal
    while heap:
        _, i = heapq.heappop(heap)
        if i == g:
            path = [i]
            while path[-1] in came:
                path.append(came[path[-1]])
            return [(c % n, c // n) for c in reversed(path)]
        if i in done:
            continue
        done.add(i)
        cx, cy = i % n, i // n
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if not dx and not dy:
                    continue
                nx, ny = cx + dx, cy + dy
                if not (0 <= nx < n and 0 <= ny < n):
                    continue
                j = ny * n + nx
                if dist[j] < 1:
                    continue
                if dx and dy and (dist[cy * n + nx] < 1 or dist[ny * n + cx] < 1):
                    continue        # no squeezing between two wall corners
                step = SQRT2 if dx and dy else 1.0
                cost = best[i] + step + 0.75 * max(0, clear - dist[j])     # hugging walls costs extra
                if cost < best.get(j, math.inf):
                    best[j] = cost
                    came[j] = i
                    h = max(abs(nx - gx), abs(ny - gy)) + (SQRT2 - 1) * min(abs(nx - gx), abs(ny - gy))
                    heapq.heappush(heap, (cost + h, j))
    return None


def _line_clear(area: Area, a, b, need):
    """True if the straight line between two cell centres stays on floor with `need` cells to spare."""
    (ax, ay), (bx, by) = a, b
    steps = max(1, int(math.hypot(bx - ax, by - ay) * 4))
    for k in range(steps + 1):
        t = k / steps
        cx, cy = math.floor(ax + (bx - ax) * t + 0.5), math.floor(ay + (by - ay) * t + 0.5)
        if area.dist[cy * area.size + cx] < need:
            return False
    return True


def _straighten(area: Area, cells):
    need = min(_clear_cells(area), 2)
    out, i = [cells[0]], 0
    while i < len(cells) - 1:
        j = len(cells) - 1
        while j > i + 1 and not _line_clear(area, cells[i], cells[j], need):
            j -= 1
        out.append(cells[j])
        i = j
    return out


def find_path(area: Area, start, goal):
    """World points from `start` to `goal` (or the nearest floor to it), or None if there is no way."""
    a, b = area.to_cell(*start), area.to_cell(*goal)
    if a is None or b is None:
        return None
    a, b = _snap(area, a), _snap(area, b)
    if a is None or b is None:
        return None
    cells = _astar(area, a, b)
    if cells is None:
        return None
    points = [area.to_world(cx, cy) for cx, cy in _straighten(area, cells)]
    points[0] = tuple(start) if area.to_cell(*start) == a else points[0]
    if area.to_cell(*goal) == b:
        points[-1] = tuple(goal)
    return points if len(points) > 1 else [points[0], points[0]]
