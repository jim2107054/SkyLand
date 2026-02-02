"""
Physics engine for the Sky Island Combat Simulation.
Handles movement, collision, gravity, and line-of-sight calculations.
"""
import math
from typing import List, Optional, Tuple
from models import Vector3, Unit, EnvironmentObject, ObjectType, GameState
from config import GAME_CONFIG


class PhysicsEngine:
    """Handles all physics calculations."""
    
    def __init__(self):
        self.gravity = GAME_CONFIG.GRAVITY
        self.friction = GAME_CONFIG.FRICTION
        self.max_velocity = GAME_CONFIG.MAX_VELOCITY
    
    def update_unit_physics(self, unit: Unit, dt: float, game_state: GameState) -> None:
        """Update unit physics for a time step."""
        if not unit.is_alive:
            return
        
        # Apply gravity if not on ground
        ground_height = self._get_ground_height(unit.position, game_state)
        if unit.position.y > ground_height + 0.1:
            unit.velocity.y -= self.gravity * dt
        else:
            unit.position.y = ground_height
            unit.velocity.y = 0
        
        # Apply friction
        unit.velocity.x *= (1 - self.friction * dt)
        unit.velocity.z *= (1 - self.friction * dt)
        
        # Clamp velocity
        speed = math.sqrt(unit.velocity.x**2 + unit.velocity.z**2)
        if speed > self.max_velocity:
            scale = self.max_velocity / speed
            unit.velocity.x *= scale
            unit.velocity.z *= scale
        
        # Calculate new position
        new_position = Vector3(
            unit.position.x + unit.velocity.x * dt,
            unit.position.y + unit.velocity.y * dt,
            unit.position.z + unit.velocity.z * dt
        )
        
        # Check collision and adjust
        if not self._check_collision(new_position, unit, game_state):
            unit.position = new_position
        else:
            # Slide along walls
            new_x = Vector3(new_position.x, unit.position.y, unit.position.z)
            new_z = Vector3(unit.position.x, unit.position.y, new_position.z)
            
            if not self._check_collision(new_x, unit, game_state):
                unit.position.x = new_position.x
                unit.velocity.z = 0
            elif not self._check_collision(new_z, unit, game_state):
                unit.position.z = new_position.z
                unit.velocity.x = 0
            else:
                unit.velocity = Vector3(0, unit.velocity.y, 0)
        
        # Keep within world bounds
        world_size = GAME_CONFIG.WORLD_SIZE
        unit.position.x = max(-world_size[0]/2, min(world_size[0]/2, unit.position.x))
        unit.position.z = max(-world_size[2]/2, min(world_size[2]/2, unit.position.z))
    
    def _get_ground_height(self, position: Vector3, game_state: GameState) -> float:
        """Get the ground height at a position."""
        # Simple heightmap - could be expanded for terrain
        base_height = 0.0
        
        # Check for objects that provide elevated surfaces
        for obj in game_state.objects.values():
            if obj.object_type in [ObjectType.ROCK, ObjectType.CRATE]:
                if self._point_in_object_xz(position, obj):
                    obj_top = obj.position.y + obj.scale.y
                    if obj_top > base_height:
                        base_height = obj_top
        
        return base_height
    
    def _point_in_object_xz(self, point: Vector3, obj: EnvironmentObject) -> bool:
        """Check if point is within object bounds in XZ plane."""
        half_scale = obj.scale * 0.5
        return (
            abs(point.x - obj.position.x) < half_scale.x and
            abs(point.z - obj.position.z) < half_scale.z
        )
    
    def _check_collision(self, position: Vector3, unit: Unit, game_state: GameState) -> bool:
        """Check if position collides with any obstacle."""
        unit_radius = 0.5  # Unit collision radius
        
        for obj in game_state.objects.values():
            if not obj.blocks_movement:
                continue
            
            # Skip open doors
            if obj.object_type == ObjectType.DOOR and obj.door_progress > 0.7:
                continue
            
            # AABB collision check with margin
            half_scale = obj.scale * 0.5
            if (
                position.x + unit_radius > obj.position.x - half_scale.x and
                position.x - unit_radius < obj.position.x + half_scale.x and
                position.z + unit_radius > obj.position.z - half_scale.z and
                position.z - unit_radius < obj.position.z + half_scale.z and
                position.y < obj.position.y + obj.scale.y and
                position.y + 2.0 > obj.position.y  # Unit height ~2m
            ):
                return True
        
        return False
    
    def check_line_of_sight(
        self, 
        start: Vector3, 
        end: Vector3, 
        game_state: GameState,
        ignore_windows: bool = False
    ) -> Tuple[bool, Optional[EnvironmentObject]]:
        """
        Check if there's a clear line of sight between two points.
        Returns (has_los, blocking_object).
        """
        direction = end - start
        distance = direction.magnitude()
        if distance == 0:
            return True, None
        
        direction = direction.normalized()
        step_size = 0.5
        steps = int(distance / step_size) + 1
        
        for i in range(steps):
            check_point = start + direction * (i * step_size)
            
            for obj in game_state.objects.values():
                if not obj.blocks_vision:
                    continue
                
                # Windows allow vision
                if obj.object_type == ObjectType.WINDOW and not ignore_windows:
                    continue
                
                # Open doors don't block
                if obj.object_type == ObjectType.DOOR and obj.door_progress > 0.5:
                    continue
                
                # Trees partially block (check random factor or use partial)
                if obj.object_type == ObjectType.TREE:
                    # Trees have gaps
                    if self._point_in_tree_foliage(check_point, obj):
                        # 50% chance to block in foliage
                        continue
                
                # Check if point is inside object
                half_scale = obj.scale * 0.5
                if (
                    abs(check_point.x - obj.position.x) < half_scale.x and
                    abs(check_point.z - obj.position.z) < half_scale.z and
                    check_point.y > obj.position.y and
                    check_point.y < obj.position.y + obj.scale.y
                ):
                    return False, obj
        
        return True, None
    
    def _point_in_tree_foliage(self, point: Vector3, tree: EnvironmentObject) -> bool:
        """Check if point is in tree foliage area."""
        foliage_height = tree.position.y + tree.scale.y * 0.4
        foliage_radius = tree.scale.x * 0.6
        
        if point.y > foliage_height:
            dist_xz = math.sqrt(
                (point.x - tree.position.x)**2 + 
                (point.z - tree.position.z)**2
            )
            return dist_xz < foliage_radius
        return False
    
    def calculate_cover_value(
        self, 
        unit_position: Vector3, 
        threat_direction: Vector3,
        game_state: GameState
    ) -> float:
        """Calculate how much cover a position provides against a threat direction."""
        total_cover = 0.0
        check_distance = 3.0  # Check within 3 meters
        
        # Normalize threat direction
        threat_dir = threat_direction.normalized()
        
        for obj in game_state.objects.values():
            if obj.provides_cover <= 0:
                continue
            
            # Check if object is between unit and threat
            to_obj = obj.position - unit_position
            dist = to_obj.magnitude()
            
            if dist > check_distance:
                continue
            
            to_obj_norm = to_obj.normalized()
            
            # Object should be roughly in the direction of threat
            dot = to_obj_norm.dot(threat_dir)
            if dot > 0.3:  # Object is between us and threat
                # Calculate cover contribution
                cover_factor = obj.provides_cover * (1 - dist / check_distance)
                total_cover += cover_factor * dot
        
        return min(1.0, total_cover)
    
    def calculate_movement_cost(
        self, 
        start: Vector3, 
        end: Vector3, 
        game_state: GameState
    ) -> float:
        """Calculate the energy/time cost of movement."""
        base_cost = start.distance_to(end) * GAME_CONFIG.MOVE_ENERGY_COST / 5.0
        
        # Add cost for difficult terrain
        for obj in game_state.objects.values():
            if obj.object_type == ObjectType.TREE:
                # Check if path goes through tree
                dist_to_tree = self._distance_to_line(obj.position, start, end)
                if dist_to_tree < obj.scale.x:
                    base_cost *= 1.5  # 50% more costly through trees
        
        return base_cost
    
    def _distance_to_line(
        self, 
        point: Vector3, 
        line_start: Vector3, 
        line_end: Vector3
    ) -> float:
        """Calculate distance from point to line segment."""
        line_vec = line_end - line_start
        point_vec = point - line_start
        
        line_len = line_vec.magnitude()
        if line_len == 0:
            return point_vec.magnitude()
        
        line_unit = line_vec.normalized()
        proj_length = point_vec.dot(line_unit)
        proj_length = max(0, min(line_len, proj_length))
        
        closest_point = line_start + line_unit * proj_length
        return point.distance_to(closest_point)
    
    def propagate_sound(
        self, 
        source: Vector3, 
        intensity: float, 
        game_state: GameState
    ) -> List[Tuple[Vector3, float]]:
        """Propagate sound through the environment."""
        heard_at = []
        max_range = GAME_CONFIG.SOUND_PROPAGATION_RANGE
        
        for unit in game_state.units.values():
            if not unit.is_alive:
                continue
            
            distance = source.distance_to(unit.position)
            if distance > max_range:
                continue
            
            # Check for sound blocking objects
            attenuation = 1.0
            has_los, blocking_obj = self.check_line_of_sight(
                source, unit.position, game_state, ignore_windows=True
            )
            
            if not has_los and blocking_obj:
                if blocking_obj.blocks_sound:
                    attenuation = 0.3  # Walls reduce sound significantly
                else:
                    attenuation = 0.7
            
            # Distance attenuation
            final_intensity = intensity * attenuation * (1 - distance / max_range)
            
            if final_intensity > 0.1:
                heard_at.append((unit.position, final_intensity))
        
        return heard_at
    
    def apply_attack_physics(
        self, 
        attacker: Unit, 
        target: Unit, 
        is_melee: bool,
        game_state: GameState
    ) -> Tuple[float, bool]:
        """
        Calculate attack damage considering physics.
        Returns (damage, hit_success).
        """
        distance = attacker.position.distance_to(target.position)
        
        if is_melee:
            if distance > GAME_CONFIG.MELEE_RANGE:
                return 0, False
            
            # Melee always hits if in range
            damage = GAME_CONFIG.MELEE_DAMAGE
            return damage, True
        else:
            # Ranged attack
            if distance > GAME_CONFIG.BASE_ATTACK_RANGE:
                return 0, False
            
            # Check line of sight
            has_los, _ = self.check_line_of_sight(
                attacker.position + Vector3(0, 1.5, 0),  # Eye height
                target.position + Vector3(0, 1, 0),  # Center mass
                game_state
            )
            
            if not has_los:
                return 0, False
            
            # Calculate hit probability and damage
            base_damage = GAME_CONFIG.BASE_ATTACK_DAMAGE
            
            # Distance penalty
            distance_factor = 1 - (distance / GAME_CONFIG.BASE_ATTACK_RANGE) * 0.3
            
            # Cover reduction
            if target.is_in_cover:
                cover_factor = 0.5  # 50% damage reduction in cover
            else:
                cover_factor = 1.0
            
            damage = base_damage * distance_factor * cover_factor
            return damage, True


# Global physics engine instance
physics_engine = PhysicsEngine()
