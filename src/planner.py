import math
from collections import deque
from dataclasses import dataclass, field
from typing import Optional

from vision import SceneAnalysis
from utils import get_logger
from config import (
    STEP_DISTANCE,
    TURN_SMALL,
    TURN_MEDIUM,
    TURN_LARGE,
    REVERSE_DISTANCE,
    STUCK_THRESHOLD,
    STUCK_FORCE_FWD_AFTER,
    GOAL_REACHED_DIST,
)

log = get_logger("planner")

# ---------------- TUNING ----------------
IMMEDIATE_DANGER_THRESHOLD = 0.22
SLOW_APPROACH_THRESHOLD    = 0.10
PROGRESS_MIN_DELTA         = 0.05
GOAL_ANGLE_TOLERANCE       = 10.0
MAX_CENTER_TURNS           = 4

MOVING_OBS_WINDOW     = 6
MOVING_OBS_TRIGGER    = 4
MOVING_OBS_STRONG_TURN = 70

MIN_STEPS_BEFORE_FLIP = 3


# ---------------- DATA ----------------
@dataclass
class NavigationCommand:
    turn_deg: float
    distance: float
    reason: str = ""

    def __str__(self):
        d = "FWD" if self.distance >= 0 else "REV"
        t = f"R{self.turn_deg:.0f}" if self.turn_deg >= 0 else f"L{abs(self.turn_deg):.0f}"
        return f"{t} {d} {abs(self.distance):.2f}m [{self.reason}]"


@dataclass
class PlannerState:
    goal: dict = field(default_factory=lambda: {"x": 0, "y": 0})
    robot_pos: dict = field(default_factory=lambda: {"x": 0, "y": 0})
    prev_pos: dict = field(default_factory=lambda: {"x": 0, "y": 0})
    robot_heading_deg: float = 0.0
    last_turn_dir: int = 1
    no_progress_count: int = 0
    all_blocked_count: int = 0
    steps_since_flip: int = 0


# ---------------- PLANNER ----------------
class Planner:
    def __init__(self):
        self.state = PlannerState()
        self._center_history = deque(maxlen=MOVING_OBS_WINDOW)

    def set_goal(self, goal: dict):
        self.state.goal = goal

    def reset(self):
        heading = self.state.robot_heading_deg
        self.state = PlannerState()
        self.state.robot_heading_deg = heading
        self._center_history.clear()

    def update_robot_state(self, pos: Optional[dict], heading_deg: Optional[float]):
        if pos:
            self.state.prev_pos = dict(self.state.robot_pos)
            self.state.robot_pos = pos

            dx = pos["x"] - self.state.prev_pos["x"]
            dy = pos.get("y", pos.get("z", 0)) - self.state.prev_pos.get("y", 0)
            delta = math.sqrt(dx*dx + dy*dy)

            if delta < PROGRESS_MIN_DELTA:
                self.state.no_progress_count += 1
            else:
                self.state.no_progress_count = 0

        if heading_deg is not None:
            self.state.robot_heading_deg = heading_deg

    def goal_distance(self):
        g = self.state.goal
        p = self.state.robot_pos
        return math.sqrt((g["x"] - p["x"])**2 + (g.get("y",0) - p.get("y",0))**2)

    def at_goal(self):
        return self.goal_distance() <= GOAL_REACHED_DIST


    # ---------------- MAIN LOGIC ----------------
    def decide(self, a: SceneAnalysis) -> NavigationCommand:
        L, C, R = a.left_blocked, a.center_blocked, a.right_blocked
        ccr = a.close_center_ratio

        self._center_history.append(C)
        self.state.steps_since_flip += 1

        # ---------- DANGER ----------
        if ccr > IMMEDIATE_DANGER_THRESHOLD:
            turn = self._safe_turn(TURN_LARGE)
            return NavigationCommand(turn, -REVERSE_DISTANCE, "emergency")

        # ---------- SLOW APPROACH FIX ----------
        if SLOW_APPROACH_THRESHOLD < ccr <= IMMEDIATE_DANGER_THRESHOLD and not C:
            if self.state.no_progress_count >= 2:
                turn = self._safe_turn(TURN_MEDIUM)
                return NavigationCommand(turn, STEP_DISTANCE, "slow escape")
            return NavigationCommand(0, STEP_DISTANCE * 0.3, "slow")

        # ---------- ALL BLOCKED ----------
        if L and C and R:
            turn = self._safe_turn(TURN_LARGE)
            return NavigationCommand(turn, -REVERSE_DISTANCE, "all blocked")

        # ---------- CORRIDOR FIX ----------
        if L and R:
            if self.state.no_progress_count >= 2:
                turn = self._safe_turn(TURN_LARGE)
                return NavigationCommand(turn, STEP_DISTANCE * 1.2, "corridor escape")
            return NavigationCommand(0, STEP_DISTANCE * 0.5, "corridor")

        # ---------- CENTER ----------
        if C:
            turn = self._safe_turn(TURN_MEDIUM)
            return NavigationCommand(turn, STEP_DISTANCE * 0.5, "center avoid")

        # ---------- LEFT ----------
        if L and not R:
            return NavigationCommand(TURN_SMALL, STEP_DISTANCE, "avoid left")

        # ---------- RIGHT ----------
        if R and not L:
            return NavigationCommand(-TURN_SMALL, STEP_DISTANCE, "avoid right")

        # ---------- DEFAULT ----------
        return NavigationCommand(0, STEP_DISTANCE, "forward")


    # ---------------- HELPERS ----------------
    def _safe_turn(self, magnitude):
        if self.state.steps_since_flip >= MIN_STEPS_BEFORE_FLIP:
            self.state.last_turn_dir *= -1
            self.state.steps_since_flip = 0
        return magnitude * self.state.last_turn_dir