from collections import defaultdict
from uuid import UUID

from fastapi import WebSocket


class WebSocketManager:
    def __init__(self) -> None:
        self._dashboard_connections: set[WebSocket] = set()
        self._machine_connections: dict[UUID, set[WebSocket]] = defaultdict(set)

    async def connect_dashboard(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self._dashboard_connections.add(websocket)

    async def connect_machine(self, machine_id: UUID, websocket: WebSocket) -> None:
        await websocket.accept()
        self._machine_connections[machine_id].add(websocket)

    def disconnect_dashboard(self, websocket: WebSocket) -> None:
        self._dashboard_connections.discard(websocket)

    def disconnect_machine(self, machine_id: UUID, websocket: WebSocket) -> None:
        self._machine_connections[machine_id].discard(websocket)

    async def broadcast_telemetry(self, machine_id: UUID, payload: dict) -> None:
        recipients = self._dashboard_connections | self._machine_connections[machine_id]
        disconnected: list[WebSocket] = []
        message = {"type": "telemetry", "data": payload}
        for websocket in recipients:
            try:
                await websocket.send_json(message)
            except Exception:
                disconnected.append(websocket)
        for websocket in disconnected:
            self.disconnect_dashboard(websocket)
            self.disconnect_machine(machine_id, websocket)


websocket_manager = WebSocketManager()
