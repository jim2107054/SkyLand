"""
Configuration settings for the Sky Island Combat Simulation.
"""
from dataclasses import dataclass
from typing import Tuple

@dataclass
class GameConfig:
    """Game configuration parameters."""
    # World dimensions
    WORLD_SIZE: Tuple[float, float, float] = (100.0, 50.0, 100.0)  # x, y, z
    GRID_SIZE: int = 20  # For pathfinding discretization
    
    # Time settings
    TURN_DURATION: float = 2.0  # seconds per turn
    MAX_TURNS: int = 100
    ACTION_DELAY: float = 0.5  # delay between AI decisions
    
    # Physics
    GRAVITY: float = 9.81
    FRICTION: float = 0.8
    MAX_VELOCITY: float = 5.0
    ACCELERATION: float = 2.0
    
    # Combat settings
    BASE_ATTACK_DAMAGE: float = 20.0
    BASE_ATTACK_RANGE: float = 15.0
    ATTACK_COOLDOWN: float = 3.0  # turns
    MELEE_RANGE: float = 3.0
    MELEE_DAMAGE: float = 35.0
    
    # Vision and perception
    MAX_VISION_RANGE: float = 40.0
    SOUND_PROPAGATION_RANGE: float = 25.0
    
    # Scoring
    HIGH_GROUND_BONUS: float = 5.0
    COVER_BONUS_PER_TURN: float = 2.0
    EXPOSURE_PENALTY: float = -3.0
    EFFICIENT_ACTION_BONUS: float = 10.0
    WASTED_ENERGY_PENALTY: float = -5.0
    NEUTRALIZE_BONUS: float = 100.0
    
    # Unit stats
    UNIT_MAX_HEALTH: float = 100.0
    UNIT_MAX_ENERGY: float = 100.0
    MOVE_ENERGY_COST: float = 5.0
    ATTACK_ENERGY_COST: float = 15.0
    ENERGY_REGEN_PER_TURN: float = 10.0


@dataclass
class AIConfig:
    """AI-specific configuration."""
    # Minimax settings for Strategic AI
    MINIMAX_DEPTH: int = 4
    ALPHA_BETA_ENABLED: bool = True
    
    # Strategic AI weights
    STRATEGIC_HEALTH_WEIGHT: float = 1.0
    STRATEGIC_POSITION_WEIGHT: float = 0.8
    STRATEGIC_COVER_WEIGHT: float = 0.6
    STRATEGIC_ENERGY_WEIGHT: float = 0.4
    STRATEGIC_SCORE_WEIGHT: float = 0.5
    
    # Instinct AI settings
    INSTINCT_IMPULSIVE_CHANCE: float = 0.2  # 20% chance of suboptimal decision
    INSTINCT_AGGRESSION: float = 0.7
    INSTINCT_REACTION_SPEED: float = 1.5  # faster but less accurate


# Global instances
GAME_CONFIG = GameConfig()
AI_CONFIG = AIConfig()
