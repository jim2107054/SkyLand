"""
Scoring system for the Sky Island Combat Simulation.
Evaluates combat effectiveness using realistic metrics.
"""
from typing import Dict
from models import Unit, UnitType, GameState, ActionType, Vector3
from physics import physics_engine
from config import GAME_CONFIG


class ScoringSystem:
    """Handles all score calculations."""
    
    def __init__(self):
        self.config = GAME_CONFIG
    
    def update_scores(self, game_state: GameState) -> None:
        """Update scores for all units based on current state."""
        for unit_id, unit in game_state.units.items():
            if not unit.is_alive:
                continue
            
            turn_score = 0.0
            
            # High ground bonus
            turn_score += self._calculate_high_ground_bonus(unit, game_state)
            
            # Cover bonus
            if unit.is_in_cover:
                turn_score += self.config.COVER_BONUS_PER_TURN
                unit.cover_turns += 1
            
            # Exposure penalty
            if unit.is_visible_to_enemy and not unit.is_in_cover:
                turn_score += self.config.EXPOSURE_PENALTY
            
            # Energy efficiency
            if unit.energy < unit.max_energy * 0.2:
                turn_score += self.config.WASTED_ENERGY_PENALTY
            
            unit.score += turn_score
            
            # Record score history
            if unit_id not in game_state.score_history:
                game_state.score_history[unit_id] = []
            game_state.score_history[unit_id].append(unit.score)
    
    def _calculate_high_ground_bonus(
        self, 
        unit: Unit, 
        game_state: GameState
    ) -> float:
        """Calculate bonus for holding high ground."""
        ground_height = 0.0
        
        # Check if unit is elevated
        for obj in game_state.objects.values():
            if obj.object_type.value in ["rock", "crate"]:
                dist = unit.position.distance_to(obj.position)
                if dist < obj.scale.x:
                    obj_height = obj.position.y + obj.scale.y
                    if obj_height > ground_height:
                        ground_height = obj_height
        
        if unit.position.y > ground_height + 0.5:
            return self.config.HIGH_GROUND_BONUS
        
        return 0.0
    
    def score_action(
        self, 
        unit: Unit, 
        action_type: ActionType, 
        success: bool,
        damage_dealt: float = 0,
        game_state: GameState = None
    ) -> float:
        """Score an individual action."""
        score = 0.0
        
        if action_type == ActionType.ATTACK:
            if success:
                # Base score for successful attack
                score += damage_dealt * 0.5
                
                # Efficiency bonus for killing blow
                enemy_id = "I" if unit.unit_type == UnitType.STRATEGIC else "S"
                if game_state:
                    enemy = game_state.units.get(enemy_id)
                    if enemy and not enemy.is_alive:
                        score += self.config.NEUTRALIZE_BONUS
            else:
                # Penalty for wasted attack
                score += self.config.WASTED_ENERGY_PENALTY
        
        elif action_type == ActionType.MELEE:
            if success:
                score += damage_dealt * 0.7  # Melee is riskier, more reward
                
                enemy_id = "I" if unit.unit_type == UnitType.STRATEGIC else "S"
                if game_state:
                    enemy = game_state.units.get(enemy_id)
                    if enemy and not enemy.is_alive:
                        score += self.config.NEUTRALIZE_BONUS
            else:
                score += self.config.WASTED_ENERGY_PENALTY * 1.5
        
        elif action_type == ActionType.TAKE_COVER:
            if success:
                score += self.config.EFFICIENT_ACTION_BONUS * 0.5
        
        elif action_type == ActionType.MOVE:
            # Movement scored based on whether it improved position
            if game_state and success:
                # Check if moved toward cover or high ground
                cover_value = physics_engine.calculate_cover_value(
                    unit.position,
                    Vector3(0, 0, 1),  # Placeholder threat direction
                    game_state
                )
                if cover_value > 0.5:
                    score += self.config.EFFICIENT_ACTION_BONUS * 0.3
        
        elif action_type == ActionType.WAIT:
            # Waiting is only penalized if exposed
            if unit.is_visible_to_enemy:
                score += self.config.WASTED_ENERGY_PENALTY * 0.5
        
        unit.score += score
        return score
    
    def get_final_analysis(self, game_state: GameState) -> Dict:
        """Generate end-of-simulation analysis."""
        analysis = {
            "winner": game_state.winner,
            "totalTurns": game_state.turn,
            "units": {}
        }
        
        for unit_id, unit in game_state.units.items():
            unit_analysis = {
                "finalScore": unit.score,
                "finalHealth": unit.health,
                "isAlive": unit.is_alive,
                "scoreHistory": game_state.score_history.get(unit_id, []),
                "coverTurns": unit.cover_turns,
                "efficiency": self._calculate_efficiency(unit, game_state)
            }
            
            # Calculate decision efficiency
            unit_actions = [
                a for a in game_state.action_history 
                if a.unit_id == unit_id
            ]
            
            if unit_actions:
                attack_actions = [
                    a for a in unit_actions 
                    if a.action_type in [ActionType.ATTACK, ActionType.MELEE]
                ]
                successful_attacks = len([
                    a for a in attack_actions
                    # In a real implementation, we'd track success
                ])
                
                unit_analysis["totalActions"] = len(unit_actions)
                unit_analysis["attackActions"] = len(attack_actions)
            
            analysis["units"][unit_id] = unit_analysis
        
        return analysis
    
    def _calculate_efficiency(self, unit: Unit, game_state: GameState) -> float:
        """Calculate overall decision efficiency for a unit."""
        if game_state.turn == 0:
            return 1.0
        
        # Efficiency = score per turn, normalized
        efficiency = unit.score / game_state.turn
        
        # Adjust for survival
        if unit.is_alive:
            efficiency *= (unit.health / unit.max_health + 1) / 2
        else:
            efficiency *= 0.5
        
        return efficiency


# Global scoring system instance
scoring_system = ScoringSystem()
