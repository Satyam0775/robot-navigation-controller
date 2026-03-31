import time
import requests
from typing import Optional
from config import ENDPOINTS
from utils import get_logger

log = get_logger("controller")

# 🔥 UPDATED (more stable)
_TIMEOUT             = 20
_CAPTURE_RETRIES     = 3
_CAPTURE_RETRY_DELAY = 0.8
_MOVE_SETTLE_DELAY   = 1.5


# ---------------------------
# SAFE POST (FIXED)
# ---------------------------
def _post(url: str, payload: dict) -> Optional[dict]:
    for attempt in range(1, 4):   # retry 3 times
        try:
            resp = requests.post(url, json=payload, timeout=_TIMEOUT)
            resp.raise_for_status()
            return resp.json()

        except requests.exceptions.RequestException as exc:
            log.error(
                "POST %s failed (attempt %d): %s",
                url, attempt, exc
            )
            time.sleep(1.0)

    log.error("POST failed after retries: %s", url)
    return None


# ---------------------------
# SAFE GET
# ---------------------------
def _get(url: str) -> Optional[dict]:
    for attempt in range(1, 4):
        try:
            resp = requests.get(url, timeout=_TIMEOUT)
            resp.raise_for_status()
            return resp.json()

        except requests.exceptions.RequestException as exc:
            log.error(
                "GET %s failed (attempt %d): %s",
                url, attempt, exc
            )
            time.sleep(1.0)

    log.error("GET failed after retries: %s", url)
    return None


# ---------------------------
# CAPTURE IMAGE (FIXED)
# ---------------------------
def capture_image() -> Optional[str]:
    for attempt in range(1, _CAPTURE_RETRIES + 1):
        result = _post(ENDPOINTS["capture"], {})

        if result and "image" in result:
            return result["image"]

        log.warning(
            "Capture attempt %d/%d failed",
            attempt, _CAPTURE_RETRIES
        )

        time.sleep(_CAPTURE_RETRY_DELAY)

    log.error("All capture attempts failed")
    return None


# ---------------------------
# MOVE RELATIVE (FIXED)
# ---------------------------
def move_rel(turn_deg: float, distance: float) -> Optional[dict]:
    payload = {"turn": turn_deg, "distance": distance}

    log.info("move_rel → turn=%.1f  dist=%.2f", turn_deg, distance)

    result = _post(ENDPOINTS["move_rel"], payload)

    # 🔥 important: wait longer for simulator
    time.sleep(_MOVE_SETTLE_DELAY)

    return result


# ---------------------------
# SET GOAL
# ---------------------------
def set_goal(x: float, y: float) -> Optional[dict]:
    payload = {"x": x, "z": y}
    log.info("set_goal → x=%.2f  z=%.2f", x, y)
    return _post(ENDPOINTS["goal"], payload)


# ---------------------------
# COLLISIONS
# ---------------------------
def get_collisions() -> int:
    result = _get(ENDPOINTS["collisions"])

    if not result:
        return 0

    return int(result.get("collisions", result.get("count", 0)))


# ---------------------------
# OBSTACLE SPEED
# ---------------------------
def set_obstacle_speed(speed: float) -> Optional[dict]:
    payload = {"speed": speed}
    log.info("set_obstacle_speed → %.2f", speed)
    return _post(ENDPOINTS["obstacles"], payload)