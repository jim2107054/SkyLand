"""
Data models for the Sky Island Combat Simulation.
"""
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional, Dict, Any, Tuple
import math
import json


class UnitType(str, Enum):
    STRATEGIC = "S"  # Unit S - Strategic AI
    INSTINCT = "I"   # Unit I - Instinct AI


class ActionType(str, Enum):
    MOVE = "move"
    ATTACK = "attack"
    MELEE = "melee"
    TAKE_COVER = "take_cover"
    WAIT = "wait"
    OPEN_DOOR = "open_door"
    CLOSE_DOOR = "close_door"


class ObjectType(str, Enum):
    WALL = "wall"
    DOOR = "door"
    WINDOW = "window"
    TREE = "tree"
    ROCK = "rock"
    CRATE = "crate"


class DoorState(str, Enum):
    CLOSED = "closed"
    OPENING = "opening"
    OPEN = "open"
    CLOSING = "closing"


@dataclass
class Vector3:
    """3D vector for positions and directions."""
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    
    def __add__(self, other: 'Vector3') -> 'Vector3':
        return Vector3(self.x + other.x, self.y + other.y, self.z + other.z)
    
    def __sub__(self, other: 'Vector3') -> 'Vector3':
        return Vector3(self.x - other.x, self.y - other.y, self.z - other.z)
    
    def __mul__(self, scalar: float) -> 'Vector3':
        return Vector3(self.x * scalar, self.y * scalar, self.z * scalar)
    
    def magnitude(self) -> float:
        return math.sqrt(self.x**2 + self.y**2 + self.z**2)
    
    def normalized(self) -> 'Vector3':
        mag = self.magnitude()
        if mag == 0:
            return Vector3(0, 0, 0)
        return Vector3(self.x / mag, self.y / mag, self.z / mag)
    
    def distance_to(self, other: 'Vector3') -> float:
        return (self - other).magnitude()
    
    def dot(self, other: 'Vector3') -> float:
        return self.x * other.x + self.y * other.y + self.z * other.z
    
    def to_dict(self) -> Dict[str, float]:
        return {"x": self.x, "y": self.y, "z": self.z}
    
    @staticmethod
    def from_dict(data: Dict[str, float]) -> 'Vector3':
        return Vector3(data.get("x", 0), data.get("y", 0), data.get("z", 0))


@dataclass
class Unit:
    """Combat research unit."""
    id: str
    unit_type: UnitType
    position: Vector3
    velocity: Vector3 = field(default_factory=lambda: Vector3(0, 0, 0))
    rotation: float = 0.0  # y-axis rotation in radians
    
    health: float = 100.0
    max_health: float = 100.0
    energy: float = 100.0
    max_energy: float = 100.0
    
    score: float = 0.0
    
    attack_cooldown: float = 0.0
    is_in_cover: bool = False
    cover_turns: int = 0
    
    is_alive: bool = True
    is_visible_to_enemy: bool = True
    
    last_action: Optional[ActionType] = None
    last_known_enemy_position: Optional[Vector3] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "unitType": self.unit_type.value,
            "position": self.position.to_dict(),
            "velocity": self.velocity.to_dict(),
            "rotation": self.rotation,
            "health": self.health,
            "maxHealth": self.max_health,
            "energy": self.energy,
            "maxEnergy": self.max_energy,
            "score": self.score,
            "attackCooldown": self.attack_cooldown,
            "isInCover": self.is_in_cover,
            "isAlive": self.is_alive,
            "isVisibleToEnemy": self.is_visible_to_enemy,
            "lastAction": self.last_action.value if self.last_action else None
        }


@dataclass
class EnvironmentObject:
    """Static or interactive environment object."""
    id: str
    object_type: ObjectType
    position: Vector3
    rotation: float = 0.0
    scale: Vector3 = field(default_factory=lambda: Vector3(1, 1, 1))
    
    # Properties
    blocks_movement: bool = True
    blocks_vision: bool = True
    blocks_sound: bool = False
    provides_cover: float = 0.0  # 0-1, amount of cover provided
    
    # For doors
    door_state: DoorState = DoorState.CLOSED
    door_progress: float = 0.0  # 0-1, how open the door is
    
    # For destructibles
    is_destructible: bool = False
    health: float = 100.0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "objectType": self.object_type.value,
            "position": self.position.to_dict(),
            "rotation": self.rotation,
            "scale": self.scale.to_dict(),
            "blocksMovement": self.blocks_movement,
            "blocksVision": self.blocks_vision,
            "provideCover": self.provides_cover,
            "doorState": self.door_state.value if self.object_type == ObjectType.DOOR else None,
            "doorProgress": self.door_progress if self.object_type == ObjectType.DOOR else None,
            "health": self.health if self.is_destructible else None
        }


@dataclass
class Bird:
    """Ambient bird entity."""
    id: str
    position: Vector3
    velocity: Vector3 = field(default_factory=lambda: Vector3(0, 0, 0))
    target_position: Optional[Vector3] = None
    is_flying: bool = True
    is_scattered: bool = False
    scatter_timer: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "position": self.position.to_dict(),
            "velocity": self.velocity.to_dict(),
            "isFlying": self.is_flying,
            "isScattered": self.is_scattered
        }


@dataclass
class Action:
    """An action taken by a unit."""
    action_type: ActionType
    unit_id: str
    target_position: Optional[Vector3] = None
    target_id: Optional[str] = None
    duration: float = 1.0
    energy_cost: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        result = {
            "actionType": self.action_type.value,
            "unitId": self.unit_id,
            "duration": self.duration,
            "energyCost": self.energy_cost
        }
        if self.target_position:
            result["targetPosition"] = self.target_position.to_dict()
        if self.target_id:
            result["targetId"] = self.target_id
        return result


@dataclass
class GameState:
    """Complete game state."""
    turn: int = 0
    current_unit: UnitType = UnitType.STRATEGIC
    phase: str = "intro"  # intro, playing, ended
    
    units: Dict[str, Unit] = field(default_factory=dict)
    objects: Dict[str, EnvironmentObject] = field(default_factory=dict)
    birds: List[Bird] = field(default_factory=list)
    
    time_of_day: float = 0.5  # 0-1, 0.5 = noon
    wind_direction: Vector3 = field(default_factory=lambda: Vector3(1, 0, 0))
    wind_strength: float = 0.3
    
    winner: Optional[str] = None
    score_history: Dict[str, List[float]] = field(default_factory=dict)
    action_history: List[Action] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "turn": self.turn,
            "currentUnit": self.current_unit.value,
            "phase": self.phase,
            "units": {k: v.to_dict() for k, v in self.units.items()},
            "objects": {k: v.to_dict() for k, v in self.objects.items()},
            "birds": [b.to_dict() for b in self.birds],
            "timeOfDay": self.time_of_day,
            "windDirection": self.wind_direction.to_dict(),
            "windStrength": self.wind_strength,
            "winner": self.winner,
            "scoreHistory": self.score_history
        }


@dataclass
class PerceptionData:
    """What a unit can perceive."""
    visible_enemy: Optional[Unit] = None
    visible_objects: List[EnvironmentObject] = field(default_factory=list)
    heard_sounds: List[Tuple[Vector3, float]] = field(default_factory=list)  # position, intensity
    nearby_cover: List[EnvironmentObject] = field(default_factory=list)
    high_ground_positions: List[Vector3] = field(default_factory=list)
    threat_direction: Optional[Vector3] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "visibleEnemy": self.visible_enemy.to_dict() if self.visible_enemy else None,
            "visibleObjectCount": len(self.visible_objects),
            "heardSoundsCount": len(self.heard_sounds),
            "nearbyCoverCount": len(self.nearby_cover),
            "threatDirection": self.threat_direction.to_dict() if self.threat_direction else None
        }
