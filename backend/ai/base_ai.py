"""
Base AI agent interface and utilities for the Sky Island Combat Simulation.
"""
from abc import ABC, abstractmethod
from typing import List, Optional, Tuple
import copy
import math

from models import (
    Unit, UnitType, GameState, Action, ActionType, Vector3,
    EnvironmentObject, ObjectType, PerceptionData
)
from physics import physics_engine
from perception import perception_system
from config import GAME_CONFIG, AI_CONFIG


class BaseAI(ABC):
    """Abstract base class for AI agents."""
    
    def __init__(self, unit_type: UnitType):
        self.unit_type = unit_type
        self.config = AI_CONFIG
        self.game_config = GAME_CONFIG
    
    @abstractmethod
    def decide_action(
        self, 
        game_state: GameState, 
        perception: PerceptionData
    ) -> Action:
        """Decide the next action based on current state and perception."""
        pass
    
    def get_available_actions(
        self, 
        unit: Unit, 
        game_state: GameState,
        perception: PerceptionData
    ) -> List[Action]:
        """Get all available actions for the unit."""
        actions = []
        
        # Always can wait
        actions.append(Action(
            action_type=ActionType.WAIT,
            unit_id=unit.id,
            duration=1.0,
            energy_cost=0
        ))
        
        # Movement actions
        move_targets = self._get_move_targets(unit, game_state, perception)
        for target in move_targets:
            energy_cost = physics_engine.calculate_movement_cost(
                unit.position, target, game_state
            )
            if unit.energy >= energy_cost:
                actions.append(Action(
                    action_type=ActionType.MOVE,
                    unit_id=unit.id,
                    target_position=target,
                    duration=unit.position.distance_to(target) / self.game_config.MAX_VELOCITY,
                    energy_cost=energy_cost
                ))
        
        # Attack actions (if enemy visible and cooldown ready)
        if unit.attack_cooldown <= 0 and perception.visible_enemy:
            enemy = perception.visible_enemy
            distance = unit.position.distance_to(enemy.position)
            
            # Ranged attack
            if distance <= self.game_config.BASE_ATTACK_RANGE:
                if unit.energy >= self.game_config.ATTACK_ENERGY_COST:
                    actions.append(Action(
                        action_type=ActionType.ATTACK,
                        unit_id=unit.id,
                        target_id=enemy.id,
                        target_position=enemy.position,
                        duration=1.5,
                        energy_cost=self.game_config.ATTACK_ENERGY_COST
                    ))
            
            # Melee attack
            if distance <= self.game_config.MELEE_RANGE:
                if unit.energy >= self.game_config.ATTACK_ENERGY_COST * 0.5:
                    actions.append(Action(
                        action_type=ActionType.MELEE,
                        unit_id=unit.id,
                        target_id=enemy.id,
                        target_position=enemy.position,
                        duration=1.0,
                        energy_cost=self.game_config.ATTACK_ENERGY_COST * 0.5
                    ))
        
        # Take cover action
        for cover_obj in perception.nearby_cover[:3]:
            cover_pos = self._get_cover_position(unit, cover_obj, perception)
            if cover_pos:
                move_cost = physics_engine.calculate_movement_cost(
                    unit.position, cover_pos, game_state
                )
                if unit.energy >= move_cost:
                    actions.append(Action(
                        action_type=ActionType.TAKE_COVER,
                        unit_id=unit.id,
                        target_position=cover_pos,
                        target_id=cover_obj.id,
                        duration=unit.position.distance_to(cover_pos) / self.game_config.MAX_VELOCITY + 0.5,
                        energy_cost=move_cost
                    ))
        
        # Door interactions
        for obj in game_state.objects.values():
            if obj.object_type == ObjectType.DOOR:
                distance = unit.position.distance_to(obj.position)
                if distance < 3.0:
                    if obj.door_progress < 0.5:
                        actions.append(Action(
                            action_type=ActionType.OPEN_DOOR,
                            unit_id=unit.id,
                            target_id=obj.id,
                            duration=2.0,
                            energy_cost=5
                        ))
                    else:
                        actions.append(Action(
                            action_type=ActionType.CLOSE_DOOR,
                            unit_id=unit.id,
                            target_id=obj.id,
                            duration=1.5,
                            energy_cost=3
                        ))
        
        return actions
    
    def _get_move_targets(
        self, 
        unit: Unit, 
        game_state: GameState,
        perception: PerceptionData
    ) -> List[Vector3]:
        """Get potential movement target positions."""
        targets = []
        
        # 8 directional movements
        directions = [
            Vector3(1, 0, 0), Vector3(-1, 0, 0),
            Vector3(0, 0, 1), Vector3(0, 0, -1),
            Vector3(1, 0, 1).normalized(), Vector3(-1, 0, 1).normalized(),
            Vector3(1, 0, -1).normalized(), Vector3(-1, 0, -1).normalized(),
        ]
        
        move_distances = [3.0, 6.0, 10.0]  # Short, medium, long moves
        
        for direction in directions:
            for distance in move_distances:
                target = unit.position + direction * distance
                
                # Check if position is valid
                if self._is_valid_position(target, game_state):
                    targets.append(target)
        
        # Add cover positions
        for cover_obj in perception.nearby_cover:
            cover_pos = self._get_cover_position(unit, cover_obj, perception)
            if cover_pos and self._is_valid_position(cover_pos, game_state):
                targets.append(cover_pos)
        
        # Add high ground positions
        for high_pos in perception.high_ground_positions:
            if self._is_valid_position(high_pos, game_state):
                targets.append(high_pos)
        
        return targets
    
    def _is_valid_position(self, position: Vector3, game_state: GameState) -> bool:
        """Check if a position is valid for movement."""
        world_size = self.game_config.WORLD_SIZE
        
        # Check world bounds
        if (abs(position.x) > world_size[0] / 2 or 
            abs(position.z) > world_size[2] / 2):
            return False
        
        # Check collision with objects
        unit_radius = 0.5
        for obj in game_state.objects.values():
            if not obj.blocks_movement:
                continue
            
            if obj.object_type == ObjectType.DOOR and obj.door_progress > 0.7:
                continue
            
            half_scale = obj.scale * 0.5
            if (
                position.x + unit_radius > obj.position.x - half_scale.x and
                position.x - unit_radius < obj.position.x + half_scale.x and
                position.z + unit_radius > obj.position.z - half_scale.z and
                position.z - unit_radius < obj.position.z + half_scale.z
            ):
                return False
        
        return True
    
    def _get_cover_position(
        self, 
        unit: Unit, 
        cover_obj: EnvironmentObject,
        perception: PerceptionData
    ) -> Optional[Vector3]:
        """Get a position behind cover object relative to threat."""
        if not perception.threat_direction:
            # Default threat from enemy's last known position
            if unit.last_known_enemy_position:
                threat_dir = (
                    unit.last_known_enemy_position - unit.position
                ).normalized()
            else:
                return None
        else:
            threat_dir = perception.threat_direction
        
        # Position on opposite side of cover from threat
        cover_offset = threat_dir * (-1.5)  # Behind cover
        cover_pos = Vector3(
            cover_obj.position.x + cover_offset.x,
            0,
            cover_obj.position.z + cover_offset.z
        )
        
        return cover_pos
    
    def evaluate_state(self, unit: Unit, game_state: GameState) -> float:
        """Evaluate the game state from the unit's perspective."""
        score = 0.0
        
        enemy_id = "I" if unit.unit_type == UnitType.STRATEGIC else "S"
        enemy = game_state.units.get(enemy_id)
        
        if not enemy or not enemy.is_alive:
            return 1000.0  # Victory
        
        if not unit.is_alive:
            return -1000.0  # Defeat
        
        # Health advantage
        health_diff = unit.health - enemy.health
        score += health_diff * self.config.STRATEGIC_HEALTH_WEIGHT
        
        # Score advantage
        score_diff = unit.score - enemy.score
        score += score_diff * self.config.STRATEGIC_SCORE_WEIGHT
        
        # Energy advantage
        energy_diff = unit.energy - enemy.energy
        score += energy_diff * 0.1 * self.config.STRATEGIC_ENERGY_WEIGHT
        
        # Cover bonus
        if unit.is_in_cover:
            score += 20 * self.config.STRATEGIC_COVER_WEIGHT
        
        # Position evaluation
        score += self._evaluate_position(unit, enemy, game_state)
        
        return score
    
    def _evaluate_position(
        self, 
        unit: Unit, 
        enemy: Unit, 
        game_state: GameState
    ) -> float:
        """Evaluate positional advantage."""
        score = 0.0
        
        # High ground advantage
        height_diff = unit.position.y - enemy.position.y
        score += height_diff * 5
        
        # Cover evaluation
        threat_dir = (enemy.position - unit.position).normalized()
        cover_value = physics_engine.calculate_cover_value(
            unit.position, threat_dir, game_state
        )
        score += cover_value * 30 * self.config.STRATEGIC_COVER_WEIGHT
        
        # Distance evaluation (prefer medium range for ranged combat)
        distance = unit.position.distance_to(enemy.position)
        optimal_distance = self.game_config.BASE_ATTACK_RANGE * 0.6
        distance_score = 1 - abs(distance - optimal_distance) / optimal_distance
        score += distance_score * 15 * self.config.STRATEGIC_POSITION_WEIGHT
        
        return score
