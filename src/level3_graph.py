import time
import os
import matplotlib.pyplot as plt

from controller import (
    set_obstacle_speed,
    set_goal,
    capture_image,
    move_rel,
    get_collisions,   # ✅ FIXED (added)
)

from vision import analyse_frame
from planner import Planner
from utils import get_logger
from config import GOAL_CORNERS, RUN_CORNERS, MAX_STEPS

log = get_logger("level3")

# Speeds to test
SPEEDS_TO_TEST = [0.5, 1.0, 1.5, 2.0]


# ---------------------------
# RUN TO SINGLE CORNER
# ---------------------------
def run_to_corner(corner_name: str, planner: Planner) -> int:
    goal = GOAL_CORNERS[corner_name]

    log.info("Starting -> %s (%.1f, %.1f)", corner_name, goal["x"], goal["y"])

    set_goal(goal["x"], goal["y"])
    planner.reset()
    planner.set_goal(goal)

    start_collisions = get_collisions()

    for step in range(1, MAX_STEPS + 1):
        # ---------- SAFE IMAGE CAPTURE ----------
        try:
            img = capture_image()
        except Exception as e:
            log.error(f"Capture failed: {e}")
            time.sleep(0.5)
            continue

        if img is None:
            log.warning("Step %03d: no image", step)
            time.sleep(0.2)
            continue

        # ---------- SAFE VISION ----------
        try:
            analysis = analyse_frame(img)
        except Exception as e:
            log.error(f"Vision failed: {e}")
            continue

        if analysis is None:
            log.warning("Step %03d: vision failed", step)
            time.sleep(0.2)
            continue

        if planner.at_goal():
            log.info("Goal reached at step %d", step)
            break

        cmd = planner.decide(analysis)
        log.info("Step %03d -> %s", step, cmd)

        # ---------- SAFE MOVE ----------
        try:
            response = move_rel(cmd.turn_deg, cmd.distance)
        except Exception as e:
            log.error(f"Move failed: {e}")
            time.sleep(0.5)
            continue

        if response:
            pos = response.get("position")
            heading = response.get("heading")

            if pos or heading is not None:
                planner.update_robot_state(pos, heading)

            if planner.at_goal():
                log.info("Goal reached after move at step %d", step)
                break

        time.sleep(0.05)

    else:
        log.warning("Max steps (%d) reached without goal", MAX_STEPS)

    # ---------- SAFE COLLISION COUNT ----------
    try:
        collisions = get_collisions() - start_collisions
    except:
        collisions = 0

    log.info("Run %s done -> collisions: %d", corner_name, collisions)
    return collisions


# ---------------------------
# RUN ALL CORNERS
# ---------------------------
def run_all_corners(planner: Planner) -> float:
    results = []

    for corner in RUN_CORNERS:
        try:
            c = run_to_corner(corner, planner)
            results.append(c)
        except Exception as e:
            log.error(f"Corner {corner} failed: {e}")
            results.append(0)

        time.sleep(1.5)

    avg = sum(results) / len(results) if results else 0.0
    log.info("All corners done -> %s | average=%.2f", results, avg)
    return avg


# ---------------------------
# LEVEL 3 GRAPH
# ---------------------------
def run_level3():
    planner = Planner()

    speeds = []
    avg_collisions = []

    for speed in SPEEDS_TO_TEST:
        log.info("=" * 50)
        log.info("Testing obstacle speed: %.2f", speed)
        log.info("=" * 50)

        # ---------- SAFE SPEED SET ----------
        try:
            set_obstacle_speed(speed)
        except Exception as e:
            log.error(f"Failed to set speed: {e}")
            continue

        time.sleep(1.0)

        try:
            avg = run_all_corners(planner)
        except Exception as e:
            log.error(f"Run failed at speed {speed}: {e}")
            avg = 0

        speeds.append(speed)
        avg_collisions.append(avg)

        log.info("Speed %.2f -> Avg collisions %.2f", speed, avg)
        time.sleep(2.0)

    # ---------------------------
    # GRAPH PLOT
    # ---------------------------
    try:
        plt.figure(figsize=(9, 5))
        plt.plot(speeds, avg_collisions, marker="o", linewidth=2)

        plt.xlabel("Obstacle Speed")
        plt.ylabel("Average Collisions")
        plt.title("Obstacle Speed vs Average Collisions")
        plt.xticks(speeds)
        plt.grid(True)

        for x, y in zip(speeds, avg_collisions):
            plt.text(x, y, f"{y:.1f}", ha="center", va="bottom")

        plt.tight_layout()

        output_path = os.path.join(os.getcwd(), "level3_graph.png")
        plt.savefig(output_path, dpi=150)

        print("\n✅ Graph saved at:")
        print(output_path)

        plt.show()

    except Exception as e:
        log.error(f"Graph plotting failed: {e}")


# ---------------------------
# MAIN
# ---------------------------
if __name__ == "__main__":
    run_level3()