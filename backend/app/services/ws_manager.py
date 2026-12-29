"""In-process WebSocket broadcast manager for real-time Kitchen Display System updates."""
from __future__ import annotations

import asyncio
from collections import defaultdict
from typing import Any

from fastapi import WebSocket


class KitchenWSManager:
    def __init__(self) -> None:
        self._connections: dict[str, set[WebSocket]] = defaultdict(set)

    async def connect(self, outlet_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections[outlet_id].add(websocket)

    def disconnect(self, outlet_id: str, websocket: WebSocket) -> None:
        conns = self._connections.get(outlet_id)
        if conns:
            conns.discard(websocket)
            if not conns:
                self._connections.pop(outlet_id, None)

    async def broadcast(self, outlet_id: str, event: str, data: dict[str, Any]) -> None:
        conns = list(self._connections.get(outlet_id, ()))
        if not conns:
            return
        message = {"event": event, "data": data}
        stale: list[WebSocket] = []
        for ws in conns:
            try:
                await ws.send_json(message)
            except Exception:
                stale.append(ws)
        for ws in stale:
            self.disconnect(outlet_id, ws)

    def broadcast_sync(self, outlet_id: str, event: str, data: dict[str, Any]) -> None:
        """Best-effort broadcast helper callable from synchronous FastAPI route handlers."""
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(self.broadcast(outlet_id, event, data))
        except RuntimeError:
            # No running event loop (e.g., direct sync pytest call)
            pass


ws_manager = KitchenWSManager()
