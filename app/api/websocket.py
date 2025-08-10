from fastapi import WebSocket, WebSocketDisconnect
from typing import List, Dict, Any
import json
import asyncio
from loguru import logger

class WebSocketManager:
    """Manager for WebSocket connections"""
    
    def __init__(self):
        self.active_connections: List[WebSocket] = []
    
    async def connect(self, websocket: WebSocket):
        """Accept a new WebSocket connection"""
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info(f"WebSocket connected. Total connections: {len(self.active_connections)}")
    
    def disconnect(self, websocket: WebSocket):
        """Remove a WebSocket connection"""
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        logger.info(f"WebSocket disconnected. Total connections: {len(self.active_connections)}")
    
    async def send_personal_message(self, message: Dict[str, Any], websocket: WebSocket):
        """Send a message to a specific WebSocket connection"""
        try:
            await websocket.send_text(json.dumps(message))
        except Exception as e:
            logger.error(f"Error sending personal message: {e}")
            self.disconnect(websocket)
    
    async def broadcast(self, message: Dict[str, Any]):
        """Broadcast a message to all connected WebSockets"""
        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_text(json.dumps(message))
            except Exception as e:
                logger.error(f"Error broadcasting message: {e}")
                disconnected.append(connection)
        
        # Remove disconnected connections
        for connection in disconnected:
            self.disconnect(connection)

# Global WebSocket manager instance
websocket_manager = WebSocketManager()

async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time communication"""
    await websocket_manager.connect(websocket)
    try:
        while True:
            # Wait for messages from client
            data = await websocket.receive_text()
            message = json.loads(data)
            
            # Handle different message types
            message_type = message.get("type")
            
            if message_type == "ping":
                await websocket_manager.send_personal_message({
                    "type": "pong",
                    "timestamp": asyncio.get_event_loop().time()
                }, websocket)
            
            elif message_type == "subscribe_logs":
                # Client wants to subscribe to log updates
                await websocket_manager.send_personal_message({
                    "type": "subscription_confirmed",
                    "message": "Subscribed to log updates"
                }, websocket)
            
            else:
                # Unknown message type
                await websocket_manager.send_personal_message({
                    "type": "error",
                    "message": f"Unknown message type: {message_type}"
                }, websocket)
                
    except WebSocketDisconnect:
        websocket_manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        websocket_manager.disconnect(websocket)

# Functions to broadcast different types of messages
async def broadcast_execution_status(status: Dict[str, Any]):
    """Broadcast execution status update"""
    await websocket_manager.broadcast({
        "type": "execution_status",
        "data": status
    })

async def broadcast_log_update(log_entry: Dict[str, Any]):
    """Broadcast log update"""
    await websocket_manager.broadcast({
        "type": "log_update",
        "data": log_entry
    })

async def broadcast_task_update(task_id: str, status: str, message: str):
    """Broadcast task update"""
    await websocket_manager.broadcast({
        "type": "task_update",
        "data": {
            "task_id": task_id,
            "status": status,
            "message": message,
            "timestamp": asyncio.get_event_loop().time()
        }
    })

async def broadcast_error(error: str, context: str = None):
    """Broadcast error message"""
    await websocket_manager.broadcast({
        "type": "error",
        "data": {
            "error": error,
            "context": context,
            "timestamp": asyncio.get_event_loop().time()
        }
    })
