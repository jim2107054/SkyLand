# AI Decision-Making Logic

This document explains how each AI agent makes decisions in the Sky Island Combat Simulation.

## Overview

The simulation features two distinct AI approaches:

| Unit | Algorithm | Planning Horizon | Behavior Style |
|------|-----------|------------------|----------------|
| **Unit S** | Minimax + α-β Pruning | 4+ moves ahead | Calculated, patient |
| **Unit I** | Reactive Scoring | Immediate | Aggressive, impulsive |

---

## Unit S — Strategic AI

### Algorithm: Minimax with Alpha-Beta Pruning

The Strategic AI uses game tree search to find optimal moves by considering future consequences.

### Decision Process

```
1. Generate all available actions
2. For each action:
   a. Simulate the resulting state
   b. Recursively evaluate opponent responses
   c. Evaluate own responses to opponent
   d. Continue to depth limit
3. Select action with highest minimax value
```

### Evaluation Function

The AI evaluates game states using weighted factors:

```python
def evaluate_state(unit, game_state):
    score = 0
    
    # Health advantage (weight: 1.0)
    health_diff = unit.health - enemy.health
    score += health_diff * 1.0
    
    # Score advantage (weight: 0.5)
    score_diff = unit.score - enemy.score
    score += score_diff * 0.5
    
    # Energy advantage (weight: 0.4)
    energy_diff = (unit.energy - enemy.energy) * 0.1
    score += energy_diff * 0.4
    
    # Cover bonus (weight: 0.6)
    if unit.is_in_cover:
        score += 20 * 0.6
    
    # Position evaluation
    score += evaluate_position(unit, enemy)
    
    return score
```

### Position Evaluation

```python
def evaluate_position(unit, enemy):
    score = 0
    
    # Height advantage
    height_diff = unit.position.y - enemy.position.y
    score += height_diff * 5
    
    # Cover from threat direction
    threat_dir = (enemy.position - unit.position).normalized()
    cover_value = calculate_cover(unit.position, threat_dir)
    score += cover_value * 30
    
    # Optimal combat distance (prefer ~60% of max range)
    distance = unit.position.distance_to(enemy.position)
    optimal = ATTACK_RANGE * 0.6
    distance_score = 1 - abs(distance - optimal) / optimal
    score += distance_score * 15
    
    return score
```

### Alpha-Beta Pruning

Prunes branches that cannot affect the final decision:

```python
def minimax(state, depth, alpha, beta, is_maximizing):
    if is_terminal(state) or depth == 0:
        return evaluate(state)
    
    if is_maximizing:
        max_eval = -∞
        for action in sorted_actions:  # Move ordering
            eval = minimax(simulate(action), depth-1, alpha, beta, False)
            max_eval = max(max_eval, eval)
            alpha = max(alpha, eval)
            if beta <= alpha:
                break  # β cutoff - opponent won't allow this
        return max_eval
    else:
        min_eval = +∞
        for action in opponent_actions:
            eval = minimax(simulate(action), depth-1, alpha, beta, True)
            min_eval = min(min_eval, eval)
            beta = min(beta, eval)
            if beta <= alpha:
                break  # α cutoff - we have better options
        return min_eval
```

### Move Ordering

Actions are pre-sorted by quick evaluation to maximize pruning:

```python
def quick_evaluate(action, unit, state, perception):
    score = 0
    
    if action.type == ATTACK:
        # Prioritize attacking low-health enemies
        score += 100 - enemy.health
    
    elif action.type == TAKE_COVER:
        # Higher priority if exposed
        if unit.is_visible_to_enemy:
            score += 60
    
    elif action.type == MOVE:
        # Evaluate new position's tactical value
        score += cover_at(action.target) * 40
        if in_attack_range(action.target, enemy):
            score += 20
    
    return score
```

### Transposition Table

Caches evaluated positions to avoid redundant computation:

```python
# State hash includes:
# - Discretized positions
# - Health ranges
# - Energy ranges
# - Cover status
# - Whose turn

state_hash = f"{disc(pos_s)}|{health_s//10}|{energy_s//20}|{in_cover_s}|{disc(pos_i)}|..."

if state_hash in cache and cache[state_hash].depth >= current_depth:
    return cache[state_hash].value
```

---

## Unit I — Instinct AI

### Algorithm: Reactive Scoring with Emotional States

The Instinct AI makes quick decisions based on immediate situation without deep planning.

### Decision Process

```
1. Determine emotional state based on health
2. Check for impulsive decision (20% chance)
3. Score all available actions based on immediate value
4. Select action (weighted random from top options)
```

### Emotional States

```python
def get_emotional_state(unit):
    if unit.health < 30:
        return "panic"      # Low health → survival priority
    elif unit.health > 70:
        return "overconfident"  # High health → aggressive
    else:
        return "normal"     # Balanced approach
```

### Panic Behavior

When health is critical, survival takes priority:

```python
def panic_decision(actions, unit, perception):
    # 1. Seek cover immediately
    cover_actions = [a for a in actions if a.type == TAKE_COVER]
    if cover_actions:
        return closest_cover(cover_actions)
    
    # 2. Flee from enemy
    if perception.visible_enemy:
        flee_actions = sorted(
            move_actions,
            key=lambda a: -distance_to_enemy(a.target)
        )
        return flee_actions[0]
    
    # 3. Last resort: attack
    return attack_actions[0] if attack_actions else wait()
```

### Overconfident Behavior

When health is high, aggression dominates:

```python
def aggressive_decision(actions, unit, perception):
    # 1. Attack if possible
    if attack_actions:
        melee = [a for a in attack_actions if a.type == MELEE]
        if melee:
            return melee[0]  # Prefer melee (risky but high damage)
        return attack_actions[0]
    
    # 2. Close distance to enemy
    if perception.visible_enemy:
        return closest_move_to_enemy(move_actions)
    
    # 3. Hunt using last known position
    return move_toward(unit.last_known_enemy_position)
```

### Normal Scoring

In normal state, actions are scored by immediate value:

```python
def score_action_immediate(action, unit, perception):
    score = 0
    
    if action.type == ATTACK:
        score += 50 * AGGRESSION  # Base attack value
        
        # Bonus for low-health targets
        enemy_health_factor = 1 - (enemy.health / 100)
        score += 30 * enemy_health_factor
        
        # Penalty for distance
        score -= distance_to_target * 0.5
    
    elif action.type == MELEE:
        score += 70 * AGGRESSION  # High melee value
        
        # Finishing blow bonus
        if enemy.health <= MELEE_DAMAGE:
            score += 50
    
    elif action.type == MOVE:
        # Prefer moving closer
        if closes_distance:
            score += 20 * AGGRESSION
        
        # Some cover consideration
        score += cover_at(target) * 15
    
    elif action.type == TAKE_COVER:
        score += 25 * (1 - AGGRESSION * 0.5)
        if unit.health < 50:
            score += 30  # More interested when hurt
    
    elif action.type == WAIT:
        score -= 20  # Instinct doesn't like waiting
        if unit.energy < 30:
            score += 15  # Unless regenerating
    
    return score
```

### Impulsive Decisions

20% of the time, Instinct makes random choices:

```python
def make_impulsive_decision(actions):
    # Filter out waiting (boring)
    active_actions = [a for a in actions if a.type != WAIT]
    
    if active_actions:
        return random.choice(active_actions)
    return random.choice(actions)
```

### Selection with Randomness

Even in normal mode, selection has variance:

```python
def select_with_randomness(scored_actions):
    # Take top 3 actions
    top_actions = sorted(scored_actions, reverse=True)[:3]
    
    # Convert scores to weights
    weights = [score + 50 for score, action in top_actions]
    total = sum(weights)
    weights = [w / total for w in weights]
    
    # Weighted random selection
    return weighted_random_choice(top_actions, weights)
```

---

## Comparison: Strategic vs Instinct

| Aspect | Unit S (Strategic) | Unit I (Instinct) |
|--------|-------------------|-------------------|
| **Planning** | 4 moves ahead | No lookahead |
| **Time** | Slower (tree search) | Fast (immediate) |
| **Cover Use** | Calculated position | Panic-driven |
| **Attack** | When advantageous | When possible |
| **Weakness** | Can be ambushed | Predictable patterns |
| **Strength** | Long-term advantage | Quick reactions |

---

## Perception System

Both AIs receive filtered perception data:

```python
class PerceptionData:
    visible_enemy: Unit or None      # Only if line-of-sight
    visible_objects: List[Object]    # Within vision range
    heard_sounds: List[Sound]        # Combat/movement sounds
    nearby_cover: List[Object]       # Cover within 15m
    high_ground_positions: List[Vec] # Elevated spots
    threat_direction: Vector3        # Direction to enemy
```

### Vision Rules

```python
def can_see_unit(observer, target):
    # Distance check
    if distance > MAX_VISION_RANGE:
        return False
    
    # Field of view (120°)
    dot = forward_dir.dot(to_target)
    if dot < 0 and distance > 5:
        return False  # Behind observer
    
    # Line of sight
    return check_line_of_sight(observer.eye, target.center)
```

---

## Emergent Behaviors

The AI designs lead to interesting emergent strategies:

### Strategic AI Patterns

- **Flanking**: Moves to positions with cover and attack angle
- **Patience**: Waits in cover for energy regeneration
- **Trap Setting**: Predicts opponent movement patterns
- **Retreat**: Withdraws when health disadvantaged

### Instinct AI Patterns

- **Rush**: Charges when confident
- **Panic Flee**: Erratic movement when hurt
- **Target Fixation**: Relentlessly pursues visible enemy
- **Surprise**: Impulsive decisions can catch Strategic off-guard

---

## Configuration

AI behavior can be tuned in `config.py`:

```python
class AIConfig:
    # Strategic AI
    MINIMAX_DEPTH = 4          # Search depth
    ALPHA_BETA_ENABLED = True  # Use pruning
    
    # Evaluation weights
    STRATEGIC_HEALTH_WEIGHT = 1.0
    STRATEGIC_POSITION_WEIGHT = 0.8
    STRATEGIC_COVER_WEIGHT = 0.6
    STRATEGIC_ENERGY_WEIGHT = 0.4
    
    # Instinct AI
    INSTINCT_IMPULSIVE_CHANCE = 0.2  # 20% random
    INSTINCT_AGGRESSION = 0.7        # Attack preference
    INSTINCT_REACTION_SPEED = 1.5    # Animation speed
```

---

## Testing AI Performance

To analyze AI decision quality:

1. **Review score_history** in game end analysis
2. **Track action efficiency** (successful vs wasted actions)
3. **Monitor health over time** (damage taken/dealt ratio)
4. **Compare win rates** across multiple simulations

The Strategic AI should win more consistently, but Instinct's unpredictability provides interesting variance.
