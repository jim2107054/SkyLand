/**
 * Main entry point for Sky Island Combat Simulation
 * Initializes Three.js scene and connects all components
 */
class Game {
    constructor() {
        // Three.js components
        this.scene = null;
        this.camera = null;
        this.renderer = null;
        this.controls = null;
        
        // Game components
        this.worldRenderer = null;
        this.unitRenderer = null;
        this.effectsManager = null;
        this.uiManager = null;
        this.websocket = null;
        
        // Game state
        this.gameState = null;
        this.config = null;
        this.isRunning = false;
        
        // Animation
        this.clock = new THREE.Clock();
        this.lastTime = 0;
        
        this.init();
    }

    init() {
        this.initThreeJS();
        this.initComponents();
        this.initWebSocket();
        this.animate();
    }

    initThreeJS() {
        // Scene
        this.scene = new THREE.Scene();
        this.scene.fog = new THREE.FogExp2(0x88aacc, 0.008);
        
        // Camera
        this.camera = new THREE.PerspectiveCamera(
            60,
            window.innerWidth / window.innerHeight,
            0.1,
            1000
        );
        this.camera.position.set(50, 40, 50);
        this.camera.lookAt(0, 0, 0);
        
        // Renderer
        this.renderer = new THREE.WebGLRenderer({
            antialias: true,
            alpha: true
        });
        this.renderer.setSize(window.innerWidth, window.innerHeight);
        this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
        this.renderer.shadowMap.enabled = true;
        this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
        this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
        this.renderer.toneMappingExposure = 1.0;
        
        const container = document.getElementById('canvas-container');
        container.appendChild(this.renderer.domElement);
        
        // Orbit Controls
        this.controls = new THREE.OrbitControls(this.camera, this.renderer.domElement);
        this.controls.enableDamping = true;
        this.controls.dampingFactor = 0.05;
        this.controls.minDistance = 20;
        this.controls.maxDistance = 150;
        this.controls.maxPolarAngle = Math.PI / 2 - 0.1;
        this.controls.target.set(0, 0, 0);
        
        // Window resize handler
        window.addEventListener('resize', () => this.onWindowResize());
    }

    initComponents() {
        // World renderer
        this.worldRenderer = new WorldRenderer(this.scene);
        
        // Unit renderer
        this.unitRenderer = new UnitRenderer(this.scene);
        
        // Effects manager
        this.effectsManager = new EffectsManager(this.scene);
        
        // UI manager
        this.uiManager = new UIManager();
        
        // Set up UI callbacks
        this.uiManager.onSpeedChange = (speed) => {
            if (this.websocket) {
                this.websocket.setSpeed(speed);
            }
        };
        
        this.uiManager.onPauseToggle = (isPaused) => {
            if (this.websocket) {
                if (isPaused) {
                    this.websocket.pauseGame();
                } else {
                    this.websocket.resumeGame();
                }
            }
        };
        
        this.uiManager.onReset = () => {
            this.resetGame();
        };
    }

    initWebSocket() {
        this.websocket = new GameWebSocket();
        
        this.websocket.onConnect = () => {
            console.log('Connected to game server');
            this.uiManager.hideLoading();
        };
        
        this.websocket.onDisconnect = () => {
            console.log('Disconnected from game server');
            this.uiManager.showLoading();
        };
        
        this.websocket.onInit = (state, config) => {
            console.log('Game initialized', state);
            this.gameState = state;
            this.config = config;
            
            // Create world
            this.worldRenderer.createWorld(state, config);
            
            // Create units
            this.unitRenderer.createUnits(state.units);
            
            // Update UI
            this.uiManager.updateHUD(state);
            
            // Start intro sequence
            this.startIntro();
        };
        
        this.websocket.onStateUpdate = (state) => {
            this.gameState = state;
            this.uiManager.updateHUD(state);
        };
        
        this.websocket.onActionStart = (action) => {
            console.log('Action started:', action);
            this.uiManager.showActionNotification(action);
            
            // Trigger visual effects
            this.effectsManager.onActionStart(action, this.unitRenderer.units);
            
            // Trigger unit attack animation
            if (action.actionType === 'attack' || action.actionType === 'melee') {
                this.unitRenderer.triggerAttackAnimation(
                    action.unitId,
                    action.targetPosition
                );
            }
            
            // Focus camera on action
            this.focusOnAction(action);
        };
        
        this.websocket.onActionEnd = (action) => {
            console.log('Action ended:', action);
        };
        
        this.websocket.onGameEnd = (winner, analysis) => {
            console.log('Game ended. Winner:', winner);
            this.isRunning = false;
            this.uiManager.showEndScreen(winner, analysis);
        };
        
        this.websocket.onError = (error) => {
            console.error('WebSocket error:', error);
        };
        
        // Connect to server
        // Try local first, then fall back to production
        const wsUrl = window.location.hostname === 'localhost' || 
                      window.location.hostname === '127.0.0.1'
            ? 'ws://localhost:8000/ws'
            : `wss://${window.location.host}/ws`;
        
        this.websocket.connect(wsUrl);
    }

    async startIntro() {
        await this.uiManager.playIntro();
        this.startGame();
    }

    startGame() {
        this.isRunning = true;
        this.websocket.startGame();
    }

    resetGame() {
        // Clear effects
        this.effectsManager.clear();
        
        // Reset UI
        this.uiManager.reset();
        this.uiManager.showIntro();
        
        // Request reset from server
        this.websocket.resetGame();
    }

    focusOnAction(action) {
        // Smoothly move camera to focus on action
        const unit = this.unitRenderer.units[action.unitId];
        if (!unit) return;
        
        const unitPos = unit.mesh.position;
        
        // Blend target toward unit
        const targetPos = new THREE.Vector3(
            unitPos.x,
            0,
            unitPos.z
        );
        
        // Animate camera target (smooth follow)
        const currentTarget = this.controls.target.clone();
        const lerpFactor = 0.1;
        
        this.controls.target.lerp(targetPos, lerpFactor);
    }

    onWindowResize() {
        this.camera.aspect = window.innerWidth / window.innerHeight;
        this.camera.updateProjectionMatrix();
        this.renderer.setSize(window.innerWidth, window.innerHeight);
    }

    animate() {
        requestAnimationFrame(() => this.animate());
        
        const deltaTime = this.clock.getDelta();
        
        // Update controls
        this.controls.update();
        
        // Update world
        if (this.worldRenderer) {
            this.worldRenderer.update(deltaTime, this.gameState);
        }
        
        // Update units
        if (this.unitRenderer && this.gameState) {
            this.unitRenderer.updateUnits(this.gameState.units, deltaTime);
            this.unitRenderer.billboardHealthBars(this.camera);
        }
        
        // Update effects
        if (this.effectsManager) {
            this.effectsManager.update(deltaTime);
        }
        
        // Render
        this.renderer.render(this.scene, this.camera);
    }
}

// Start the game when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    window.game = new Game();
});
