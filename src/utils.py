# utils.py — Shared helper utilities

import base64
import math
import logging
from typing import Optional
import numpy as np


# ── Logging setup ──────────────────────────────────────────────────────────────
def get_logger(name: str) -> logging.Logger:
    """Return a consistently formatted logger."""
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        fmt = logging.Formatter(
            "[%(asctime)s] %(levelname)s %(name)s — %(message)s",
            datefmt="%H:%M:%S",
        )
        handler.setFormatter(fmt)
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    return logger


# ── Base64 helpers ─────────────────────────────────────────────────────────────
def decode_base64_image(b64_string: str) -> Optional[bytes]:
    """
    Decode a base64-encoded image string to raw bytes.
    Strips any data-URI prefix (e.g. 'data:image/png;base64,') if present.
    Returns None on failure.
    """
    try:
        if "," in b64_string:
            b64_string = b64_string.split(",", 1)[1]
        # Fix padding
        b64_string += "=" * (-len(b64_string) % 4)
        return base64.b64decode(b64_string)
    except Exception as exc:
        get_logger("utils").error("base64 decode failed: %s", exc)
        return None


def bytes_to_numpy(raw_bytes: bytes) -> Optional[np.ndarray]:
    """Convert raw image bytes to a NumPy array (for OpenCV decoding)."""
    try:
        arr = np.frombuffer(raw_bytes, dtype=np.uint8)
        return arr
    except Exception as exc:
        get_logger("utils").error("bytes→numpy failed: %s", exc)
        return None


# ── Math / geometry helpers ────────────────────────────────────────────────────
def euclidean_distance(pos1: dict, pos2: dict) -> float:
    """Return Euclidean distance between two {x, y} dicts."""
    dx = pos1["x"] - pos2["x"]
    dy = pos1["y"] - pos2["y"]
    return math.sqrt(dx * dx + dy * dy)


def angle_to_goal(robot_pos: dict, robot_heading_deg: float, goal: dict) -> float:
    """
    Return the signed angle (degrees) the robot must turn to face the goal.
    Positive = turn right, negative = turn left.
    robot_heading_deg: current heading in world space (0 = +X axis, CCW positive).
    """
    dx = goal["x"] - robot_pos["x"]
    dy = goal["y"] - robot_pos["y"]
    desired_heading = math.degrees(math.atan2(dy, dx))
    delta = desired_heading - robot_heading_deg
    # Normalise to [-180, 180]
    while delta > 180:
        delta -= 360
    while delta < -180:
        delta += 360
    return delta


def clamp(value: float, lo: float, hi: float) -> float:
    """Clamp value to [lo, hi]."""
    return max(lo, min(hi, value))


# ── Collision tracking ────────────────────────────────────────────────────────
class CollisionTracker:
    """Simple wrapper to track collision counts across runs."""

    def __init__(self):
        self.baseline = 0
        self.per_run: list[int] = []

    def set_baseline(self, count: int):
        self.baseline = count

    def record_run(self, final_count: int):
        collisions_this_run = final_count - self.baseline
        self.per_run.append(collisions_this_run)
        self.baseline = final_count
        return collisions_this_run

    def average(self) -> float:
        if not self.per_run:
            return 0.0
        return sum(self.per_run) / len(self.per_run)

    def summary(self) -> str:
        lines = [f"  Run {i+1}: {c} collision(s)" for i, c in enumerate(self.per_run)]
        lines.append(f"  Average: {self.average():.2f}")
        return "\n".join(lines)
