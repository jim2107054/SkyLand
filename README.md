# Sky Island Combat Simulation

An AI-vs-AI 3D combat simulation featuring two autonomous combat research units competing on a weathered sky-island research outpost. Built with Three.js for rendering and Python for all game logic and artificial intelligence.

## 🌍 Overview

This simulation presents a believable physical world where two AI agents engage in tactical combat:

- **Unit S (Strategist)** — Uses Minimax with Alpha-Beta Pruning for long-term strategic planning
- **Unit I (Instinct)** — Uses reactive, non-optimal decision making for short-term reactions

The environment includes realistic physics, line-of-sight mechanics, cover systems, and environmental interactions.

## 🏗️ Project Structure

```
game4/
├── backend/                    # Python FastAPI server
│   ├── ai/                     # AI agent implementations
│   │   ├── __init__.py
│   │   ├── base_ai.py          # Base AI interface
│   │   ├── strategic_ai.py     # Minimax AI (Unit S)
│   │   └── instinct_ai.py      # Reactive AI (Unit I)
│   ├── config.py               # Game configuration
│   ├── models.py               # Data models
│   ├── physics.py              # Physics engine
│   ├── perception.py           # AI perception system
│   ├── scoring.py              # Scoring system
│   ├── world_generator.py      # Environment generation
│   ├── simulation.py           # Game simulation engine
│   ├── websocket_schema.py     # WebSocket message schemas
│   ├── server.py               # FastAPI server
│   └── requirements.txt        # Python dependencies
│
├── frontend/                   # Three.js client
│   ├── index.html              # Main HTML page
│   └── js/
│       ├── main.js             # Entry point
│       ├── websocket.js        # WebSocket client
│       ├── world.js            # World renderer
│       ├── units.js            # Unit renderer
│       ├── effects.js          # Visual effects
│       └── ui.js               # UI manager
│
├── README.md                   # This file
├── ARCHITECTURE.md             # Technical architecture
└── AI_DESIGN.md                # AI decision-making explanation
```

## 🚀 Quick Start

### Prerequisites

- Python 3.10 or higher
- A modern web browser with WebGL support

### Installation

1. **Clone or download the project**

2. **Set up Python environment**
   ```bash
   cd game4/backend
   python -m venv venv
   
   # Windows
   venv\Scripts\activate
   
   # macOS/Linux
   source venv/bin/activate
   
   pip install -r requirements.txt
   ```

3. **Start the server**
   ```bash
   python server.py
   ```
   
   The server will start at `http://localhost:8000`

4. **Open the game**
   
   Open your browser and navigate to `http://localhost:8000`

### Alternative: Serve Frontend Separately

If you prefer to serve the frontend separately:

1. Start the Python backend:
   ```bash
   cd backend
   python server.py
   ```

2. Serve the frontend with any static file server:
   ```bash
   cd frontend
   python -m http.server 3000
   ```
   
   Then open `http://localhost:3000` and ensure the WebSocket connects to port 8000.

## 🎮 Game Controls

| Control | Action |
|---------|--------|
| **Mouse Drag** | Rotate camera |
| **Scroll** | Zoom in/out |
| **Pause Button** | Pause/Resume simulation |
| **Reset Button** | Start new simulation |
| **Speed Slider** | Adjust simulation speed (0.5x - 3x) |

## 🧱 Environment Elements

| Element | Visual Effect | Gameplay Effect |
|---------|---------------|-----------------|
| **Walls** | Stone with weathering | Block movement, vision, reduce damage |
| **Doors** | Rusty metal, animate open/close | Can be opened/closed, block when shut |
| **Windows** | Broken glass frames | Allow vision, block movement |
| **Trees** | Swaying foliage | Partial cover, slow movement |
| **Rocks** | Natural formations | Full cover, block movement |
| **Crates** | Wooden boxes | Destructible cover |
| **Birds** | Flying flock | Scatter when combat occurs |

## 📊 Scoring System

Score represents combat effectiveness, not arcade points:

| Action | Score Effect |
|--------|--------------|
| Taking high ground | +5 per turn |
| Maintaining cover | +2 per turn |
| Successful attack | +damage × 0.5 |
| Neutralizing opponent | +100 |
| Wasted energy/time | -5 |
| Reckless exposure | -3 per turn |

## 🧠 AI Decision Making

### Unit S — Strategic AI

Uses **Minimax with Alpha-Beta Pruning** to plan several turns ahead:

1. Generates all possible actions
2. Simulates future states for each action
3. Evaluates positions considering:
   - Health advantage
   - Score differential
   - Cover availability
   - Position evaluation (high ground, distance)
   - Energy management
4. Prunes unpromising branches with alpha-beta
5. Selects action with highest expected value

**Depth**: 4 moves ahead (configurable)

### Unit I — Instinct AI

Uses **Reactive Decision Making** based on immediate situation:

1. Evaluates current emotional state (panic, normal, overconfident)
2. Scores actions based on immediate rewards:
   - Nearby enemies
   - Potential damage
   - Simple cover assessment
3. Has 20% chance of impulsive (suboptimal) decisions
4. Prioritizes aggressive actions when confident

## 📡 WebSocket API

### Client → Server Messages

| Type | Data | Description |
|------|------|-------------|
| `start_game` | - | Start the simulation |
| `pause_game` | - | Pause simulation |
| `resume_game` | - | Resume simulation |
| `set_speed` | `{ speed: number }` | Set simulation speed |
| `reset_game` | - | Reset to initial state |
| `get_state` | - | Request current state |

### Server → Client Messages

| Type | Data | Description |
|------|------|-------------|
| `init` | `{ state, config }` | Initial game state |
| `state_update` | `{ state }` | State changed |
| `action_start` | `{ action, phase }` | Action beginning |
| `action_end` | `{ action, phase }` | Action completed |
| `game_end` | `{ winner, analysis }` | Game finished |
| `error` | `{ message, code }` | Error occurred |

## ⚙️ Configuration

Edit `backend/config.py` to adjust:

```python
# Game settings
MAX_TURNS = 100
TURN_DURATION = 2.0

# Combat
BASE_ATTACK_DAMAGE = 20.0
BASE_ATTACK_RANGE = 15.0
MELEE_DAMAGE = 35.0

# AI settings
MINIMAX_DEPTH = 4
INSTINCT_IMPULSIVE_CHANCE = 0.2
```

## 🛠️ Development

### Adding New Environment Objects

1. Add new `ObjectType` in `backend/models.py`
2. Create generation logic in `backend/world_generator.py`
3. Add Three.js mesh creation in `frontend/js/world.js`

### Modifying AI Behavior

1. Strategic AI: Adjust weights in `ai/strategic_ai.py`
2. Instinct AI: Modify scoring in `ai/instinct_ai.py`
3. Both: Extend `BaseAI` for new action types

### Adding Visual Effects

Add new effects in `frontend/js/effects.js`:
- `createMuzzleFlash()` - Weapon fire
- `createProjectile()` - Ranged attack projectile
- `createImpact()` - Hit/miss effects

## 📝 License

This project is for educational and demonstration purposes.

## 🙏 Credits

- **Three.js** - 3D rendering engine
- **FastAPI** - Python web framework
- **uvicorn** - ASGI server
