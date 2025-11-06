import os

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev")
    SOCKETIO_MESSAGE_QUEUE = os.environ.get("SOCKETIO_MESSAGE_QUEUE", None)
    CHAT_DEFAULT_ROOM = os.environ.get("CHAT_DEFAULT_ROOM", "lobby")
    MAX_ROOM_HISTORY = int(os.environ.get("MAX_ROOM_HISTORY", 50))
