"""
Game simulation engine for the Sky Island Combat Simulation.
Orchestrates the game loop, AI turns, and state management.
"""
import asyncio
import time
from typing import Optional, Callable, List, Dict, Any
import random

from models import (
    GameState, Unit, UnitType, Action, ActionType, Vector3,
    ObjectType, DoorState
)
from world_generator import create_world
from physics import physics_engine
from perception import perception_system
from scoring import scoring_system
from ai import StrategicAI, InstinctAI
from config import GAME_CONFIG


class GameSimulation:
    """Main game simulation engine."""
    
    def __init__(self, seed: int = None):
        self.seed = seed if seed is not None else random.randint(0, 999999)
        self.game_state: Optional[GameState] = None
        
        # AI agents
        self.strategic_ai = StrategicAI()
        self.instinct_ai = InstinctAI()
        
        # Callbacks for frontend updates
        self.on_state_update: Optional[Callable] = None
        self.on_action: Optional[Callable] = None
        self.on_game_end: Optional[Callable] = None
        
        # Simulation control
        self.is_running = False
        self.is_paused = False
        self.simulation_speed = 1.0
        
        # Current action being animated
        self.current_action: Optional[Action] = None
        self.action_start_time: float = 0
    
    def initialize(self) -> GameState:
        """Initialize a new game."""
        self.game_state = create_world(self.seed)
        self.game_state.phase = "intro"
        
        # Clear AI caches
        self.strategic_ai.clear_cache()
        
        return self.game_state
    
    def start_simulation(self) -> None:
        """Start the autonomous simulation."""
        if self.game_state is None:
            self.initialize()
        
        self.game_state.phase = "playing"
        self.is_running = True
        self.is_paused = False
    
    def pause_simulation(self) -> None:
        """Pause the simulation."""
        self.is_paused = True
    
    def resume_simulation(self) -> None:
        """Resume the simulation."""
        self.is_paused = False
    
    def stop_simulation(self) -> None:
        """Stop the simulation."""
        self.is_running = False
    
    async def run_game_loop(self) -> None:
        """Main game loop - runs asynchronously."""
        if self.game_state is None:
            self.initialize()
        
        self.start_simulation()
        
        while self.is_running and self.game_state.phase == "playing":
            if self.is_paused:
                await asyncio.sleep(0.1)
                continue
            
            # Check win conditions
            if self._check_game_end():
                break
            
            # Execute current unit's turn
            await self._execute_turn()
            
            # Update game state
            self._update_game_state()
            
            # Notify frontend
            if self.on_state_update:
                await self.on_state_update(self.game_state)
            
            # Delay based on simulation speed
            await asyncio.sleep(GAME_CONFIG.ACTION_DELAY / self.simulation_speed)
        
        # Game ended
        if self.on_game_end:
            analysis = scoring_system.get_final_analysis(self.game_state)
            await self.on_game_end(analysis)
    
    async def _execute_turn(self) -> None:
        """Execute a single turn for the current unit."""
        current_unit_type = self.game_state.current_unit
        unit_id = current_unit_type.value
        unit = self.game_state.units.get(unit_id)
        
        if not unit or not unit.is_alive:
            self._switch_turn()
            return
        
        # Get perception for current unit
        perception = perception_system.get_perception(unit, self.game_state)
        
        # AI decides action
        if current_unit_type == UnitType.STRATEGIC:
            action = self.strategic_ai.decide_action(self.game_state, perception)
        else:
            action = self.instinct_ai.decide_action(self.game_state, perception)
        
        # Execute action
        await self._execute_action(action, unit)
        
        # Record action
        self.game_state.action_history.append(action)
        unit.last_action = action.action_type
        
        # Score the action
        success = self._was_action_successful(action)
        damage = self._get_action_damage(action)
        scoring_system.score_action(
            unit, action.action_type, success, damage, self.game_state
        )
        
        # Switch turn
        self._switch_turn()
    
    async def _execute_action(self, action: Action, unit: Unit) -> None:
        """Execute an action and animate it."""
        self.current_action = action
        self.action_start_time = time.time()
        
        # Notify frontend of action start
        if self.on_action:
            await self.on_action(action, "start")
        
        # Execute action effects
        if action.action_type == ActionType.MOVE:
            await self._execute_move(action, unit)
        
        elif action.action_type == ActionType.ATTACK:
            await self._execute_attack(action, unit, is_melee=False)
        
        elif action.action_type == ActionType.MELEE:
            await self._execute_attack(action, unit, is_melee=True)
        
        elif action.action_type == ActionType.TAKE_COVER:
            await self._execute_take_cover(action, unit)
        
        elif action.action_type == ActionType.OPEN_DOOR:
            await self._execute_door_action(action, unit, opening=True)
        
        elif action.action_type == ActionType.CLOSE_DOOR:
            await self._execute_door_action(action, unit, opening=False)
        
        elif action.action_type == ActionType.WAIT:
            await self._execute_wait(action, unit)
        
        # Notify frontend of action end
        if self.on_action:
            await self.on_action(action, "end")
        
        self.current_action = None
    
    async def _execute_move(self, action: Action, unit: Unit) -> None:
        """Execute movement action with physics."""
        if not action.target_position:
            return
        
        # Calculate movement
        direction = (action.target_position - unit.position).normalized()
        distance = unit.position.distance_to(action.target_position)
        
        # Apply velocity for smooth movement
        speed = GAME_CONFIG.MAX_VELOCITY
        unit.velocity = direction * speed
        
        # Update rotation to face movement direction
        unit.rotation = -math.atan2(direction.x, direction.z)
        
        # Deduct energy
        unit.energy -= action.energy_cost
        
        # Simulate movement over time
        steps = int(action.duration * 10)
        dt = action.duration / steps
        
        for _ in range(steps):
            physics_engine.update_unit_physics(unit, dt, self.game_state)
            
            # Check if reached target
            if unit.position.distance_to(action.target_position) < 0.5:
                break
            
            await asyncio.sleep(dt / self.simulation_speed)
        
        # Snap to target
        unit.position = action.target_position
        unit.velocity = Vector3(0, 0, 0)
        unit.is_in_cover = False
        
        # Generate movement sound
        perception_system.register_sound_event(
            unit.position, 0.4, self.game_state
        )
    
    async def _execute_attack(
        self, 
        action: Action, 
        unit: Unit, 
        is_melee: bool
    ) -> None:
        """Execute attack action."""
        if not action.target_id:
            return
        
        target = self.game_state.units.get(action.target_id)
        if not target or not target.is_alive:
            return
        
        # Rotate to face target
        direction = (target.position - unit.position).normalized()
        unit.rotation = -math.atan2(direction.x, direction.z)
        
        # Deduct energy
        unit.energy -= action.energy_cost
        
        # Calculate damage
        damage, hit = physics_engine.apply_attack_physics(
            unit, target, is_melee, self.game_state
        )
        
        # Wait for attack animation
        await asyncio.sleep(0.5 / self.simulation_speed)
        
        if hit:
            target.health -= damage
            
            # Check for kill
            if target.health <= 0:
                target.health = 0
                target.is_alive = False
            
            # Generate combat sound
            perception_system.register_sound_event(
                target.position, 0.8, self.game_state
            )
        
        # Set cooldown
        unit.attack_cooldown = GAME_CONFIG.ATTACK_COOLDOWN
        if is_melee:
            unit.attack_cooldown *= 0.5
        
        # Wait for recovery
        await asyncio.sleep(0.5 / self.simulation_speed)
    
    async def _execute_take_cover(self, action: Action, unit: Unit) -> None:
        """Execute take cover action."""
        if action.target_position:
            # Move to cover position first
            move_action = Action(
                action_type=ActionType.MOVE,
                unit_id=unit.id,
                target_position=action.target_position,
                duration=action.duration * 0.7,
                energy_cost=action.energy_cost
            )
            await self._execute_move(move_action, unit)
        
        # Get into cover
        unit.is_in_cover = True
        unit.cover_turns = 0
        
        await asyncio.sleep(0.3 / self.simulation_speed)
    
    async def _execute_door_action(
        self, 
        action: Action, 
        unit: Unit, 
        opening: bool
    ) -> None:
        """Execute door open/close action."""
        if not action.target_id:
            return
        
        door = self.game_state.objects.get(action.target_id)
        if not door or door.object_type != ObjectType.DOOR:
            return
        
        # Deduct energy
        unit.energy -= action.energy_cost
        
        # Animate door
        door.door_state = DoorState.OPENING if opening else DoorState.CLOSING
        
        steps = 20
        for i in range(steps):
            if opening:
                door.door_progress = (i + 1) / steps
            else:
                door.door_progress = 1 - (i + 1) / steps
            
            await asyncio.sleep(action.duration / steps / self.simulation_speed)
        
        door.door_state = DoorState.OPEN if opening else DoorState.CLOSED
        
        # Door sounds
        perception_system.register_sound_event(
            door.position, 0.5, self.game_state
        )
    
    async def _execute_wait(self, action: Action, unit: Unit) -> None:
        """Execute wait action."""
        # Regenerate energy
        unit.energy = min(
            unit.max_energy,
            unit.energy + GAME_CONFIG.ENERGY_REGEN_PER_TURN
        )
        
        await asyncio.sleep(action.duration / self.simulation_speed)
    
    def _was_action_successful(self, action: Action) -> bool:
        """Check if the last action was successful."""
        if action.action_type in [ActionType.ATTACK, ActionType.MELEE]:
            target = self.game_state.units.get(action.target_id)
            # Consider successful if target took damage
            return target is not None and (
                not target.is_alive or 
                target.health < target.max_health
            )
        return True
    
    def _get_action_damage(self, action: Action) -> float:
        """Get damage dealt by action."""
        if action.action_type == ActionType.ATTACK:
            return GAME_CONFIG.BASE_ATTACK_DAMAGE
        elif action.action_type == ActionType.MELEE:
            return GAME_CONFIG.MELEE_DAMAGE
        return 0
    
    def _switch_turn(self) -> None:
        """Switch to the next unit's turn."""
        if self.game_state.current_unit == UnitType.STRATEGIC:
            self.game_state.current_unit = UnitType.INSTINCT
        else:
            self.game_state.current_unit = UnitType.STRATEGIC
            self.game_state.turn += 1
        
        # Update cooldowns for next unit
        next_unit = self.game_state.units.get(
            self.game_state.current_unit.value
        )
        if next_unit and next_unit.attack_cooldown > 0:
            next_unit.attack_cooldown -= 1
        
        # Update scores
        scoring_system.update_scores(self.game_state)
        
        # Update environment
        self._update_environment()
    
    def _update_environment(self) -> None:
        """Update environmental elements."""
        # Update time of day
        self.game_state.time_of_day += 0.001
        if self.game_state.time_of_day > 1.0:
            self.game_state.time_of_day = 0.0
        
        # Update birds
        for bird in self.game_state.birds:
            if bird.is_scattered:
                bird.scatter_timer -= GAME_CONFIG.TURN_DURATION
                if bird.scatter_timer <= 0:
                    bird.is_scattered = False
                    bird.velocity = Vector3(
                        random.uniform(-1, 1),
                        0,
                        random.uniform(-1, 1)
                    )
            else:
                # Gentle circling behavior
                if bird.target_position is None or bird.position.distance_to(bird.target_position) < 2:
                    bird.target_position = Vector3(
                        random.uniform(-30, 30),
                        random.uniform(10, 25),
                        random.uniform(-30, 30)
                    )
                
                direction = (bird.target_position - bird.position).normalized()
                bird.velocity = direction * 2
            
            # Update position
            bird.position = bird.position + bird.velocity * 0.1
        
        # Slight wind variation
        self.game_state.wind_strength += random.uniform(-0.05, 0.05)
        self.game_state.wind_strength = max(0.1, min(0.7, self.game_state.wind_strength))
    
    def _update_game_state(self) -> None:
        """Update general game state each tick."""
        # Update physics for all units
        dt = 0.016  # ~60 FPS
        for unit in self.game_state.units.values():
            if unit.is_alive:
                physics_engine.update_unit_physics(unit, dt, self.game_state)
    
    def _check_game_end(self) -> bool:
        """Check if the game has ended."""
        unit_s = self.game_state.units.get("S")
        unit_i = self.game_state.units.get("I")
        
        # Check for unit death
        if not unit_s or not unit_s.is_alive:
            self.game_state.winner = "I"
            self.game_state.phase = "ended"
            return True
        
        if not unit_i or not unit_i.is_alive:
            self.game_state.winner = "S"
            self.game_state.phase = "ended"
            return True
        
        # Check turn limit
        if self.game_state.turn >= GAME_CONFIG.MAX_TURNS:
            # Winner by score
            if unit_s.score > unit_i.score:
                self.game_state.winner = "S"
            elif unit_i.score > unit_s.score:
                self.game_state.winner = "I"
            else:
                # Tie broken by health
                if unit_s.health > unit_i.health:
                    self.game_state.winner = "S"
                else:
                    self.game_state.winner = "I"
            
            self.game_state.phase = "ended"
            return True
        
        return False
    
    def get_state(self) -> Dict[str, Any]:
        """Get current game state as dictionary."""
        if self.game_state:
            return self.game_state.to_dict()
        return {}


# Need math import for rotation calculation
import math
