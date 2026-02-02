/**
 * WebSocket client for Sky Island Combat Simulation
 */
class GameWebSocket {
    constructor() {
        this.ws = null;
        this.connected = false;
        this.reconnectAttempts = 0;
        this.maxReconnectAttempts = 5;
        this.reconnectDelay = 2000;
        
        // Event handlers
        this.onConnect = null;
        this.onDisconnect = null;
        this.onInit = null;
        this.onStateUpdate = null;
        this.onActionStart = null;
        this.onActionEnd = null;
        this.onGameEnd = null;
        this.onError = null;
    }

    connect(url = null) {
        if (url === null) {
            // Default to same host
            const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
            const host = window.location.host || 'localhost:8000';
            url = `${protocol}//${host}/ws`;
        }

        console.log('Connecting to:', url);

        try {
            this.ws = new WebSocket(url);
            
            this.ws.onopen = () => {
                console.log('WebSocket connected');
                this.connected = true;
                this.reconnectAttempts = 0;
                if (this.onConnect) this.onConnect();
            };

            this.ws.onclose = () => {
                console.log('WebSocket disconnected');
                this.connected = false;
                if (this.onDisconnect) this.onDisconnect();
                this.attemptReconnect(url);
            };

            this.ws.onerror = (error) => {
                console.error('WebSocket error:', error);
                if (this.onError) this.onError(error);
            };

            this.ws.onmessage = (event) => {
                this.handleMessage(JSON.parse(event.data));
            };

        } catch (error) {
            console.error('Failed to create WebSocket:', error);
            this.attemptReconnect(url);
        }
    }

    attemptReconnect(url) {
        if (this.reconnectAttempts < this.maxReconnectAttempts) {
            this.reconnectAttempts++;
            console.log(`Reconnecting... Attempt ${this.reconnectAttempts}`);
            setTimeout(() => this.connect(url), this.reconnectDelay);
        } else {
            console.error('Max reconnection attempts reached');
        }
    }

    handleMessage(data) {
        const type = data.type;

        switch (type) {
            case 'init':
                if (this.onInit) this.onInit(data.state, data.config);
                break;

            case 'state_update':
                if (this.onStateUpdate) this.onStateUpdate(data.state);
                break;

            case 'action_start':
                if (this.onActionStart) this.onActionStart(data.action);
                break;

            case 'action_end':
                if (this.onActionEnd) this.onActionEnd(data.action);
                break;

            case 'game_end':
                if (this.onGameEnd) this.onGameEnd(data.winner, data.analysis);
                break;

            case 'error':
                console.error('Server error:', data.message);
                if (this.onError) this.onError(data);
                break;

            default:
                console.warn('Unknown message type:', type);
        }
    }

    send(type, data = null) {
        if (!this.connected) {
            console.warn('Cannot send message: not connected');
            return;
        }

        const message = { type };
        if (data) message.data = data;

        this.ws.send(JSON.stringify(message));
    }

    startGame() {
        this.send('start_game');
    }

    pauseGame() {
        this.send('pause_game');
    }

    resumeGame() {
        this.send('resume_game');
    }

    setSpeed(speed) {
        this.send('set_speed', { speed });
    }

    resetGame() {
        this.send('reset_game');
    }

    getState() {
        this.send('get_state');
    }

    disconnect() {
        if (this.ws) {
            this.ws.close();
        }
    }
}

// Export for use in other modules
window.GameWebSocket = GameWebSocket;
