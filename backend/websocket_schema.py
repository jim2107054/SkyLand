"""
WebSocket message schemas for the Sky Island Combat Simulation.
Defines all message types between backend and frontend.
"""
from enum import Enum
from typing import Dict, Any, Optional, List
from pydantic import BaseModel


class MessageType(str, Enum):
    """Types of WebSocket messages."""
    # Server -> Client
    INIT = "init"
    STATE_UPDATE = "state_update"
    ACTION_START = "action_start"
    ACTION_END = "action_end"
    GAME_END = "game_end"
    ERROR = "error"
    
    # Client -> Server
    START_GAME = "start_game"
    PAUSE_GAME = "pause_game"
    RESUME_GAME = "resume_game"
    SET_SPEED = "set_speed"
    RESET_GAME = "reset_game"
    GET_STATE = "get_state"


class Vector3Schema(BaseModel):
    """3D vector schema."""
    x: float
    y: float
    z: float


class UnitSchema(BaseModel):
    """Unit state schema."""
    id: str
    unitType: str
    position: Vector3Schema
    velocity: Vector3Schema
    rotation: float
    health: float
    maxHealth: float
    energy: float
    maxEnergy: float
    score: float
    attackCooldown: float
    isInCover: bool
    isAlive: bool
    isVisibleToEnemy: bool
    lastAction: Optional[str] = None


class ObjectSchema(BaseModel):
    """Environment object schema."""
    id: str
    objectType: str
    position: Vector3Schema
    rotation: float
    scale: Vector3Schema
    blocksMovement: bool
    blocksVision: bool
    provideCover: float
    doorState: Optional[str] = None
    doorProgress: Optional[float] = None
    health: Optional[float] = None


class BirdSchema(BaseModel):
    """Bird entity schema."""
    id: str
    position: Vector3Schema
    velocity: Vector3Schema
    isFlying: bool
    isScattered: bool


class ActionSchema(BaseModel):
    """Action schema for messages."""
    actionType: str
    unitId: str
    targetPosition: Optional[Vector3Schema] = None
    targetId: Optional[str] = None
    duration: float
    energyCost: float


class GameStateSchema(BaseModel):
    """Complete game state schema."""
    turn: int
    currentUnit: str
    phase: str
    units: Dict[str, UnitSchema]
    objects: Dict[str, ObjectSchema]
    birds: List[BirdSchema]
    timeOfDay: float
    windDirection: Vector3Schema
    windStrength: float
    winner: Optional[str] = None
    scoreHistory: Dict[str, List[float]]


class InitMessage(BaseModel):
    """Initial game state message."""
    type: str = MessageType.INIT
    state: GameStateSchema
    config: Dict[str, Any]


class StateUpdateMessage(BaseModel):
    """State update message."""
    type: str = MessageType.STATE_UPDATE
    state: GameStateSchema


class ActionMessage(BaseModel):
    """Action notification message."""
    type: str
    action: ActionSchema
    phase: str  # "start" or "end"


class GameEndMessage(BaseModel):
    """Game end message with analysis."""
    type: str = MessageType.GAME_END
    winner: str
    analysis: Dict[str, Any]


class ErrorMessage(BaseModel):
    """Error message."""
    type: str = MessageType.ERROR
    message: str
    code: Optional[str] = None


class ClientMessage(BaseModel):
    """Message from client to server."""
    type: MessageType
    data: Optional[Dict[str, Any]] = None


def create_init_message(state: Dict, config: Dict) -> Dict:
    """Create initialization message."""
    return {
        "type": MessageType.INIT.value,
        "state": state,
        "config": {
            "worldSize": list(config.WORLD_SIZE),
            "maxTurns": config.MAX_TURNS,
            "turnDuration": config.TURN_DURATION,
            "attackRange": config.BASE_ATTACK_RANGE,
            "meleeRange": config.MELEE_RANGE,
            "visionRange": config.MAX_VISION_RANGE
        }
    }


def create_state_update_message(state: Dict) -> Dict:
    """Create state update message."""
    return {
        "type": MessageType.STATE_UPDATE.value,
        "state": state
    }


def create_action_message(action: Any, phase: str) -> Dict:
    """Create action notification message."""
    return {
        "type": MessageType.ACTION_START.value if phase == "start" else MessageType.ACTION_END.value,
        "action": action.to_dict(),
        "phase": phase
    }


def create_game_end_message(winner: str, analysis: Dict) -> Dict:
    """Create game end message."""
    return {
        "type": MessageType.GAME_END.value,
        "winner": winner,
        "analysis": analysis
    }


def create_error_message(message: str, code: str = None) -> Dict:
    """Create error message."""
    return {
        "type": MessageType.ERROR.value,
        "message": message,
        "code": code
    }
