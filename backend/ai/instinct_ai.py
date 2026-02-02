"""
Instinct AI (Unit I) - Uses non-optimal reactive decision making.
Optimized for short-term reactions with occasional impulsive behavior.
"""
import random
import math
from typing import List, Optional, Tuple

from models import (
    Unit, UnitType, GameState, Action, ActionType, Vector3,
    PerceptionData
)
from ai.base_ai import BaseAI
from physics import physics_engine
from config import AI_CONFIG, GAME_CONFIG


class InstinctAI(BaseAI):
    """
    Unit I - Instinct AI using reactive, non-optimal decision making.
    
    This AI prioritizes:
    - Immediate rewards
    - Nearby targets
    - Simple survival instincts
    
    Makes occasional suboptimal or impulsive decisions.
    """
    
    def __init__(self):
        super().__init__(UnitType.INSTINCT)
        self.aggression = AI_CONFIG.INSTINCT_AGGRESSION
        self.impulsive_chance = AI_CONFIG.INSTINCT_IMPULSIVE_CHANCE
        self.reaction_speed = AI_CONFIG.INSTINCT_REACTION_SPEED
        
        # Emotional state affects decisions
        self.panic_threshold = 30  # Health at which panic kicks in
        self.confidence_threshold = 70  # Health at which overconfidence kicks in
    
    def decide_action(
        self, 
        game_state: GameState, 
        perception: PerceptionData
    ) -> Action:
        """Decide action based on immediate situation and instincts."""
        unit = game_state.units.get("I")
        if not unit or not unit.is_alive:
            return Action(
                action_type=ActionType.WAIT,
                unit_id="I",
                duration=1.0,
                energy_cost=0
            )
        
        available_actions = self.get_available_actions(unit, game_state, perception)
        
        if not available_actions:
            return Action(
                action_type=ActionType.WAIT,
                unit_id="I",
                duration=1.0,
                energy_cost=0
            )
        
        # Determine emotional state
        emotional_state = self._get_emotional_state(unit)
        
        # Sometimes make impulsive decisions
        if random.random() < self.impulsive_chance:
            return self._make_impulsive_decision(
                available_actions, unit, game_state, perception
            )
        
        # React based on emotional state
        if emotional_state == "panic":
            return self._panic_decision(
                available_actions, unit, game_state, perception
            )
        elif emotional_state == "overconfident":
            return self._aggressive_decision(
                available_actions, unit, game_state, perception
            )
        else:
            return self._normal_decision(
                available_actions, unit, game_state, perception
            )
    
    def _get_emotional_state(self, unit: Unit) -> str:
        """Determine unit's current emotional state."""
        if unit.health < self.panic_threshold:
            return "panic"
        elif unit.health > self.confidence_threshold:
            return "overconfident"
        return "normal"
    
    def _make_impulsive_decision(
        self,
        actions: List[Action],
        unit: Unit,
        state: GameState,
        perception: PerceptionData
    ) -> Action:
        """Make a random, potentially suboptimal decision."""
        # Filter to non-wait actions for more interesting impulsive behavior
        non_wait = [a for a in actions if a.action_type != ActionType.WAIT]
        
        if non_wait:
            return random.choice(non_wait)
        return random.choice(actions)
    
    def _panic_decision(
        self,
        actions: List[Action],
        unit: Unit,
        state: GameState,
        perception: PerceptionData
    ) -> Action:
        """Make a decision while panicking - prioritize survival."""
        # Strongly prefer cover
        cover_actions = [
            a for a in actions 
            if a.action_type == ActionType.TAKE_COVER
        ]
        if cover_actions:
            # Pick the closest cover
            cover_actions.sort(
                key=lambda a: unit.position.distance_to(a.target_position) 
                if a.target_position else float('inf')
            )
            return cover_actions[0]
        
        # Flee from enemy
        if perception.visible_enemy:
            flee_actions = [
                a for a in actions
                if a.action_type == ActionType.MOVE and a.target_position
            ]
            
            if flee_actions:
                # Pick movement that increases distance from enemy
                enemy_pos = perception.visible_enemy.position
                flee_actions.sort(
                    key=lambda a: -a.target_position.distance_to(enemy_pos)
                )
                return flee_actions[0]
        
        # If nothing else, attack as desperation
        attack_actions = [
            a for a in actions
            if a.action_type in [ActionType.ATTACK, ActionType.MELEE]
        ]
        if attack_actions:
            return attack_actions[0]
        
        return actions[0]  # Fallback
    
    def _aggressive_decision(
        self,
        actions: List[Action],
        unit: Unit,
        state: GameState,
        perception: PerceptionData
    ) -> Action:
        """Make an aggressive decision - hunt the enemy."""
        # Prioritize attacks
        attack_actions = [
            a for a in actions
            if a.action_type in [ActionType.ATTACK, ActionType.MELEE]
        ]
        
        if attack_actions:
            # Prefer melee when close (more damage, more risky)
            melee = [a for a in attack_actions if a.action_type == ActionType.MELEE]
            if melee:
                return melee[0]
            return attack_actions[0]
        
        # Move toward enemy
        if perception.visible_enemy:
            move_actions = [
                a for a in actions
                if a.action_type == ActionType.MOVE and a.target_position
            ]
            
            if move_actions:
                enemy_pos = perception.visible_enemy.position
                move_actions.sort(
                    key=lambda a: a.target_position.distance_to(enemy_pos)
                )
                return move_actions[0]
        
        # Search for enemy if not visible
        if unit.last_known_enemy_position:
            move_actions = [
                a for a in actions
                if a.action_type == ActionType.MOVE and a.target_position
            ]
            
            if move_actions:
                last_pos = unit.last_known_enemy_position
                move_actions.sort(
                    key=lambda a: a.target_position.distance_to(last_pos)
                )
                return move_actions[0]
        
        return self._explore_decision(actions, unit, state)
    
    def _normal_decision(
        self,
        actions: List[Action],
        unit: Unit,
        state: GameState,
        perception: PerceptionData
    ) -> Action:
        """Make a balanced decision based on immediate situation."""
        scored_actions = []
        
        for action in actions:
            score = self._score_action_immediate(
                action, unit, state, perception
            )
            scored_actions.append((score, action))
        
        # Sort by score
        scored_actions.sort(reverse=True)
        
        # Add some randomness to avoid being too predictable
        top_actions = scored_actions[:3]
        if len(top_actions) > 1:
            # Weighted random from top 3
            weights = [s[0] + 50 for s in top_actions]  # Add base to avoid negative
            total = sum(weights)
            if total > 0:
                weights = [w / total for w in weights]
                choice = random.random()
                cumulative = 0
                for weight, (_, action) in zip(weights, top_actions):
                    cumulative += weight
                    if choice <= cumulative:
                        return action
        
        return scored_actions[0][1]
    
    def _score_action_immediate(
        self,
        action: Action,
        unit: Unit,
        state: GameState,
        perception: PerceptionData
    ) -> float:
        """Score an action based on immediate value (no look-ahead)."""
        score = 0.0
        
        if action.action_type == ActionType.ATTACK:
            if perception.visible_enemy:
                # Immediate reward for attacking
                score += 50 * self.aggression
                
                # Bonus for low-health targets
                enemy_health_factor = 1 - (perception.visible_enemy.health / 100)
                score += 30 * enemy_health_factor
                
                # Distance penalty (prefer closer shots)
                if action.target_position:
                    distance = unit.position.distance_to(action.target_position)
                    score -= distance * 0.5
        
        elif action.action_type == ActionType.MELEE:
            if perception.visible_enemy:
                # High reward for melee (Instinct AI is aggressive)
                score += 70 * self.aggression
                
                # Big bonus for finishing blow potential
                if perception.visible_enemy.health <= GAME_CONFIG.MELEE_DAMAGE:
                    score += 50
        
        elif action.action_type == ActionType.MOVE:
            if action.target_position and perception.visible_enemy:
                enemy_pos = perception.visible_enemy.position
                current_dist = unit.position.distance_to(enemy_pos)
                new_dist = action.target_position.distance_to(enemy_pos)
                
                # Prefer moving closer when aggressive
                if new_dist < current_dist:
                    score += 20 * self.aggression
                else:
                    score -= 10
                
                # Slight cover consideration
                threat_dir = (enemy_pos - action.target_position).normalized()
                cover = physics_engine.calculate_cover_value(
                    action.target_position, threat_dir, state
                )
                score += cover * 15
        
        elif action.action_type == ActionType.TAKE_COVER:
            # Moderate interest in cover
            score += 25 * (1 - self.aggression * 0.5)
            
            # More interested if low health
            if unit.health < 50:
                score += 30
        
        elif action.action_type == ActionType.WAIT:
            # Instinct AI doesn't like waiting
            score -= 20
            
            # Unless regenerating energy when low
            if unit.energy < 30:
                score += 15
        
        elif action.action_type in [ActionType.OPEN_DOOR, ActionType.CLOSE_DOOR]:
            # Tactical door use
            if perception.visible_enemy:
                # Close door if enemy is near
                if action.action_type == ActionType.CLOSE_DOOR:
                    score += 15
            else:
                # Open door to hunt
                if action.action_type == ActionType.OPEN_DOOR:
                    score += 10
        
        # Energy efficiency (slight consideration)
        energy_ratio = unit.energy / unit.max_energy
        if energy_ratio < 0.3:
            score -= action.energy_cost * 0.5
        
        return score
    
    def _explore_decision(
        self,
        actions: List[Action],
        unit: Unit,
        state: GameState
    ) -> Action:
        """Decide how to explore when enemy is not visible."""
        move_actions = [
            a for a in actions
            if a.action_type == ActionType.MOVE and a.target_position
        ]
        
        if not move_actions:
            return Action(
                action_type=ActionType.WAIT,
                unit_id=unit.id,
                duration=1.0,
                energy_cost=0
            )
        
        # Move toward center or last known enemy position
        if unit.last_known_enemy_position:
            target = unit.last_known_enemy_position
        else:
            target = Vector3(0, 0, 0)  # Center of map
        
        move_actions.sort(
            key=lambda a: a.target_position.distance_to(target)
        )
        
        return move_actions[0]
