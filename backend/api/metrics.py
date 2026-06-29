from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from core.websocket import manager
from services.metrics.collector import collect_snapshot

router = APIRouter()


@router.websocket("/ws")
async def metrics_ws(ws: WebSocket) -> None:
    await manager.connect(ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(ws)


@router.get("/snapshot")
async def snapshot():
    return await collect_snapshot()
