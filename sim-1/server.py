from flask import Flask, request, jsonify
import json
import asyncio
import websockets
import threading

app = Flask(__name__)

latest_frame = None
frame_event  = threading.Event()
frame_lock   = threading.Lock()

robot_state = {
    "x":          0.0,
    "y":          0.0,
    "z":          0.0,
    "heading":    0.0,
    "collisions": 0,
}

clients      = set()
clients_lock = threading.Lock()
ws_loop      = None


# ── WebSocket handler ──────────────────────────────────────────────────────────
async def ws_handler(websocket):
    global latest_frame

    with clients_lock:
        clients.add(websocket)
    print("✅ Client connected via WebSocket")

    try:
        async for raw in websocket:
            try:
                data = json.loads(raw)
                msg_type = data.get("type") or data.get("command", "")

                if msg_type in ("frame", "capture_image_response"):
                    image = data.get("image")
                    if image:
                        with frame_lock:
                            latest_frame = image
                        frame_event.set()

                elif msg_type in ("state", "robot_state", "move_response"):
                    for key in ("x", "y", "z", "heading"):
                        if key in data:
                            robot_state[key] = data[key]

                    if "z" in data and "y" not in data:
                        robot_state["y"] = data["z"]

                elif msg_type == "collision":
                    if data.get("collision"):
                        robot_state["collisions"] += 1

            except json.JSONDecodeError:
                print("⚠ Invalid JSON received")

    except Exception as e:
        print(f"⚠ WebSocket error: {e}")

    finally:
        print("⚠ Client disconnected")
        with clients_lock:
            clients.discard(websocket)


# ── SAFE SEND (FIXED) ─────────────────────────────────────────────────────────
async def send_ws(message: str):
    with clients_lock:
        targets = set(clients)

    if not targets:
        print("⚠ No clients connected — skipping send")
        return

    alive_clients = set()

    for client in targets:
        try:
            await client.send(message)
            alive_clients.add(client)
        except Exception as e:
            print(f"⚠ Removing dead client: {e}")

    with clients_lock:
        clients.clear()
        clients.update(alive_clients)


# ── SAFE DISPATCH (FIXED) ─────────────────────────────────────────────────────
def dispatch(coro):
    try:
        if ws_loop is None:
            print("⚠ WebSocket loop not running")
            return None

        future = asyncio.run_coroutine_threadsafe(coro, ws_loop)
        return future.result(timeout=10)

    except Exception as e:
        print(f"⚠ Dispatch failed: {e}")
        return None


def has_clients() -> bool:
    with clients_lock:
        return bool(clients)


# ── Background WebSocket server ───────────────────────────────────────────────
def _run_ws():
    global ws_loop
    ws_loop = asyncio.new_event_loop()
    asyncio.set_event_loop(ws_loop)

    async def _serve():
        async with websockets.serve(ws_handler, "localhost", 8080):
            print("🚀 WebSocket server started on ws://localhost:8080")
            await asyncio.Future()

    ws_loop.run_until_complete(_serve())


threading.Thread(target=_run_ws, daemon=True).start()


# ── /goal ──────────────────────────────────────────────────────────────────────
@app.route("/goal", methods=["POST"])
def set_goal():
    data = request.json or {}
    x = data.get("x")
    z = data.get("z") or data.get("y")

    if x is None or z is None:
        return jsonify({"error": "provide x and z"}), 400

    if not has_clients():
        return jsonify({"error": "no simulator connected"}), 503

    dispatch(send_ws(json.dumps({"command": "set_goal", "x": x, "z": z})))
    return jsonify({"status": "ok"})


# ── /capture ───────────────────────────────────────────────────────────────────
@app.route("/capture", methods=["POST"])
def capture():
    global latest_frame

    if not has_clients():
        return jsonify({"error": "no simulator connected"}), 503

    with frame_lock:
        latest_frame = None
    frame_event.clear()

    dispatch(send_ws(json.dumps({"command": "capture_image"})))

    if not frame_event.wait(timeout=6.0):
        return jsonify({"error": "frame timeout"}), 504

    with frame_lock:
        image = latest_frame

    if not image:
        return jsonify({"error": "empty frame"}), 500

    return jsonify({"image": image})


# ── /move_rel ──────────────────────────────────────────────────────────────────
@app.route("/move_rel", methods=["POST"])
def move_rel():
    data = request.json or {}

    if not has_clients():
        return jsonify({"error": "no simulator connected"}), 503

    dispatch(send_ws(json.dumps({
        "command":  "move_relative",
        "turn":     data.get("turn", 0),
        "distance": data.get("distance", 0),
    })))

    return jsonify({
        "status": "ok",
        "position": {
            "x": robot_state["x"],
            "y": robot_state.get("y", robot_state.get("z", 0.0)),
        },
        "heading": robot_state["heading"],
    })


# ── /collisions ────────────────────────────────────────────────────────────────
@app.route("/collisions", methods=["GET"])
def collisions():
    return jsonify({
        "collisions": robot_state["collisions"],
        "count": robot_state["collisions"]
    })


# ── /obstacles ─────────────────────────────────────────────────────────────────
@app.route("/obstacles", methods=["POST"])
def obstacles():
    data = request.json or {}

    if not has_clients():
        return jsonify({"error": "no simulator connected"}), 503

    dispatch(send_ws(json.dumps({
        "command": "obstacle_speed",
        "speed": data.get("speed", 1.0),
    })))

    return jsonify({"status": "ok"})


# ── Run ────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app.run(port=5000, debug=False)