from uuid import UUID

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.realtime.websocket_manager import websocket_manager
from app.security import decode_access_token

router = APIRouter(tags=["real-time"])


async def validate_websocket_token(websocket: WebSocket) -> bool:
    token = websocket.query_params.get("token")
    if token is None:
        await websocket.close(code=1008, reason="Missing access token")
        return False
    try:
        decode_access_token(token)
    except ValueError:
        await websocket.close(code=1008, reason="Invalid access token")
        return False
    return True


@router.websocket("/ws/dashboard")
async def dashboard_updates(websocket: WebSocket) -> None:
    if not await validate_websocket_token(websocket):
        return
    await websocket_manager.connect_dashboard(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        websocket_manager.disconnect_dashboard(websocket)


@router.websocket("/ws/machines/{machine_id}")
async def machine_updates(websocket: WebSocket, machine_id: UUID) -> None:
    if not await validate_websocket_token(websocket):
        return
    await websocket_manager.connect_machine(machine_id, websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        websocket_manager.disconnect_machine(machine_id, websocket)
