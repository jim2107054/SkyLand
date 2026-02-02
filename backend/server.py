"""
FastAPI server for the Sky Island Combat Simulation.
Handles WebSocket connections and game management.
"""
import asyncio
import json
from typing import Dict, Set, Optional
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import uvicorn

from simulation import GameSimulation
from websocket_schema import (
    MessageType, 
    create_init_message,
    create_state_update_message,
    create_action_message,
    create_game_end_message,
    create_error_message
)
from config import GAME_CONFIG


app = FastAPI(
    title="Sky Island Combat Simulation",
    description="AI vs AI 3D Combat Simulation",
    version="1.0.0"
)

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ConnectionManager:
    """Manages WebSocket connections."""
    
    def __init__(self):
        self.active_connections: Set[WebSocket] = set()
        self.simulation: Optional[GameSimulation] = None
        self.game_task: Optional[asyncio.Task] = None
    
    async def connect(self, websocket: WebSocket) -> None:
        """Accept a new WebSocket connection."""
        await websocket.accept()
        self.active_connections.add(websocket)
        
        # Initialize simulation if needed
        if self.simulation is None:
            self.simulation = GameSimulation()
            self.simulation.initialize()
            
            # Set up callbacks
            self.simulation.on_state_update = self.broadcast_state
            self.simulation.on_action = self.broadcast_action
            self.simulation.on_game_end = self.broadcast_game_end
        
        # Send initial state
        await self.send_init(websocket)
    
    def disconnect(self, websocket: WebSocket) -> None:
        """Handle WebSocket disconnection."""
        self.active_connections.discard(websocket)
    
    async def send_init(self, websocket: WebSocket) -> None:
        """Send initial game state to a client."""
        if self.simulation and self.simulation.game_state:
            message = create_init_message(
                self.simulation.get_state(),
                GAME_CONFIG
            )
            await websocket.send_json(message)
    
    async def broadcast(self, message: Dict) -> None:
        """Broadcast message to all connected clients."""
        disconnected = set()
        
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception:
                disconnected.add(connection)
        
        # Clean up disconnected clients
        self.active_connections -= disconnected
    
    async def broadcast_state(self, state) -> None:
        """Broadcast state update to all clients."""
        message = create_state_update_message(state.to_dict())
        await self.broadcast(message)
    
    async def broadcast_action(self, action, phase: str) -> None:
        """Broadcast action notification to all clients."""
        message = create_action_message(action, phase)
        await self.broadcast(message)
    
    async def broadcast_game_end(self, analysis: Dict) -> None:
        """Broadcast game end message to all clients."""
        winner = self.simulation.game_state.winner
        message = create_game_end_message(winner, analysis)
        await self.broadcast(message)
    
    async def handle_message(self, websocket: WebSocket, data: Dict) -> None:
        """Handle incoming message from client."""
        msg_type = data.get("type", "")
        
        try:
            if msg_type == MessageType.START_GAME.value:
                await self.start_game()
            
            elif msg_type == MessageType.PAUSE_GAME.value:
                if self.simulation:
                    self.simulation.pause_simulation()
            
            elif msg_type == MessageType.RESUME_GAME.value:
                if self.simulation:
                    self.simulation.resume_simulation()
            
            elif msg_type == MessageType.SET_SPEED.value:
                speed = data.get("data", {}).get("speed", 1.0)
                if self.simulation:
                    self.simulation.simulation_speed = max(0.1, min(5.0, speed))
            
            elif msg_type == MessageType.RESET_GAME.value:
                await self.reset_game()
            
            elif msg_type == MessageType.GET_STATE.value:
                if self.simulation:
                    message = create_state_update_message(
                        self.simulation.get_state()
                    )
                    await websocket.send_json(message)
            
            else:
                error = create_error_message(
                    f"Unknown message type: {msg_type}",
                    "UNKNOWN_TYPE"
                )
                await websocket.send_json(error)
        
        except Exception as e:
            error = create_error_message(str(e), "HANDLER_ERROR")
            await websocket.send_json(error)
    
    async def start_game(self) -> None:
        """Start the game simulation."""
        if self.simulation is None:
            self.simulation = GameSimulation()
            self.simulation.initialize()
            self.simulation.on_state_update = self.broadcast_state
            self.simulation.on_action = self.broadcast_action
            self.simulation.on_game_end = self.broadcast_game_end
        
        # Cancel existing game task if any
        if self.game_task and not self.game_task.done():
            self.game_task.cancel()
            try:
                await self.game_task
            except asyncio.CancelledError:
                pass
        
        # Start new game loop
        self.game_task = asyncio.create_task(
            self.simulation.run_game_loop()
        )
    
    async def reset_game(self) -> None:
        """Reset the game to initial state."""
        # Stop current game
        if self.game_task and not self.game_task.done():
            if self.simulation:
                self.simulation.stop_simulation()
            self.game_task.cancel()
            try:
                await self.game_task
            except asyncio.CancelledError:
                pass
        
        # Create new simulation
        self.simulation = GameSimulation()
        self.simulation.initialize()
        self.simulation.on_state_update = self.broadcast_state
        self.simulation.on_action = self.broadcast_action
        self.simulation.on_game_end = self.broadcast_game_end
        
        # Send new initial state to all clients
        message = create_init_message(
            self.simulation.get_state(),
            GAME_CONFIG
        )
        await self.broadcast(message)


# Global connection manager
manager = ConnectionManager()


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for game communication."""
    await manager.connect(websocket)
    
    try:
        while True:
            data = await websocket.receive_json()
            await manager.handle_message(websocket, data)
    
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        print(f"WebSocket error: {e}")
        manager.disconnect(websocket)


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "game_active": manager.simulation is not None}


@app.get("/state")
async def get_state():
    """Get current game state via HTTP."""
    if manager.simulation:
        return manager.simulation.get_state()
    return {"error": "No active game"}


# Serve frontend static files
import os
from pathlib import Path

# Get the frontend directory path
backend_dir = Path(__file__).parent
frontend_dir = backend_dir.parent / "frontend"

if frontend_dir.exists():
    # Mount the entire frontend directory at root for static files
    app.mount("/js", StaticFiles(directory=str(frontend_dir / "js")), name="js")
    
    @app.get("/")
    async def serve_frontend():
        """Serve the frontend HTML."""
        return FileResponse(str(frontend_dir / "index.html"))


if __name__ == "__main__":
    uvicorn.run(
        "server:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
