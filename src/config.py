# config.py

BASE_URL = "http://localhost:5000"

ENDPOINTS = {
    "capture":    f"{BASE_URL}/capture",
    "move_rel":   f"{BASE_URL}/move_rel",
    "goal":       f"{BASE_URL}/goal",
    "collisions": f"{BASE_URL}/collisions",
    "obstacles":  f"{BASE_URL}/obstacles",
}

GOAL_CORNERS = {
    "NE": {"x":  9.0, "y":  9.0},
    "NW": {"x": -9.0, "y":  9.0},
    "SE": {"x":  9.0, "y": -9.0},
    "SW": {"x": -9.0, "y": -9.0},
}

RUN_CORNERS = ["NE", "NW", "SE", "SW"]

STEP_DISTANCE    = 0.8
TURN_SMALL       = 15
TURN_MEDIUM      = 40
TURN_LARGE       = 80
REVERSE_DISTANCE = 0.6

MAX_STEPS             = 400
GOAL_REACHED_DIST     = 2.0   # FIXED — 4.0 caused early stop far from corner
STUCK_THRESHOLD       = 4
STUCK_FORCE_FWD_AFTER = 5

HSV_GREEN_LOWER = [40, 100, 100]
HSV_GREEN_UPPER = [80, 255, 255]

OBSTACLE_BLOCK_RATIO  = 0.25
REGION_LEFT_END       = 0.30
REGION_RIGHT_START    = 0.70

OBSTACLE_SPEEDS = [0, 1, 2, 3, 4, 5]