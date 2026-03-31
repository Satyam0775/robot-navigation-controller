import argparse
import time
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from controller import (
    capture_image,
    move_rel,
    set_goal,
    get_collisions,
)
from vision import analyse_frame
from planner import Planner
from utils import get_logger
from config import GOAL_CORNERS, RUN_CORNERS, MAX_STEPS, GOAL_REACHED_DIST

log = get_logger("main")


# ---------------------------
# RUN TO SINGLE CORNER
# ---------------------------
def run_to_corner(corner_name: str, planner: Planner):
    goal = GOAL_CORNERS[corner_name]

    log.info(
        "Starting -> %s (%.1f, %.1f)",
        corner_name,
        goal["x"],
        goal["y"]
    )

    # set goal in simulator
    set_goal(goal["x"], goal["y"])

    planner.reset()
    planner.set_goal(goal)

    start_collisions = get_collisions()

    step = 0
    while step < MAX_STEPS:
        step += 1

        # Capture image
        img = capture_image()
        if img is None:
            log.warning("Step %d: no image", step)
            time.sleep(0.2)
            continue

        # Vision
        analysis = analyse_frame(img)
        if analysis is None:
            log.warning("Step %d: vision failed", step)
            time.sleep(0.2)
            continue

        log.info("Step %03d -> %s", step, analysis)

        # Planner decision
        cmd = planner.decide(analysis)
        log.info("       -> %s", cmd)

        # Move robot
        response = move_rel(cmd.turn_deg, cmd.distance)

        # Update robot state (IMPORTANT)
        if response and "position" in response:
            planner.update_robot_state(
                response.get("position"),
                response.get("heading")
            )

            # Goal check (CRITICAL)
            if planner.goal_distance() <= GOAL_REACHED_DIST:
                log.info("Goal reached for %s", corner_name)
                break

        time.sleep(0.1)

    collisions = get_collisions() - start_collisions
    log.info("Run finished | collisions: %d", collisions)

    return collisions


# ---------------------------
# RUN FULL LEVEL
# ---------------------------
def run_level(planner: Planner):
    results = []

    for corner in RUN_CORNERS:
        c = run_to_corner(corner, planner)
        results.append(c)
        time.sleep(1.5)

    avg = sum(results) / len(results) if results else 0.0
    log.info("All runs done -> %s | average=%.2f", results, avg)


# ---------------------------
# MAIN
# ---------------------------
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--level", type=int, default=1)

    args = parser.parse_args()

    log.info("Robot Controller Level %d", args.level)

    planner = Planner()

    run_level(planner)


if __name__ == "__main__":
    main()