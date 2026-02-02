"""
World generator for the Sky Island Combat Simulation.
Creates the weathered sky-island research outpost environment.
"""
import random
import math
from typing import List, Dict
from models import (
    Vector3, Unit, UnitType, EnvironmentObject, ObjectType, 
    DoorState, Bird, GameState
)
from config import GAME_CONFIG


class WorldGenerator:
    """Generates the game world with realistic environment."""
    
    def __init__(self, seed: int = None):
        if seed is not None:
            random.seed(seed)
        self.world_size = GAME_CONFIG.WORLD_SIZE
    
    def generate_world(self) -> GameState:
        """Generate complete game world."""
        game_state = GameState()
        
        # Initialize score history
        game_state.score_history = {"S": [], "I": []}
        
        # Generate environment
        self._generate_buildings(game_state)
        self._generate_trees(game_state)
        self._generate_rocks(game_state)
        self._generate_birds(game_state)
        
        # Spawn units
        self._spawn_units(game_state)
        
        # Set initial environmental conditions
        game_state.time_of_day = 0.4  # Late morning
        game_state.wind_direction = Vector3(
            random.uniform(-1, 1), 0, random.uniform(-1, 1)
        ).normalized()
        game_state.wind_strength = random.uniform(0.2, 0.5)
        
        return game_state
    
    def _generate_buildings(self, game_state: GameState) -> None:
        """Generate the abandoned research outpost buildings."""
        objects = game_state.objects
        
        # Main research building (central)
        # North wall
        objects["wall_n1"] = EnvironmentObject(
            id="wall_n1",
            object_type=ObjectType.WALL,
            position=Vector3(0, 1.5, -15),
            scale=Vector3(20, 3, 0.5),
            blocks_movement=True,
            blocks_vision=True,
            blocks_sound=True,
            provides_cover=0.9
        )
        
        # South wall with door
        objects["wall_s1"] = EnvironmentObject(
            id="wall_s1",
            object_type=ObjectType.WALL,
            position=Vector3(-7, 1.5, 15),
            scale=Vector3(6, 3, 0.5),
            blocks_movement=True,
            blocks_vision=True,
            blocks_sound=True,
            provides_cover=0.9
        )
        objects["wall_s2"] = EnvironmentObject(
            id="wall_s2",
            object_type=ObjectType.WALL,
            position=Vector3(7, 1.5, 15),
            scale=Vector3(6, 3, 0.5),
            blocks_movement=True,
            blocks_vision=True,
            blocks_sound=True,
            provides_cover=0.9
        )
        
        # Door in south wall
        objects["door_main"] = EnvironmentObject(
            id="door_main",
            object_type=ObjectType.DOOR,
            position=Vector3(0, 1.5, 15),
            scale=Vector3(3, 3, 0.3),
            blocks_movement=True,
            blocks_vision=True,
            blocks_sound=False,
            provides_cover=0.7,
            door_state=DoorState.CLOSED,
            door_progress=0.0
        )
        
        # East wall with windows
        objects["wall_e1"] = EnvironmentObject(
            id="wall_e1",
            object_type=ObjectType.WALL,
            position=Vector3(10, 1.5, -5),
            scale=Vector3(0.5, 3, 8),
            blocks_movement=True,
            blocks_vision=True,
            blocks_sound=True,
            provides_cover=0.9
        )
        objects["window_e1"] = EnvironmentObject(
            id="window_e1",
            object_type=ObjectType.WINDOW,
            position=Vector3(10, 1.5, 0),
            scale=Vector3(0.3, 1.5, 2),
            blocks_movement=True,
            blocks_vision=False,  # Windows allow vision
            blocks_sound=False,
            provides_cover=0.3
        )
        objects["wall_e2"] = EnvironmentObject(
            id="wall_e2",
            object_type=ObjectType.WALL,
            position=Vector3(10, 1.5, 5),
            scale=Vector3(0.5, 3, 8),
            blocks_movement=True,
            blocks_vision=True,
            blocks_sound=True,
            provides_cover=0.9
        )
        
        # West wall
        objects["wall_w1"] = EnvironmentObject(
            id="wall_w1",
            object_type=ObjectType.WALL,
            position=Vector3(-10, 1.5, 0),
            scale=Vector3(0.5, 3, 30),
            blocks_movement=True,
            blocks_vision=True,
            blocks_sound=True,
            provides_cover=0.9
        )
        
        # Secondary building (storage)
        objects["wall_storage_n"] = EnvironmentObject(
            id="wall_storage_n",
            object_type=ObjectType.WALL,
            position=Vector3(25, 1.5, -5),
            scale=Vector3(10, 3, 0.5),
            blocks_movement=True,
            blocks_vision=True,
            provides_cover=0.9
        )
        objects["wall_storage_s"] = EnvironmentObject(
            id="wall_storage_s",
            object_type=ObjectType.WALL,
            position=Vector3(25, 1.5, 5),
            scale=Vector3(10, 3, 0.5),
            blocks_movement=True,
            blocks_vision=True,
            provides_cover=0.9
        )
        objects["wall_storage_e"] = EnvironmentObject(
            id="wall_storage_e",
            object_type=ObjectType.WALL,
            position=Vector3(30, 1.5, 0),
            scale=Vector3(0.5, 3, 10),
            blocks_movement=True,
            blocks_vision=True,
            provides_cover=0.9
        )
        objects["door_storage"] = EnvironmentObject(
            id="door_storage",
            object_type=ObjectType.DOOR,
            position=Vector3(20, 1.5, 0),
            rotation=math.pi/2,
            scale=Vector3(2.5, 3, 0.3),
            blocks_movement=True,
            blocks_vision=True,
            provides_cover=0.7,
            door_state=DoorState.CLOSED,
            door_progress=0.0
        )
        
        # Watch tower (elevated position)
        objects["tower_base"] = EnvironmentObject(
            id="tower_base",
            object_type=ObjectType.WALL,
            position=Vector3(-25, 2.5, -20),
            scale=Vector3(6, 5, 6),
            blocks_movement=True,
            blocks_vision=True,
            provides_cover=0.95
        )
        
        # Ruined walls (partial cover)
        for i in range(3):
            objects[f"ruin_{i}"] = EnvironmentObject(
                id=f"ruin_{i}",
                object_type=ObjectType.WALL,
                position=Vector3(
                    random.uniform(-30, 30),
                    0.75,
                    random.uniform(-30, 30)
                ),
                rotation=random.uniform(0, math.pi * 2),
                scale=Vector3(
                    random.uniform(2, 5),
                    random.uniform(1, 2),
                    0.4
                ),
                blocks_movement=True,
                blocks_vision=True,
                provides_cover=0.6,
                is_destructible=True,
                health=50
            )
        
        # Crates for cover
        crate_positions = [
            Vector3(-5, 0.5, 5),
            Vector3(15, 0.5, -10),
            Vector3(-20, 0.5, 10),
            Vector3(5, 0.5, -25),
            Vector3(20, 0.5, 20),
        ]
        for i, pos in enumerate(crate_positions):
            objects[f"crate_{i}"] = EnvironmentObject(
                id=f"crate_{i}",
                object_type=ObjectType.CRATE,
                position=pos,
                scale=Vector3(1.5, 1, 1.5),
                blocks_movement=True,
                blocks_vision=True,
                provides_cover=0.7,
                is_destructible=True,
                health=30
            )
    
    def _generate_trees(self, game_state: GameState) -> None:
        """Generate bent, old trees."""
        objects = game_state.objects
        
        tree_positions = [
            Vector3(-35, 0, -25),
            Vector3(-30, 0, 5),
            Vector3(-40, 0, 20),
            Vector3(35, 0, -15),
            Vector3(40, 0, 10),
            Vector3(30, 0, 25),
            Vector3(-15, 0, -35),
            Vector3(15, 0, -35),
            Vector3(0, 0, 35),
        ]
        
        for i, pos in enumerate(tree_positions):
            # Add some randomness
            pos.x += random.uniform(-3, 3)
            pos.z += random.uniform(-3, 3)
            
            objects[f"tree_{i}"] = EnvironmentObject(
                id=f"tree_{i}",
                object_type=ObjectType.TREE,
                position=pos,
                rotation=random.uniform(0, math.pi * 2),
                scale=Vector3(
                    random.uniform(1.5, 2.5),
                    random.uniform(4, 7),
                    random.uniform(1.5, 2.5)
                ),
                blocks_movement=False,  # Can walk through with penalty
                blocks_vision=True,
                provides_cover=0.4  # Partial cover
            )
    
    def _generate_rocks(self, game_state: GameState) -> None:
        """Generate rock formations."""
        objects = game_state.objects
        
        rock_positions = [
            Vector3(-20, 0.5, -30),
            Vector3(25, 0.75, -30),
            Vector3(-35, 0.5, -10),
            Vector3(35, 0.5, 30),
            Vector3(0, 1, -40),
        ]
        
        for i, pos in enumerate(rock_positions):
            objects[f"rock_{i}"] = EnvironmentObject(
                id=f"rock_{i}",
                object_type=ObjectType.ROCK,
                position=pos,
                rotation=random.uniform(0, math.pi * 2),
                scale=Vector3(
                    random.uniform(1.5, 3),
                    random.uniform(1, 2),
                    random.uniform(1.5, 3)
                ),
                blocks_movement=True,
                blocks_vision=True,
                provides_cover=0.8
            )
    
    def _generate_birds(self, game_state: GameState) -> None:
        """Generate ambient birds."""
        birds = game_state.birds
        
        # Create flock of birds
        flock_center = Vector3(
            random.uniform(-20, 20),
            random.uniform(10, 20),
            random.uniform(-20, 20)
        )
        
        for i in range(8):
            bird_pos = Vector3(
                flock_center.x + random.uniform(-5, 5),
                flock_center.y + random.uniform(-2, 2),
                flock_center.z + random.uniform(-5, 5)
            )
            
            birds.append(Bird(
                id=f"bird_{i}",
                position=bird_pos,
                velocity=Vector3(
                    random.uniform(-1, 1),
                    0,
                    random.uniform(-1, 1)
                ),
                is_flying=True
            ))
    
    def _spawn_units(self, game_state: GameState) -> None:
        """Spawn the two combat units at strategic starting positions."""
        units = game_state.units
        
        # Unit S (Strategic) - starts near tower for initial advantage
        units["S"] = Unit(
            id="S",
            unit_type=UnitType.STRATEGIC,
            position=Vector3(-30, 0, -25),
            rotation=math.pi / 4,  # Facing toward center
            health=GAME_CONFIG.UNIT_MAX_HEALTH,
            max_health=GAME_CONFIG.UNIT_MAX_HEALTH,
            energy=GAME_CONFIG.UNIT_MAX_ENERGY,
            max_energy=GAME_CONFIG.UNIT_MAX_ENERGY
        )
        
        # Unit I (Instinct) - starts near storage building
        units["I"] = Unit(
            id="I",
            unit_type=UnitType.INSTINCT,
            position=Vector3(25, 0, 15),
            rotation=-3 * math.pi / 4,  # Facing toward center
            health=GAME_CONFIG.UNIT_MAX_HEALTH,
            max_health=GAME_CONFIG.UNIT_MAX_HEALTH,
            energy=GAME_CONFIG.UNIT_MAX_ENERGY,
            max_energy=GAME_CONFIG.UNIT_MAX_ENERGY
        )


def create_world(seed: int = None) -> GameState:
    """Factory function to create a new game world."""
    generator = WorldGenerator(seed)
    return generator.generate_world()
