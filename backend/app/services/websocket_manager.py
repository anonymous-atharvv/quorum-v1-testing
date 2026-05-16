import logging

from fastapi import WebSocket

logger = logging.getLogger(__name__)


class WebSocketManager:
    def __init__(self):
        self.connections: dict[str, list[WebSocket]] = {}

    async def connect(self, session_id: str, ws: WebSocket):
        await ws.accept()
        self.connections.setdefault(session_id, []).append(ws)

    def disconnect(self, session_id: str, ws: WebSocket):
        if session_id in self.connections:
            self.connections[session_id] = [c for c in self.connections[session_id] if c != ws]
            if not self.connections[session_id]:
                del self.connections[session_id]

    async def send_personal_message(self, message: dict, ws: WebSocket):
        try:
            await ws.send_json(message)
        except Exception:
            pass

    async def broadcast(self, session_id: str, message: dict):
        dead = []
        for ws in self.connections.get(session_id, []):
            try:
                await ws.send_json(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(session_id, ws)

    async def broadcast_json(self, session_id: str, json_str: str):
        dead = []
        for ws in self.connections.get(session_id, []):
            try:
                await ws.send_text(json_str)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(session_id, ws)


ws_manager = WebSocketManager()
