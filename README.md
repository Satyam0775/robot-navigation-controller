# Autonomous Robot Controller

> **Assignment submission** — Terafac Shortlist Task · Part 1  
> Built with Python 3.10, OpenCV, and the Sim-1 simulator.

---

## Project Structure

```
project-root/
├── sim-1/                  ← Simulator (provided separately — DO NOT modify)
└── robot-controller/
    ├── README.md
    └── src/
        ├── main.py         ← Entry point / core navigation loop
        ├── vision.py       ← OpenCV obstacle detection
        ├── planner.py      ← Decision / path-planning logic
        ├── controller.py   ← HTTP API wrappers
        ├── config.py       ← All tunable parameters
        ├── utils.py        ← Shared helpers
        └── requirements.txt
```

---

## Quick Start

### 1 · Clone and place the simulator

```bash
git clone <sim-1-repo-url> project-root/sim-1
cd project-root
```

### 2 · Start the simulator

```bash
cd sim-1
# Follow sim-1's README — typically:
python server.py
# Then open index.html in a browser (or the simulator will open automatically)
```

### 3 · Set up the robot controller

```bash
cd project-root/robot-controller

# Create and activate a virtual environment
python -m venv venv

# Windows
venv\Scripts\activate
# macOS / Linux
source venv/bin/activate

# Install dependencies
pip install -r src/requirements.txt
```

### 4 · Run the controller

```bash
# Level 1 — static obstacles, four corners
python src/main.py --level 1

# Level 2 — moving obstacles (speed 2.0)
python src/main.py --level 2 --speed 2.0

# Level 3 — sweep speeds and generate graph
python src/main.py --level 3

# Single corner (debugging)
python src/main.py --corner NE

# Enable debug frame saving
python src/main.py --level 1 --debug
```

---

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        main.py (core loop)                      │
│                                                                 │
│  set_goal() ──► for each step:                                  │
│                  capture_image()  ──► vision.analyse_frame()    │
│                                            │                    │
│                                     SceneAnalysis               │
│                                            │                    │
│                                   planner.decide()              │
│                                            │                    │
│                                    NavigationCommand            │
│                                            │                    │
│                                   controller.move_rel()         │
└─────────────────────────────────────────────────────────────────┘
```

Each module has a single responsibility:

| Module | Responsibility |
|---|---|
| `controller.py` | HTTP requests to the simulator API |
| `vision.py` | Decode image, run HSV colour segmentation |
| `planner.py` | Choose turn/move command from scene analysis |
| `config.py` | All magic numbers in one place |
| `utils.py` | Base64 decoding, logging, math helpers |

---

## Computer Vision Approach

The vision pipeline in `vision.py` works entirely on camera images — **no hardcoded obstacle positions**.

### Steps

1. **Base64 decode** — The simulator returns images as base64 strings.  
   `utils.decode_base64_image()` strips any data-URI prefix and decodes to raw bytes.

2. **OpenCV decode** — `cv2.imdecode()` converts bytes to a NumPy BGR array.

3. **BGR → HSV** — HSV colour space isolates colour regardless of brightness, making green detection robust to different lighting conditions.

4. **Green mask** — `cv2.inRange()` thresholds the HSV image between:
   - Lower: H=40, S=80, V=80
   - Upper: H=80, S=255, V=255  
   These values target the bright green cubes visible in the simulator.

5. **Morphological cleanup** — An OPEN + DILATE pass removes small noise pixels and fills gaps in detected blobs.

6. **ROI crop** — Only the **lower 60 %** of the frame is analysed; the upper portion is sky / ceiling which contains no ground-level obstacles.

7. **Region split** — The ROI is divided into **left / centre / right** vertical thirds.  
   The green-pixel ratio in each region is compared against `OBSTACLE_BLOCK_RATIO` (default 5 %).

### Why HSV and not RGB?

RGB values change significantly under different lighting. HSV separates hue (colour identity) from value (brightness), so the same physical object looks consistent across shadow and highlight areas.

---

## Navigation Logic

The planner (`planner.py`) uses a **priority-ordered reactive policy**:

```
Priority 1 — ALL regions blocked
    → Reverse + large turn (alternates left/right to avoid looping)

Priority 2 — CENTER blocked
    → Spin in place toward the less-blocked side (left ratio vs right ratio)

Priority 3 — LEFT only blocked
    → Veer right while moving forward (small turn + full step)

Priority 4 — RIGHT only blocked
    → Veer left while moving forward (small turn + full step)

Priority 5 — ALL clear
    → Move forward + apply goal-direction bias
      (turn angle clamped to ±TURN_MEDIUM to avoid over-correction)
```

### Goal-direction bias

When the path is clear, the planner computes the bearing to the goal using `atan2` and adds a proportional correction turn. This ensures the robot drifts toward the goal even without a full path planner.

### Stuck detection

If the robot receives `all-blocked` for `STUCK_THRESHOLD` consecutive steps it triggers `force_recovery()` — a larger reverse + turn to escape local minima.

---

## Tuning Parameters (`config.py`)

| Parameter | Default | Effect |
|---|---|---|
| `STEP_DISTANCE` | 1.0 m | Forward move per step |
| `TURN_SMALL` | 20° | Fine correction |
| `TURN_MEDIUM` | 45° | Standard avoidance |
| `TURN_LARGE` | 90° | Hard / recovery turn |
| `OBSTACLE_BLOCK_RATIO` | 0.05 | Sensitivity of obstacle detection |
| `MAX_STEPS` | 300 | Safety cut-off per run |
| `GOAL_REACHED_DIST` | 1.5 m | Arrival threshold |

---

## Level 3 — Speed vs Collisions Graph

Running `python src/main.py --level 3` will:

1. Iterate over `OBSTACLE_SPEEDS = [0, 1, 2, 3, 4, 5]`
2. For each speed, run all four corners and record collision counts
3. Compute the average collisions per speed setting
4. Save a `speed_vs_collisions.png` plot

---

## Dependencies

```
opencv-python >= 4.7.0
numpy         >= 1.24.0
requests      >= 2.28.0
matplotlib    >= 3.7.0   # Level 3 only
```

All packages are compatible with **Python 3.10**.

---

## Notes

- The robot is **fully autonomous** — no manual input required after launch.  
- Obstacle positions are **never hardcoded**; all avoidance is driven by live camera images.  
- If the simulator does not return position/heading in `/move_rel` responses, the goal-direction bias falls back to (0, 0) origin — adjust `GOAL_CORNERS` to match the real simulator coordinate scale.
