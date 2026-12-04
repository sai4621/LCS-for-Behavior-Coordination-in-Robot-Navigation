"""Random start/goal pairs that the robot can actually drive between.

The free space is a grid over the arena. A cell is passable if the robot fits
there without touching a box or wall, and a start/goal pair is only used if
both ends are in the same connected region of the grid. path_length gives the
driving distance through the maze, which the supervisor uses for timeouts, and
PathDistance gives the same distance from anywhere to one goal for the reward.
place_blocks scatters the maze's loose blocks for a new layout each episode.
"""
from collections import deque
import heapq
from dataclasses import dataclass
import math
import random

ROBOT_RADIUS = 0.11
CLEARANCE = 0.30
RESOLUTION = 0.05
MIN_DISTANCE = 2.0
BLOCK_GAP = 0.5


@dataclass
class Box:
    x: float
    y: float
    yaw: float
    size_x: float
    size_y: float

    def contains(self, point, margin=0.0):
        dx, dy = point[0] - self.x, point[1] - self.y
        c, s = math.cos(self.yaw), math.sin(self.yaw)
        local_x = c * dx + s * dy
        local_y = -s * dx + c * dy
        return abs(local_x) <= self.size_x / 2 + margin and abs(local_y) <= self.size_y / 2 + margin


class FreeSpace:

    def __init__(self, arena_size, boxes, arena_center=(0.0, 0.0), resolution=RESOLUTION, robot_radius=ROBOT_RADIUS):
        if arena_size[0] <= 0 or arena_size[1] <= 0:
            raise ValueError("arena size must be positive")
        self.arena_size = arena_size
        self.arena_center = arena_center
        self.boxes = list(boxes)
        self.resolution = resolution
        self.robot_radius = robot_radius
        self.cols = int(arena_size[0] / resolution)
        self.rows = int(arena_size[1] / resolution)
        self.passable = {(i, j) for i in range(self.cols) for j in range(self.rows)
                         if self.is_clear(self.point(i, j), robot_radius)}
        self.region = self._label_regions()

    def point(self, i, j):
        x0 = self.arena_center[0] - self.arena_size[0] / 2
        y0 = self.arena_center[1] - self.arena_size[1] / 2
        return (x0 + (i + 0.5) * self.resolution, y0 + (j + 0.5) * self.resolution)

    def cell(self, point):
        x0 = self.arena_center[0] - self.arena_size[0] / 2
        y0 = self.arena_center[1] - self.arena_size[1] / 2
        return (int((point[0] - x0) / self.resolution), int((point[1] - y0) / self.resolution))

    def is_clear(self, point, margin):
        half_x, half_y = self.arena_size[0] / 2, self.arena_size[1] / 2
        if abs(point[0] - self.arena_center[0]) > half_x - margin:
            return False
        if abs(point[1] - self.arena_center[1]) > half_y - margin:
            return False
        return not any(box.contains(point, margin) for box in self.boxes)

    def _label_regions(self):
        region = {}
        label = 0
        for start in self.passable:
            if start in region:
                continue
            region[start] = label
            queue = deque([start])
            while queue:
                i, j = queue.popleft()
                for neighbor in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                    if neighbor in self.passable and neighbor not in region:
                        region[neighbor] = label
                        queue.append(neighbor)
            label += 1
        return region

    def connected(self, a, b):
        region_a = self.region.get(self.cell(a))
        return region_a is not None and region_a == self.region.get(self.cell(b))

    def neighbors(self, cell):
        """Passable 8-connected neighbors and the step to each. Diagonals can't cut a corner."""
        i, j = cell
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                neighbor = (i + di, j + dj)
                if neighbor == cell or neighbor not in self.passable:
                    continue
                if di and dj:
                    if (i + di, j) not in self.passable or (i, j + dj) not in self.passable:
                        continue
                    yield neighbor, math.sqrt(2) * self.resolution
                else:
                    yield neighbor, self.resolution

    def nearest_passable(self, point, max_cells=3):
        """Closest passable cell within max_cells, for points right up against a wall."""
        i, j = self.cell(point)
        if (i, j) in self.passable:
            return (i, j)
        nearby = [(i + di, j + dj) for di in range(-max_cells, max_cells + 1)
                  for dj in range(-max_cells, max_cells + 1) if (i + di, j + dj) in self.passable]
        if not nearby:
            return None
        return min(nearby, key=lambda c: math.dist(point, self.point(*c)))

    def path_length(self, a, b):
        """Shortest driving distance (m) between two points, or None if there's no path."""
        start, goal = self.cell(a), self.cell(b)
        if start not in self.passable or goal not in self.passable:
            return None
        best = {start: 0.0}
        queue = [(0.0, start)]
        while queue:
            cost, cell = heapq.heappop(queue)
            if cell == goal:
                return cost
            if cost > best[cell]:
                continue
            for neighbor, step in self.neighbors(cell):
                if cost + step < best.get(neighbor, math.inf):
                    best[neighbor] = cost + step
                    heapq.heappush(queue, (cost + step, neighbor))
        return None

    def distance_field(self, goal):
        """Shortest driving distance from every reachable cell to the goal."""
        start = self.nearest_passable(goal)
        if start is None:
            return {}
        best = {start: 0.0}
        queue = [(0.0, start)]
        while queue:
            cost, cell = heapq.heappop(queue)
            if cost > best[cell]:
                continue
            for neighbor, step in self.neighbors(cell):
                if cost + step < best.get(neighbor, math.inf):
                    best[neighbor] = cost + step
                    heapq.heappush(queue, (cost + step, neighbor))
        return best

    def to_message(self):
        return {"arena_size": list(self.arena_size), "arena_center": list(self.arena_center),
                "boxes": [[b.x, b.y, b.yaw, b.size_x, b.size_y] for b in self.boxes]}

    @classmethod
    def from_message(cls, message):
        return cls(tuple(message["arena_size"]), [Box(*box) for box in message["boxes"]],
                   tuple(message.get("arena_center", (0.0, 0.0))))


class PathDistance:
    """Distance to the goal along the shortest path through the maze.

    The field is filled once per goal. A lookup takes the best nearby cell plus
    the straight bit from the robot to that cell, so the value changes smoothly
    instead of in 5 cm steps.
    """

    def __init__(self, space, goal):
        self.space = space
        self.goal = tuple(goal)
        self.field = space.distance_field(goal)

    def __call__(self, point):
        i, j = self.space.cell(point)
        for radius in (1, 2, 3):
            options = [self.field[(i + di, j + dj)] + math.dist(point, self.space.point(i + di, j + dj))
                       for di in range(-radius, radius + 1) for dj in range(-radius, radius + 1)
                       if (i + di, j + dj) in self.field]
            if options:
                return min(options)
        return None


def place_blocks(sizes, walls, arena_size, arena_center=(0.0, 0.0), rng=None, gap=BLOCK_GAP, max_tries=1000):
    """Random poses for blocks of the given (size_x, size_y), at least gap from the arena edge, the walls
    and each other, so the robot can always drive around a block and never gets squeezed next to one.
    The largest blocks are placed first (they need the most room) and the poses come back in the order given."""
    rng = rng or random.Random()
    placed = []
    order = sorted(range(len(sizes)), key=lambda i: -math.hypot(*sizes[i]))  # stable: equal sizes keep their order
    for size_x, size_y in (sizes[i] for i in order):
        margin = math.hypot(size_x, size_y) / 2 + gap
        half_x, half_y = arena_size[0] / 2 - margin, arena_size[1] / 2 - margin
        if half_x <= 0 or half_y <= 0:
            raise ValueError("arena too small for the blocks")
        for _ in range(max_tries):
            point = (rng.uniform(arena_center[0] - half_x, arena_center[0] + half_x),
                     rng.uniform(arena_center[1] - half_y, arena_center[1] + half_y))
            if not any(box.contains(point, margin) for box in walls + placed):
                placed.append(Box(round(point[0], 3), round(point[1], 3), round(rng.uniform(-math.pi, math.pi), 3),
                                  size_x, size_y))
                break
        else:
            raise RuntimeError(f"no room for a {size_x}x{size_y} m block")
    poses = [None] * len(sizes)
    for i, box in zip(order, placed):
        poses[i] = box
    return poses


class StartGoalSampler:
    """Same seed gives the same sequence of pairs, so every controller sees the same episodes."""

    def __init__(self, space, seed=0, min_distance=MIN_DISTANCE, clearance=CLEARANCE, max_tries=10000):
        self.rng = random.Random(seed)
        self.min_distance = min_distance
        self.clearance = clearance
        self.max_tries = max_tries
        self.use_space(space)

    def use_space(self, space):
        """Sample from a new layout, carrying on with the same random sequence."""
        candidates = sorted(space.point(i, j) for i, j in space.passable
                            if space.is_clear(space.point(i, j), self.clearance))
        if len(candidates) < 2:
            raise ValueError("not enough open space to place a start and goal")
        self.space, self.candidates = space, candidates

    def sample(self):
        for _ in range(self.max_tries):
            start = self.rng.choice(self.candidates)
            goal = self.rng.choice(self.candidates)
            if math.dist(start, goal) < self.min_distance or not self.space.connected(start, goal):
                continue
            yaw = self.rng.uniform(-math.pi, math.pi)
            return {
                "start": [round(start[0], 3), round(start[1], 3)],
                "yaw": round(yaw, 3),
                "goal": [round(goal[0], 3), round(goal[1], 3)],
                "path_length": round(self.space.path_length(start, goal), 3),
            }
        raise RuntimeError(f"no reachable start/goal pair at least {self.min_distance} m apart")
