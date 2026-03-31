# Autonomous Robot Controller

> Assignment Submission — Terafac Shortlist Task  
> Built with Python 3.10, OpenCV, and the Sim-1 Simulator

---

## Objective

Implement a fully autonomous robot that:

- Navigates toward a goal position
- Avoids obstacles using computer vision
- Minimizes collisions
- Works without any manual input after launch

---

## Task Implementation

### Level 1 — Static Obstacles

- Robot navigates toward dynamically set goal points near different corners
- Uses `/capture` API to get live camera image from simulator
- Uses OpenCV (HSV color segmentation) to detect green obstacles
- Divides image into Left / Center / Right regions
- Applies priority-based navigation logic:
  - Detect and avoid obstacles in real time
  - Move toward goal using angle calculation (`atan2`)
- Runs for four different goal positions (NE, NW, SE, SW)
- Records and computes average number of collisions per run

### Level 2 — Moving Obstacles

- Enabled moving obstacles via simulator API (`/obstacles`)
- Robot continuously adapts to dynamic environment
- Navigation improvements over Level 1:
  - Slow approach when obstacle enters close zone
  - Emergency reverse for immediate danger
  - Direction selection using left/right obstacle density ratio
  - Sliding window history to detect persistently moving obstacles
  - Stuck detection and alternating escape strategy
- Runs for four goal positions with moving obstacles active
- Records and computes average collisions per run

---

## Approach

- Used **computer vision (OpenCV)** — no hardcoded obstacle positions
- Real-time decision making based purely on live camera input
- **Dual ROI zones** in vision pipeline:
  - Far zone (bottom 35%) — detects approaching obstacles
  - Near zone (bottom 22%) — triggers emergency handling
- **Priority-based navigation system:**

```
P1 → Emergency reverse     (obstacle in close zone)
P2 → Stuck escape          (no positional progress)
P3 → All regions blocked   (reverse + alternating turn)
P4 → Moving obstacle       (strong directional escape)
P5 → Center blocked        (veer toward clearer side)
P6 → Side blocked          (veer away + move forward)
P7 → Path clear            (atan2 goal-directed movement)
```

- Goal direction calculated using `atan2(dy, dx)` with heading correction
- Anti-zigzag logic prevents rapid left-right oscillation

---

## Tech Stack

| Technology | Purpose |
|---|---|
| Python 3.10 | Core language |
| OpenCV | HSV obstacle detection |
| NumPy | Image array processing |
| Flask | Simulator HTTP API |
| WebSocket | Real-time simulator communication |
| Matplotlib | Level 3 graph generation |

---

## Project Structure

```
robot-controller/
├── sim-1/                  ← Simulator (provided, do not modify)
└── robot-controller/
    ├── README.md
    └── src/
        ├── main.py         ← Entry point and navigation loop
        ├── planner.py      ← Decision and path-planning logic
        ├── vision.py       ← OpenCV obstacle detection pipeline
        ├── controller.py   ← HTTP API wrappers
        ├── config.py       ← All tunable parameters
        ├── utils.py        ← Shared helpers and logging
        ├── level3_graph.py ← Speed vs collisions graph (Level 3)
        └── requirements.txt
```

---

## How to Run

### 1. Install Dependencies

```bash
cd robot-controller
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate

pip install -r src/requirements.txt
```

### 2. Start the Simulator

```bash
cd sim-1
python server.py
```

Then open `sim-1/index.html` in a browser. Wait until the robot appears on screen.

### 3. Run the Robot Controller

```bash
# Level 1 — static obstacles
python src/main.py --level 1

# Level 2 — moving obstacles
python src/main.py --level 2 --speed 2.0

# Level 3 — speed vs collisions graph
python src/level3_graph.py
```

---

## Deliverables

| Level | Deliverable |
|---|---|
| Level 1 | Video of robot reaching goal in 4 runs with static obstacles |
| Level 2 | Video of robot reaching goal in 4 runs with moving obstacles |
| Level 3 | Graph of obstacle speed vs average collisions (`level3_graph.png`) |
| Code | Private GitHub repository with full source and instructions |

---

## Dependencies

```
opencv-python >= 4.7.0
numpy         >= 1.24.0
requests      >= 2.28.0
flask         >= 2.3.0
websockets    >= 11.0
matplotlib    >= 3.7.0
```

---

## Notes

- Fully autonomous — no manual input required after launch
- Obstacle positions are never hardcoded
- All navigation decisions are driven by live camera images
- Goal coordinates are dynamically set near simulator corners
