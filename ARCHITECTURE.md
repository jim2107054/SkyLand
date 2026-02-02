# Technical Architecture

## System Overview

The Sky Island Combat Simulation follows a strict client-server architecture where **Python is the authoritative source of truth** for all game logic, and **Three.js handles visualization only**.

```
┌─────────────────────────────────────────────────────────────────┐
│                        Frontend (Three.js)                       │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌────────────┐ │
│  │   World     │ │   Units     │ │   Effects   │ │    UI      │ │
│  │  Renderer   │ │  Renderer   │ │  Manager    │ │  Manager   │ │
│  └─────────────┘ └─────────────┘ └─────────────┘ └────────────┘ │
│                           │                                      │
│                    ┌──────┴──────┐                              │
│                    │  WebSocket  │                              │
│                    │   Client    │                              │
│                    └──────┬──────┘                              │
└───────────────────────────┼─────────────────────────────────────┘
                            │ WebSocket (JSON)
                            │
┌───────────────────────────┼─────────────────────────────────────┐
│                    ┌──────┴──────┐                              │
│                    │   FastAPI   │                              │
│                    │   Server    │                              │
│                    └──────┬──────┘                              │
│                           │                                      │
│  ┌────────────────────────┴───────────────────────────────────┐ │
│  │                    Game Simulation                          │ │
│  │  ┌─────────────┐ ┌─────────────┐ ┌─────────────────────┐   │ │
│  │  │   Physics   │ │  Perception │ │      Scoring        │   │ │
│  │  │   Engine    │ │   System    │ │      System         │   │ │
│  │  └─────────────┘ └─────────────┘ └─────────────────────┘   │ │
│  │                                                             │ │
│  │  ┌─────────────────────────────────────────────────────┐   │ │
│  │  │                    AI Agents                         │   │ │
│  │  │  ┌──────────────────┐  ┌──────────────────────────┐ │   │ │
│  │  │  │  Strategic AI    │  │     Instinct AI          │ │   │ │
│  │  │  │  (Minimax+α-β)   │  │  (Reactive/Impulsive)    │ │   │ │
│  │  │  └──────────────────┘  └──────────────────────────┘ │   │ │
│  │  └─────────────────────────────────────────────────────┘   │ │
│  └────────────────────────────────────────────────────────────┘ │
│                        Backend (Python)                          │
└─────────────────────────────────────────────────────────────────┘
```

## Data Flow

### 1. Game Initialization

```
Client connects → Server creates GameState → Server sends init message
                                          → Client creates 3D world
                                          → Client renders initial state
```

### 2. Turn Execution

```
1. Simulation determines current unit
2. Perception system gathers what unit can see/hear
3. AI agent receives perception data
4. AI evaluates options and selects action
5. Simulation executes action with physics
6. Scoring system updates scores
7. Server broadcasts state update to clients
8. Client interpolates visual state
9. Turn switches to other unit
```

### 3. State Synchronization

The server maintains authoritative state and broadcasts updates:

```python
GameState:
  - turn: int
  - current_unit: UnitType
  - phase: str
  - units: Dict[str, Unit]
  - objects: Dict[str, EnvironmentObject]
  - birds: List[Bird]
  - time_of_day: float
  - wind: Vector3, float
  - score_history: Dict
```

## Component Details

### Physics Engine (`physics.py`)

Handles all physical calculations:

- **Movement**: Velocity, acceleration, friction, gravity
- **Collision**: AABB detection with objects
- **Line of Sight**: Ray casting through environment
- **Sound Propagation**: Distance-based attenuation with blocking
- **Cover Calculation**: Threat direction analysis

```python
# Example: Line of sight check
def check_line_of_sight(start, end, game_state):
    direction = (end - start).normalized()
    steps = int(distance / step_size)
    
    for step in steps:
        point = start + direction * (step * step_size)
        for obj in game_state.objects:
            if obj.blocks_vision and point_in_object(point, obj):
                return False, obj
    
    return True, None
```

### Perception System (`perception.py`)

Determines what each AI can perceive:

- **Vision**: Field of view (120°), max range, line of sight
- **Enemy Tracking**: Visible enemy, last known position
- **Environment Awareness**: Visible objects, nearby cover
- **Sound Detection**: Combat sounds, movement sounds

### Scoring System (`scoring.py`)

Evaluates combat effectiveness continuously:

```python
def update_scores(game_state):
    for unit in units:
        score = 0
        score += high_ground_bonus(unit)
        score += cover_bonus(unit) if unit.is_in_cover
        score -= exposure_penalty(unit) if visible_and_exposed
        unit.score += score
```

### AI Base Class (`ai/base_ai.py`)

Shared functionality for both AI types:

- `get_available_actions()` - Generate valid actions
- `evaluate_state()` - Position/health evaluation
- `_get_move_targets()` - Valid movement positions
- `_get_cover_position()` - Calculate cover locations

### Strategic AI (`ai/strategic_ai.py`)

Minimax with Alpha-Beta Pruning:

```python
def minimax(state, depth, alpha, beta, is_maximizing):
    if terminal_state(state) or depth == 0:
        return evaluate(state)
    
    if is_maximizing:
        max_eval = -infinity
        for action in get_actions(state):
            eval = minimax(simulate(action), depth-1, alpha, beta, False)
            max_eval = max(max_eval, eval)
            alpha = max(alpha, eval)
            if beta <= alpha:
                break  # Prune
        return max_eval
    else:
        # Minimizing player
        ...
```

**Key Features**:
- Transposition table for repeated states
- Move ordering for better pruning
- State simulation without side effects

### Instinct AI (`ai/instinct_ai.py`)

Reactive decision-making:

```python
def decide_action(state, perception):
    emotional_state = get_emotional_state(unit)
    
    if random() < impulsive_chance:
        return random_action()
    
    if emotional_state == "panic":
        return flee_or_cover()
    elif emotional_state == "overconfident":
        return aggressive_action()
    else:
        return score_based_selection()
```

**Emotional States**:
- `panic`: Health < 30, prioritize survival
- `normal`: Balanced decision-making
- `overconfident`: Health > 70, aggressive

## Frontend Architecture

### World Renderer (`world.js`)

Creates and updates 3D environment:

- Sky dome with gradient shader
- Island geometry with terrain details
- Environment objects (walls, doors, trees)
- Ambient life (birds with flock behavior)
- Cloud layer below island
- Dynamic lighting based on time of day

### Unit Renderer (`units.js`)

Manages combat unit visuals:

- Robotic unit model with armor plates
- Walk cycle animation (leg/arm swing)
- Attack animations (weapon raise/fire)
- Death animation (fall and fade)
- Health/energy bars (billboard sprites)
- Cover indicator ring

### Effects Manager (`effects.js`)

Visual feedback for actions:

- Muzzle flash with point light
- Projectile with motion trail
- Impact particles and flash
- Damage numbers (floating text)
- Action lines (movement/attack paths)

### UI Manager (`ui.js`)

Handles all DOM-based UI:

- Intro story sequence
- HUD (health bars, scores)
- Turn indicator
- Action notifications
- End screen with analysis
- Control buttons

## Message Protocol

### WebSocket Message Format

```typescript
interface Message {
    type: MessageType;
    data?: any;
}

type MessageType = 
    // Client → Server
    | 'start_game'
    | 'pause_game'
    | 'resume_game'
    | 'set_speed'
    | 'reset_game'
    | 'get_state'
    // Server → Client
    | 'init'
    | 'state_update'
    | 'action_start'
    | 'action_end'
    | 'game_end'
    | 'error';
```

### State Update Structure

```typescript
interface GameState {
    turn: number;
    currentUnit: 'S' | 'I';
    phase: 'intro' | 'playing' | 'ended';
    units: Record<string, Unit>;
    objects: Record<string, EnvironmentObject>;
    birds: Bird[];
    timeOfDay: number;
    windDirection: Vector3;
    windStrength: number;
    winner?: string;
    scoreHistory: Record<string, number[]>;
}
```

## Performance Considerations

### Backend Optimizations

1. **Transposition Table**: Cache evaluated states
2. **Move Ordering**: Evaluate promising moves first
3. **Depth Limiting**: Configurable search depth
4. **State Copying**: Efficient shallow copies where safe

### Frontend Optimizations

1. **Object Pooling**: Reuse particle objects
2. **LOD**: Simplified geometry for distant objects
3. **Frustum Culling**: Three.js automatic
4. **Shadow Maps**: Limited resolution (2048)
5. **Fog**: Limit draw distance naturally

## Extensibility Points

### Adding New Actions

1. Add `ActionType` enum value
2. Implement in `BaseAI.get_available_actions()`
3. Add execution in `Simulation._execute_action()`
4. Add visual effect in `EffectsManager`

### Adding New AI Algorithms

1. Extend `BaseAI` class
2. Implement `decide_action()` method
3. Register in `Simulation.__init__()`

### Adding New Environment Objects

1. Add `ObjectType` enum value
2. Create in `WorldGenerator`
3. Handle physics in `PhysicsEngine`
4. Render in `WorldRenderer.createObject()`
