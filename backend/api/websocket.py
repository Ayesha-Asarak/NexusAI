"""WebSocket endpoints for real-time execution updates."""

import json
from uuid import UUID

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from core.logging import get_logger
from database.redis import get_redis

logger = get_logger(__name__)
router = APIRouter(tags=["WebSocket"])


class ConnectionManager:
    def __init__(self) -> None:
        self.active_connections: dict[str, list[WebSocket]] = {}

    async def connect(self, channel: str, websocket: WebSocket) -> None:
        await websocket.accept()
        if channel not in self.active_connections:
            self.active_connections[channel] = []
        self.active_connections[channel].append(websocket)

    def disconnect(self, channel: str, websocket: WebSocket) -> None:
        if channel in self.active_connections:
            self.active_connections[channel] = [
                ws for ws in self.active_connections[channel] if ws != websocket
            ]

    async def broadcast(self, channel: str, message: dict) -> None:
        if channel not in self.active_connections:
            return
        dead: list[WebSocket] = []
        for ws in self.active_connections[channel]:
            try:
                await ws.send_json(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(channel, ws)


manager = ConnectionManager()


@router.websocket("/ws/executions/{execution_id}")
async def execution_websocket(websocket: WebSocket, execution_id: str) -> None:
    channel = f"execution:{execution_id}"
    await manager.connect(channel, websocket)

    try:
        redis = await get_redis()
        pubsub = redis.pubsub()
        await pubsub.subscribe(channel)

        await websocket.send_json({
            "type": "connected",
            "execution_id": execution_id,
        })

        while True:
            try:
                data = await websocket.receive_text()
                msg = json.loads(data)
                if msg.get("type") == "ping":
                    await websocket.send_json({"type": "pong"})
            except WebSocketDisconnect:
                break

    finally:
        manager.disconnect(channel, websocket)
        logger.info("websocket_disconnected", execution_id=execution_id)


async def publish_execution_update(execution_id: UUID, update: dict) -> None:
    channel = f"execution:{execution_id}"
    redis = await get_redis()
    await redis.publish(channel, json.dumps(update, default=str))
    await manager.broadcast(channel, update)
