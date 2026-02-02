"""
Strategic AI (Unit S) - Uses Minimax with Alpha-Beta Pruning.
Optimized for long-term decision making.
"""
import copy
import math
from typing import List, Optional, Tuple
import random

from models import (
    Unit, UnitType, GameState, Action, ActionType, Vector3,
    PerceptionData
)
from ai.base_ai import BaseAI
from physics import physics_engine
from config import AI_CONFIG, GAME_CONFIG


class StrategicAI(BaseAI):
    """
    Unit S - Strategic AI using Minimax with Alpha-Beta Pruning.
    
    This AI considers:
    - Future score gain
    - Remaining time
    - Physical positioning
    - Environmental cover
    - Exposure risk
    - Cooldowns and fatigue
    """
    
    def __init__(self):
        super().__init__(UnitType.STRATEGIC)
        self.max_depth = AI_CONFIG.MINIMAX_DEPTH
        self.alpha_beta = AI_CONFIG.ALPHA_BETA_ENABLED
        self.transposition_table = {}
    
    def decide_action(
        self, 
        game_state: GameState, 
        perception: PerceptionData
    ) -> Action:
        """Decide the best action using Minimax with Alpha-Beta pruning."""
        unit = game_state.units.get("S")
        if not unit or not unit.is_alive:
            return Action(
                action_type=ActionType.WAIT,
                unit_id="S",
                duration=1.0,
                energy_cost=0
            )
        
        available_actions = self.get_available_actions(unit, game_state, perception)
        
        if not available_actions:
            return Action(
                action_type=ActionType.WAIT,
                unit_id="S",
                duration=1.0,
                energy_cost=0
            )
        
        # Use Minimax to find best action
        best_action = None
        best_value = float('-inf')
        alpha = float('-inf')
        beta = float('inf')
        
        # Sort actions by preliminary evaluation (move ordering for better pruning)
        scored_actions = []
        for action in available_actions:
            score = self._quick_evaluate_action(action, unit, game_state, perception)
            if not isinstance(score, (int, float)):
                score = 0.0  # Default score if evaluation fails
            scored_actions.append((float(score), action))
        scored_actions.sort(key=lambda x: x[0], reverse=True)
        
        for _, action in scored_actions:
            # Simulate action and get resulting state
            simulated_state = self._simulate_action(action, game_state)
            
            # Minimax evaluation
            value = self._minimax(
                simulated_state,
                self.max_depth - 1,
                alpha,
                beta,
                False,  # Opponent's turn next
                perception
            )
            
            if value > best_value:
                best_value = value
                best_action = action
            
            alpha = max(alpha, value)
            
            if self.alpha_beta and beta <= alpha:
                break  # Beta cutoff
        
        if best_action is None:
            best_action = available_actions[0]
        
        return best_action
    
    def _minimax(
        self,
        state: GameState,
        depth: int,
        alpha: float,
        beta: float,
        is_maximizing: bool,
        perception: PerceptionData
    ) -> float:
        """Minimax algorithm with Alpha-Beta pruning."""
        # Terminal conditions
        unit_s = state.units.get("S")
        unit_i = state.units.get("I")
        
        if not unit_s or not unit_s.is_alive:
            return -1000 + depth  # Prefer losing later
        
        if not unit_i or not unit_i.is_alive:
            return 1000 - depth  # Prefer winning sooner
        
        if depth <= 0:
            return self.evaluate_state(unit_s, state)
        
        # Get state hash for transposition table
        state_hash = self._hash_state(state, is_maximizing)
        if state_hash in self.transposition_table:
            cached = self.transposition_table[state_hash]
            if cached['depth'] >= depth:
                return cached['value']
        
        if is_maximizing:
            # Strategic AI's turn
            max_eval = float('-inf')
            actions = self.get_available_actions(unit_s, state, perception)
            
            # Limit branching factor for performance
            actions = actions[:8]
            
            for action in actions:
                sim_state = self._simulate_action(action, state)
                eval_score = self._minimax(
                    sim_state, depth - 1, alpha, beta, False, perception
                )
                max_eval = max(max_eval, eval_score)
                alpha = max(alpha, eval_score)
                
                if self.alpha_beta and beta <= alpha:
                    break
            
            # Cache result
            self.transposition_table[state_hash] = {
                'depth': depth, 
                'value': max_eval
            }
            
            return max_eval
        else:
            # Opponent's turn (simulating Instinct AI behavior)
            min_eval = float('inf')
            
            # Simulate opponent actions
            opponent_actions = self._get_opponent_actions(unit_i, state)
            opponent_actions = opponent_actions[:6]
            
            for action in opponent_actions:
                sim_state = self._simulate_action(action, state)
                eval_score = self._minimax(
                    sim_state, depth - 1, alpha, beta, True, perception
                )
                min_eval = min(min_eval, eval_score)
                beta = min(beta, eval_score)
                
                if self.alpha_beta and beta <= alpha:
                    break
            
            return min_eval
    
    def _quick_evaluate_action(
        self,
        action: Action,
        unit: Unit,
        state: GameState,
        perception: PerceptionData
    ) -> float:
        """Quick evaluation for move ordering."""
        score = 0.0
        
        if action.action_type == ActionType.ATTACK:
            if perception.visible_enemy:
                # Prioritize attacks on low-health enemies
                score += 100 - perception.visible_enemy.health
        
        elif action.action_type == ActionType.MELEE:
            if perception.visible_enemy:
                score += 80 - perception.visible_enemy.health * 0.5
        
        elif action.action_type == ActionType.TAKE_COVER:
            # Higher priority if exposed
            if unit.is_visible_to_enemy:
                score += 60
            else:
                score += 30
        
        elif action.action_type == ActionType.MOVE:
            if action.target_position:
                # Evaluate new position's cover
                enemy_id = "I"
                enemy = state.units.get(enemy_id)
                if enemy:
                    threat_dir = (enemy.position - action.target_position).normalized()
                    cover = physics_engine.calculate_cover_value(
                        action.target_position, threat_dir, state
                    )
                    score += cover * 40
                
                # Prefer positions in attack range
                if enemy:
                    dist = action.target_position.distance_to(enemy.position)
                    if GAME_CONFIG.MELEE_RANGE < dist < GAME_CONFIG.BASE_ATTACK_RANGE:
                        score += 20
        
        elif action.action_type == ActionType.WAIT:
            if unit.is_in_cover:
                score += 20  # Waiting in cover is okay
            else:
                score -= 10  # Waiting exposed is bad
        
        return score
    
    def _simulate_action(self, action: Action, state: GameState) -> GameState:
        """Simulate an action and return the resulting state."""
        new_state = self._deep_copy_state(state)
        unit = new_state.units.get(action.unit_id)
        
        if not unit:
            return new_state
        
        # Apply action effects
        if action.action_type == ActionType.MOVE:
            if action.target_position:
                unit.position = Vector3(
                    action.target_position.x,
                    action.target_position.y,
                    action.target_position.z
                )
                unit.energy -= action.energy_cost
                unit.is_in_cover = False
        
        elif action.action_type == ActionType.ATTACK:
            unit.energy -= action.energy_cost
            unit.attack_cooldown = GAME_CONFIG.ATTACK_COOLDOWN
            
            # Simulate hit
            if action.target_id:
                target = new_state.units.get(action.target_id)
                if target:
                    damage, hit = physics_engine.apply_attack_physics(
                        unit, target, False, new_state
                    )
                    if hit:
                        target.health -= damage
                        if target.health <= 0:
                            target.is_alive = False
        
        elif action.action_type == ActionType.MELEE:
            unit.energy -= action.energy_cost
            unit.attack_cooldown = GAME_CONFIG.ATTACK_COOLDOWN * 0.5
            
            if action.target_id:
                target = new_state.units.get(action.target_id)
                if target:
                    damage, hit = physics_engine.apply_attack_physics(
                        unit, target, True, new_state
                    )
                    if hit:
                        target.health -= damage
                        if target.health <= 0:
                            target.is_alive = False
        
        elif action.action_type == ActionType.TAKE_COVER:
            if action.target_position:
                unit.position = Vector3(
                    action.target_position.x,
                    action.target_position.y,
                    action.target_position.z
                )
            unit.energy -= action.energy_cost
            unit.is_in_cover = True
        
        elif action.action_type == ActionType.WAIT:
            unit.energy = min(unit.max_energy, unit.energy + GAME_CONFIG.ENERGY_REGEN_PER_TURN)
        
        # Update cooldowns
        if unit.attack_cooldown > 0:
            unit.attack_cooldown -= 1
        
        return new_state
    
    def _get_opponent_actions(self, opponent: Unit, state: GameState) -> List[Action]:
        """Get likely opponent actions (modeling Instinct AI behavior)."""
        actions = []
        
        # Instinct AI tends to prefer aggressive actions
        strategic_unit = state.units.get("S")
        if not strategic_unit or not strategic_unit.is_alive:
            return [Action(ActionType.WAIT, opponent.id)]
        
        distance = opponent.position.distance_to(strategic_unit.position)
        
        # Attack if in range
        if distance <= GAME_CONFIG.BASE_ATTACK_RANGE and opponent.attack_cooldown <= 0:
            actions.append(Action(
                action_type=ActionType.ATTACK,
                unit_id=opponent.id,
                target_id="S",
                target_position=strategic_unit.position
            ))
        
        # Melee if close
        if distance <= GAME_CONFIG.MELEE_RANGE and opponent.attack_cooldown <= 0:
            actions.append(Action(
                action_type=ActionType.MELEE,
                unit_id=opponent.id,
                target_id="S"
            ))
        
        # Move toward target (Instinct AI is aggressive)
        direction = (strategic_unit.position - opponent.position).normalized()
        move_target = opponent.position + direction * 5
        actions.append(Action(
            action_type=ActionType.MOVE,
            unit_id=opponent.id,
            target_position=move_target
        ))
        
        # Wait as fallback
        actions.append(Action(
            action_type=ActionType.WAIT,
            unit_id=opponent.id
        ))
        
        return actions
    
    def _deep_copy_state(self, state: GameState) -> GameState:
        """Create a deep copy of game state for simulation."""
        new_state = GameState(
            turn=state.turn,
            current_unit=state.current_unit,
            phase=state.phase,
            time_of_day=state.time_of_day,
            wind_direction=Vector3(
                state.wind_direction.x,
                state.wind_direction.y,
                state.wind_direction.z
            ),
            wind_strength=state.wind_strength
        )
        
        # Copy units
        for unit_id, unit in state.units.items():
            new_state.units[unit_id] = Unit(
                id=unit.id,
                unit_type=unit.unit_type,
                position=Vector3(unit.position.x, unit.position.y, unit.position.z),
                velocity=Vector3(unit.velocity.x, unit.velocity.y, unit.velocity.z),
                rotation=unit.rotation,
                health=unit.health,
                max_health=unit.max_health,
                energy=unit.energy,
                max_energy=unit.max_energy,
                score=unit.score,
                attack_cooldown=unit.attack_cooldown,
                is_in_cover=unit.is_in_cover,
                cover_turns=unit.cover_turns,
                is_alive=unit.is_alive,
                is_visible_to_enemy=unit.is_visible_to_enemy
            )
        
        # Reference objects (they don't change much)
        new_state.objects = state.objects
        
        return new_state
    
    def _hash_state(self, state: GameState, is_maximizing: bool) -> str:
        """Create a hash of the game state for transposition table."""
        unit_s = state.units.get("S")
        unit_i = state.units.get("I")
        
        if not unit_s or not unit_i:
            return ""
        
        # Discretize positions for hashing
        def disc(v: float) -> int:
            return int(v / 2)
        
        parts = [
            str(is_maximizing),
            f"{disc(unit_s.position.x)},{disc(unit_s.position.z)}",
            f"{int(unit_s.health/10)}",
            f"{int(unit_s.energy/20)}",
            str(unit_s.is_in_cover),
            f"{disc(unit_i.position.x)},{disc(unit_i.position.z)}",
            f"{int(unit_i.health/10)}",
            f"{int(unit_i.energy/20)}",
        ]
        
        return "|".join(parts)
    
    def clear_cache(self) -> None:
        """Clear the transposition table."""
        self.transposition_table.clear()
