from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from typing import List, Dict
import json
import asyncio
try:
    import redis.asyncio as aioredis
    import redis
except ImportError:
    aioredis = None
    redis = None
from backend.config import settings

router = APIRouter()

class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def broadcast(self, message: str):
        for connection in list(self.active_connections):
            try:
                await connection.send_text(message)
            except Exception:
                continue

manager = ConnectionManager()

class ScanLogManager:
    def __init__(self):
        self.connections: Dict[str, List[WebSocket]] = {}

    async def connect(self, scan_id: str, websocket: WebSocket):
        await websocket.accept()
        if scan_id not in self.connections:
            self.connections[scan_id] = []
        self.connections[scan_id].append(websocket)

    def disconnect(self, scan_id: str, websocket: WebSocket):
        if scan_id in self.connections:
            if websocket in self.connections[scan_id]:
                self.connections[scan_id].remove(websocket)
            if not self.connections[scan_id]:
                del self.connections[scan_id]

    async def broadcast(self, scan_id: str, message: str):
        if scan_id in self.connections:
            for ws in list(self.connections[scan_id]):
                try:
                    await ws.send_text(message)
                except Exception:
                    self.disconnect(scan_id, ws)

log_manager = ScanLogManager()

# Global event loop tracking for thread-safe broadcast
_server_loop = None

def set_server_loop(loop):
    global _server_loop
    _server_loop = loop

def broadcast_scan_log_sync(scan_id: str, message: str):
    """
    Called synchronously from background tasks (e.g. Orchestrator)
    to broadcast live log lines to connected clients.
    Uses local event loop when available, otherwise falls back to Redis pub/sub.
    """
    global _server_loop
    delivered_locally = False
    if _server_loop and _server_loop.is_running():
        try:
            asyncio.run_coroutine_threadsafe(log_manager.broadcast(scan_id, message), _server_loop)
            delivered_locally = True
        except Exception:
            delivered_locally = False

    if delivered_locally:
        return

    # Cross-process delivery (e.g. Celery worker -> API websocket via Redis)
    try:
        import redis
        rc = redis.Redis.from_url(settings.REDIS_URL, decode_responses=True, socket_timeout=1, socket_connect_timeout=1)
        rc.publish(f"scan_logs:{scan_id}", message)
    except Exception:
        pass


def _decode_ws_token(token: str | None):
    if not token:
        return None
    try:
        from jose import jwt
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.ALGORITHM])
        return payload.get("sub")
    except Exception:
        return None


@router.websocket("/ws/progress/{scan_id}")
async def websocket_progress(websocket: WebSocket, scan_id: str, token: str = None):
    if not token:
        token = websocket.query_params.get("token")
    if not _decode_ws_token(token):
        await websocket.close(code=1008)
        return
    await manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)

@router.websocket("/ws/scans/{scan_id}/log")
async def websocket_logs(websocket: WebSocket, scan_id: str, token: str = None):
    # Verifikasi token autentikasi (mencegah unauthenticated connection membaca log)
    if not token:
        token = websocket.query_params.get("token")

    username = _decode_ws_token(token)
    if not username:
        await websocket.close(code=1008)
        return

    # Verify scan ownership before streaming any logs
    try:
        from backend.db.database import SessionLocal
        from backend.db import models
        db = SessionLocal()
        try:
            user = db.query(models.User).filter(models.User.username == username).first()
            scan = db.query(models.Scan).filter(models.Scan.id == scan_id).first()
            if not user or not scan or scan.user_id != user.id:
                await websocket.close(code=1008)
                return
            existing_logs = list(scan.logs or [])
        finally:
            db.close()
    except Exception:
        await websocket.close(code=1011)
        return

    global _server_loop
    _server_loop = asyncio.get_running_loop()
    
    await log_manager.connect(scan_id, websocket)
    
    # Send existing logs from DB on connect
    try:
        for log_line in existing_logs:
            await websocket.send_text(log_line)
    except Exception:
        pass
        
    # Also listen to Redis if available
    redis_client = None
    redis_task = None
    if aioredis is not None:
        try:
            redis_client = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
            pubsub = redis_client.pubsub()
            await pubsub.subscribe(f"scan_logs:{scan_id}")
            
            async def redis_reader():
                try:
                    async for message in pubsub.listen():
                        if message["type"] == "message":
                            try:
                                await websocket.send_text(message["data"])
                            except Exception:
                                break
                except Exception:
                    pass
            
            redis_task = asyncio.create_task(redis_reader())
        except Exception:
            redis_task = None

    try:
        while True:
            # Keep connection alive
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        log_manager.disconnect(scan_id, websocket)
        if redis_task:
            redis_task.cancel()
        if redis_client is not None:
            try:
                await redis_client.aclose()
            except Exception:
                pass
