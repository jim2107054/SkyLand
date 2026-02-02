"""
Perception system for the Sky Island Combat Simulation.
Handles what each unit can see, hear, and sense.
"""
import math
from typing import List, Optional
from models import (
    Vector3, Unit, EnvironmentObject, ObjectType, GameState, 
    PerceptionData, UnitType
)
from physics import physics_engine
from config import GAME_CONFIG


class PerceptionSystem:
    """Manages unit perception of the environment and other units."""
    
    def __init__(self):
        self.max_vision_range = GAME_CONFIG.MAX_VISION_RANGE
        self.sound_range = GAME_CONFIG.SOUND_PROPAGATION_RANGE
    
    def get_perception(self, unit: Unit, game_state: GameState) -> PerceptionData:
        """Get complete perception data for a unit."""
        perception = PerceptionData()
        
        # Get visible enemy
        enemy_id = "I" if unit.unit_type == UnitType.STRATEGIC else "S"
        enemy = game_state.units.get(enemy_id)
        
        if enemy and enemy.is_alive:
            if self._can_see_unit(unit, enemy, game_state):
                perception.visible_enemy = enemy
                unit.last_known_enemy_position = Vector3(
                    enemy.position.x,
                    enemy.position.y,
                    enemy.position.z
                )
                perception.threat_direction = (
                    enemy.position - unit.position
                ).normalized()
        
        # Get visible objects
        perception.visible_objects = self._get_visible_objects(unit, game_state)
        
        # Get nearby cover positions
        perception.nearby_cover = self._find_nearby_cover(unit, game_state)
        
        # Get high ground positions
        perception.high_ground_positions = self._find_high_ground(unit, game_state)
        
        # Update unit visibility status
        if enemy and enemy.is_alive:
            unit.is_visible_to_enemy = self._can_see_unit(enemy, unit, game_state)
        
        return perception
    
    def _can_see_unit(
        self, 
        observer: Unit, 
        target: Unit, 
        game_state: GameState
    ) -> bool:
        """Check if observer can see target."""
        if not target.is_alive:
            return False
        
        # Check distance
        distance = observer.position.distance_to(target.position)
        if distance > self.max_vision_range:
            return False
        
        # Check field of view (120 degrees)
        to_target = (target.position - observer.position).normalized()
        forward = Vector3(
            math.sin(observer.rotation),
            0,
            math.cos(observer.rotation)
        )
        
        dot = forward.dot(to_target)
        if dot < 0:  # Behind observer
            # Can still see if very close
            if distance > 5:
                return False
        
        # Check line of sight
        observer_eye = observer.position + Vector3(0, 1.6, 0)
        target_body = target.position + Vector3(0, 1, 0)
        
        has_los, _ = physics_engine.check_line_of_sight(
            observer_eye, target_body, game_state
        )
        
        return has_los
    
    def _get_visible_objects(
        self, 
        unit: Unit, 
        game_state: GameState
    ) -> List[EnvironmentObject]:
        """Get all objects visible to the unit."""
        visible = []
        unit_eye = unit.position + Vector3(0, 1.6, 0)
        
        for obj in game_state.objects.values():
            distance = unit.position.distance_to(obj.position)
            if distance > self.max_vision_range:
                continue
            
            # Check line of sight to object center
            has_los, _ = physics_engine.check_line_of_sight(
                unit_eye, obj.position + Vector3(0, obj.scale.y / 2, 0), 
                game_state
            )
            
            if has_los:
                visible.append(obj)
        
        return visible
    
    def _find_nearby_cover(
        self, 
        unit: Unit, 
        game_state: GameState
    ) -> List[EnvironmentObject]:
        """Find objects that could provide cover nearby."""
        cover_objects = []
        search_radius = 15.0
        
        for obj in game_state.objects.values():
            if obj.provides_cover <= 0:
                continue
            
            distance = unit.position.distance_to(obj.position)
            if distance <= search_radius:
                cover_objects.append(obj)
        
        # Sort by cover value and distance
        cover_objects.sort(
            key=lambda o: o.provides_cover / (1 + unit.position.distance_to(o.position) * 0.1),
            reverse=True
        )
        
        return cover_objects[:5]  # Top 5 cover positions
    
    def _find_high_ground(
        self, 
        unit: Unit, 
        game_state: GameState
    ) -> List[Vector3]:
        """Find elevated positions nearby."""
        high_ground = []
        search_radius = 20.0
        
        for obj in game_state.objects.values():
            # Check if object provides elevation
            if obj.object_type in [ObjectType.ROCK, ObjectType.CRATE]:
                if obj.scale.y > 0.5:
                    distance = unit.position.distance_to(obj.position)
                    if distance <= search_radius:
                        # Position on top of object
                        high_pos = Vector3(
                            obj.position.x,
                            obj.position.y + obj.scale.y,
                            obj.position.z
                        )
                        high_ground.append(high_pos)
            
            # Tower base is good high ground
            if obj.id == "tower_base":
                high_pos = Vector3(
                    obj.position.x,
                    obj.position.y + obj.scale.y,
                    obj.position.z
                )
                high_ground.append(high_pos)
        
        return high_ground
    
    def register_sound_event(
        self, 
        position: Vector3, 
        intensity: float, 
        game_state: GameState
    ) -> None:
        """Register a sound event that units might hear."""
        # Propagate sound and update unit perceptions
        heard = physics_engine.propagate_sound(position, intensity, game_state)
        
        # Scatter birds if sound is loud enough
        if intensity > 0.5:
            self._scatter_birds_near(position, intensity, game_state)
    
    def _scatter_birds_near(
        self, 
        position: Vector3, 
        intensity: float, 
        game_state: GameState
    ) -> None:
        """Make birds scatter from a sound source."""
        scatter_radius = 15.0 * intensity
        
        for bird in game_state.birds:
            distance = bird.position.distance_to(position)
            if distance < scatter_radius:
                # Set bird to scattered state
                bird.is_scattered = True
                bird.scatter_timer = 5.0  # Scatter for 5 seconds
                
                # Fly away from sound
                away_dir = (bird.position - position).normalized()
                bird.velocity = away_dir * 5  # Fast flee
                bird.velocity.y = 2  # Fly upward


# Global perception system instance
perception_system = PerceptionSystem()
