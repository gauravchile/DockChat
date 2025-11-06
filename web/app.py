from flask import Flask, render_template, request
from flask_socketio import SocketIO, join_room, leave_room, emit
import os, json, redis
from config import Config

# --------------------------
# Flask setup
# --------------------------
app = Flask(__name__)
app.config.from_object(Config)

socketio = SocketIO(
    app,
    cors_allowed_origins="*",
    message_queue=app.config["SOCKETIO_MESSAGE_QUEUE"],
    async_mode="eventlet",
)

# --------------------------
# Redis setup
# --------------------------
r = redis.Redis.from_url(
    os.environ.get("SOCKETIO_MESSAGE_QUEUE", "redis://redis:6379/1"),
    decode_responses=True,
)

ROOMS_KEY = "dockchat:rooms"
USERS_KEY = "dockchat:room_users"

# --------------------------
# Helper functions
# --------------------------
def _get_rooms():
    """Return all public rooms"""
    rooms_raw = r.hgetall(ROOMS_KEY)
    return [
        {"name": name, "public": rooms_raw[name] == "public"}
        for name in rooms_raw
        if rooms_raw[name] == "public"
    ]

def _save_room(name, public=True):
    r.hset(ROOMS_KEY, name, "public" if public else "private")

def _get_users(room):
    users = r.smembers(f"{USERS_KEY}:{room}")
    return sorted(list(users))

def _add_user(room, username):
    r.sadd(f"{USERS_KEY}:{room}", username)

def _remove_user(room, username):
    r.srem(f"{USERS_KEY}:{room}", username)

def _broadcast_rooms():
    """Notify all clients about current public rooms"""
    rooms = _get_rooms()
    socketio.emit("room_list", rooms)

def _broadcast_users(room):
    """Notify room about current active users"""
    users = _get_users(room)
    socketio.emit("user_list", {"room": room, "users": users}, room=room)

def _history_key(room: str) -> str:
    return f"dockchat:room:{room}:history"

def _add_history(room: str, payload: dict, max_len: int):
    key = _history_key(room)
    r.rpush(key, json.dumps(payload))
    r.ltrim(key, -max_len, -1)

def _get_history(room: str, limit: int):
    key = _history_key(room)
    items = r.lrange(key, -limit, -1)
    return [json.loads(x) for x in items]

# --------------------------
# Healthcheck
# --------------------------
@app.get("/healthz")
def healthz():
    return {"status": "ok"}, 200

# --------------------------
# Routes
# --------------------------
@app.get("/")
def index():
    return render_template("index.html")

# --------------------------
# Socket.IO Events
# --------------------------
@socketio.on("connect")
def on_connect(auth):
    emit("system", {"message": f"Connected: {request.sid}"})
    _broadcast_rooms()

@socketio.on("create_room")
def on_create_room(data):
    name = data.get("name")
    public = data.get("public", True)
    if not name:
        return
    _save_room(name, public)
    emit("system", {"message": f"Room '{name}' created", "public": public})
    if public:
        _broadcast_rooms()

@socketio.on("join")
def on_join(data):
    username = data.get("username", "anon")
    room = data.get("room", app.config["CHAT_DEFAULT_ROOM"])
    join_room(room)
    _add_user(room, username)
    emit("system", {"message": f"{username} joined {room}"}, room=room)
    _broadcast_users(room)
    emit("history", _get_history(room, app.config["MAX_ROOM_HISTORY"]))

@socketio.on("leave")
def on_leave(data):
    username = data.get("username", "anon")
    room = data.get("room", app.config["CHAT_DEFAULT_ROOM"])
    leave_room(room)
    _remove_user(room, username)
    emit("system", {"message": f"{username} left {room}"}, room=room)
    _broadcast_users(room)

@socketio.on("message")
def on_message(data):
    username = data.get("username", "anon")
    room = data.get("room", app.config["CHAT_DEFAULT_ROOM"])
    text = data.get("text", "")
    payload = {"username": username, "text": text}
    _add_history(room, payload, app.config["MAX_ROOM_HISTORY"])
    emit("message", payload, room=room)

@socketio.on("typing")
def on_typing(data):
    username = data.get("username", "anon")
    room = data.get("room", app.config["CHAT_DEFAULT_ROOM"])
    emit("typing", {"username": username}, room=room, include_self=False)

@socketio.on("get_rooms")
def on_get_rooms():
    emit("room_list", _get_rooms())

@socketio.on("get_users")
def on_get_users(data):
    room = data.get("room")
    if room:
        emit("user_list", {"room": room, "users": _get_users(room)})

# --------------------------
# Run (for dev mode)
# --------------------------
if __name__ == "__main__":
    socketio.run(app, host="0.0.0.0", port=8000)

