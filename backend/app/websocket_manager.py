import json
import logging
from typing import Dict, List, Set
from fastapi import WebSocket

logger = logging.getLogger(__name__)


class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []
        self._rooms: Dict[str, Set[WebSocket]] = {}
        self._ws_rooms: Dict[WebSocket, Set[str]] = {}

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        self._ws_rooms[websocket] = set()

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        for room in self._ws_rooms.pop(websocket, set()):
            self._rooms.get(room, set()).discard(websocket)

    def subscribe(self, websocket: WebSocket, room: str):
        if room not in self._rooms:
            self._rooms[room] = set()
        self._rooms[room].add(websocket)
        self._ws_rooms.setdefault(websocket, set()).add(room)

    def unsubscribe(self, websocket: WebSocket, room: str):
        self._rooms.get(room, set()).discard(websocket)
        self._ws_rooms.get(websocket, set()).discard(room)

    async def send_personal_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)

    async def broadcast(self, message: dict, room: str = None):
        if room:
            targets = self._rooms.get(room, set())
        else:
            targets = self.active_connections

        dead = []
        for connection in targets:
            try:
                await connection.send_json(message)
            except Exception:
                dead.append(connection)

        for conn in dead:
            self.disconnect(conn)

    async def broadcast_to_rooms(self, message: dict, rooms: List[str]):
        sent: Set[WebSocket] = set()
        for room in rooms:
            for conn in self._rooms.get(room, set()):
                if conn not in sent:
                    try:
                        await conn.send_json(message)
                        sent.add(conn)
                    except Exception:
                        self.disconnect(conn)


manager = ConnectionManager()
