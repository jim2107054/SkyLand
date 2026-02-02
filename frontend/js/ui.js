/**
 * UI Manager for Sky Island Combat Simulation
 * Handles HUD updates, intro sequence, and end screen
 */
class UIManager {
    constructor() {
        // Cache DOM elements
        this.elements = {
            loading: document.getElementById('loading'),
            introOverlay: document.getElementById('intro-overlay'),
            startBtn: document.getElementById('start-btn'),
            
            scoreS: document.getElementById('score-s'),
            scoreI: document.getElementById('score-i'),
            healthBarS: document.getElementById('health-bar-s'),
            healthBarI: document.getElementById('health-bar-i'),
            healthTextS: document.getElementById('health-text-s'),
            healthTextI: document.getElementById('health-text-i'),
            energyBarS: document.getElementById('energy-bar-s'),
            energyBarI: document.getElementById('energy-bar-i'),
            energyTextS: document.getElementById('energy-text-s'),
            energyTextI: document.getElementById('energy-text-i'),
            
            turnIndicator: document.getElementById('turn-indicator'),
            turnNumber: document.getElementById('turn-number'),
            currentUnitName: document.getElementById('current-unit-name'),
            
            actionNotification: document.getElementById('action-notification'),
            
            pauseBtn: document.getElementById('pause-btn'),
            resetBtn: document.getElementById('reset-btn'),
            speedSlider: document.getElementById('speed-slider'),
            speedValue: document.getElementById('speed-value'),
            
            endScreen: document.getElementById('end-screen'),
            endContent: document.getElementById('end-content'),
            winnerText: document.getElementById('winner-text'),
            totalTurns: document.getElementById('total-turns'),
            finalScoreS: document.getElementById('final-score-s'),
            finalScoreI: document.getElementById('final-score-i'),
            efficiencyS: document.getElementById('efficiency-s'),
            efficiencyI: document.getElementById('efficiency-i'),
            restartBtn: document.getElementById('restart-btn')
        };
        
        this.isPaused = false;
        this.currentIntroStep = 0;
        this.introTexts = [
            document.getElementById('intro-1'),
            document.getElementById('intro-2'),
            document.getElementById('intro-3')
        ];
        
        this.setupEventListeners();
    }

    setupEventListeners() {
        // Speed slider
        if (this.elements.speedSlider) {
            this.elements.speedSlider.addEventListener('input', (e) => {
                const value = parseFloat(e.target.value);
                this.elements.speedValue.textContent = `${value}x`;
                if (this.onSpeedChange) {
                    this.onSpeedChange(value);
                }
            });
        }
        
        // Pause button
        if (this.elements.pauseBtn) {
            this.elements.pauseBtn.addEventListener('click', () => {
                this.isPaused = !this.isPaused;
                this.elements.pauseBtn.textContent = this.isPaused ? 'Resume' : 'Pause';
                this.elements.pauseBtn.classList.toggle('active', this.isPaused);
                if (this.onPauseToggle) {
                    this.onPauseToggle(this.isPaused);
                }
            });
        }
        
        // Reset button
        if (this.elements.resetBtn) {
            this.elements.resetBtn.addEventListener('click', () => {
                if (this.onReset) {
                    this.onReset();
                }
            });
        }
        
        // Restart button (end screen)
        if (this.elements.restartBtn) {
            this.elements.restartBtn.addEventListener('click', () => {
                this.hideEndScreen();
                if (this.onReset) {
                    this.onReset();
                }
            });
        }
    }

    hideLoading() {
        if (this.elements.loading) {
            this.elements.loading.style.display = 'none';
        }
    }

    showLoading() {
        if (this.elements.loading) {
            this.elements.loading.style.display = 'block';
        }
    }

    // Intro sequence
    async playIntro() {
        return new Promise((resolve) => {
            // Show intro steps sequentially
            const showNextStep = (index) => {
                if (index >= this.introTexts.length) {
                    return;
                }
                
                setTimeout(() => {
                    this.introTexts[index].classList.add('visible');
                    
                    if (index < this.introTexts.length - 1) {
                        showNextStep(index + 1);
                    }
                }, index * 2000 + 500);
            };
            
            showNextStep(0);
            
            // Wait for start button click
            if (this.elements.startBtn) {
                this.elements.startBtn.addEventListener('click', () => {
                    this.hideIntro();
                    resolve();
                }, { once: true });
            }
        });
    }

    hideIntro() {
        if (this.elements.introOverlay) {
            this.elements.introOverlay.classList.add('hidden');
        }
    }

    showIntro() {
        if (this.elements.introOverlay) {
            this.elements.introOverlay.classList.remove('hidden');
            this.introTexts.forEach(text => text.classList.remove('visible'));
        }
    }

    // HUD updates
    updateHUD(gameState) {
        if (!gameState || !gameState.units) return;
        
        const unitS = gameState.units['S'];
        const unitI = gameState.units['I'];
        
        // Update Unit S
        if (unitS) {
            this.elements.scoreS.textContent = Math.round(unitS.score);
            
            const healthPercentS = (unitS.health / unitS.maxHealth) * 100;
            this.elements.healthBarS.style.width = `${healthPercentS}%`;
            this.elements.healthTextS.textContent = 
                `${Math.round(unitS.health)}/${unitS.maxHealth}`;
            
            // Color health bar based on percentage
            if (healthPercentS > 60) {
                this.elements.healthBarS.style.background = 
                    'linear-gradient(90deg, #44ff44, #88ff44)';
            } else if (healthPercentS > 30) {
                this.elements.healthBarS.style.background = 
                    'linear-gradient(90deg, #ffaa44, #ffcc44)';
            } else {
                this.elements.healthBarS.style.background = 
                    'linear-gradient(90deg, #ff4444, #ff6644)';
            }
            
            const energyPercentS = (unitS.energy / unitS.maxEnergy) * 100;
            this.elements.energyBarS.style.width = `${energyPercentS}%`;
            this.elements.energyTextS.textContent = 
                `${Math.round(unitS.energy)}/${unitS.maxEnergy}`;
        }
        
        // Update Unit I
        if (unitI) {
            this.elements.scoreI.textContent = Math.round(unitI.score);
            
            const healthPercentI = (unitI.health / unitI.maxHealth) * 100;
            this.elements.healthBarI.style.width = `${healthPercentI}%`;
            this.elements.healthTextI.textContent = 
                `${Math.round(unitI.health)}/${unitI.maxHealth}`;
            
            if (healthPercentI > 60) {
                this.elements.healthBarI.style.background = 
                    'linear-gradient(90deg, #44ff44, #88ff44)';
            } else if (healthPercentI > 30) {
                this.elements.healthBarI.style.background = 
                    'linear-gradient(90deg, #ffaa44, #ffcc44)';
            } else {
                this.elements.healthBarI.style.background = 
                    'linear-gradient(90deg, #ff4444, #ff6644)';
            }
            
            const energyPercentI = (unitI.energy / unitI.maxEnergy) * 100;
            this.elements.energyBarI.style.width = `${energyPercentI}%`;
            this.elements.energyTextI.textContent = 
                `${Math.round(unitI.energy)}/${unitI.maxEnergy}`;
        }
        
        // Update turn indicator
        this.elements.turnNumber.textContent = gameState.turn;
        
        const currentUnit = gameState.currentUnit;
        if (currentUnit === 'S') {
            this.elements.currentUnitName.textContent = 'Unit S — Strategist';
            this.elements.turnIndicator.className = 'visible strategic';
        } else {
            this.elements.currentUnitName.textContent = 'Unit I — Instinct';
            this.elements.turnIndicator.className = 'visible instinct';
        }
    }

    // Action notification
    showActionNotification(action) {
        const actionNames = {
            'move': 'Moving',
            'attack': 'Ranged Attack',
            'melee': 'Melee Attack',
            'take_cover': 'Taking Cover',
            'wait': 'Waiting',
            'open_door': 'Opening Door',
            'close_door': 'Closing Door'
        };
        
        const unitName = action.unitId === 'S' ? 'Strategist' : 'Instinct';
        const actionName = actionNames[action.actionType] || action.actionType;
        
        this.elements.actionNotification.textContent = 
            `${unitName}: ${actionName}`;
        this.elements.actionNotification.classList.add('visible');
        
        // Hide after delay
        setTimeout(() => {
            this.elements.actionNotification.classList.remove('visible');
        }, 1500);
    }

    // End screen
    showEndScreen(winner, analysis) {
        this.elements.endScreen.classList.add('visible');
        
        // Set winner styling
        if (winner === 'S') {
            this.elements.endContent.className = 'end-content winner-s';
            this.elements.winnerText.textContent = 'Unit S — Strategist Wins';
        } else {
            this.elements.endContent.className = 'end-content winner-i';
            this.elements.winnerText.textContent = 'Unit I — Instinct Wins';
        }
        
        // Fill in analysis
        this.elements.totalTurns.textContent = analysis.totalTurns || 0;
        
        if (analysis.units) {
            if (analysis.units.S) {
                this.elements.finalScoreS.textContent = 
                    Math.round(analysis.units.S.finalScore || 0);
                this.elements.efficiencyS.textContent = 
                    `${Math.round((analysis.units.S.efficiency || 0) * 100)}%`;
            }
            if (analysis.units.I) {
                this.elements.finalScoreI.textContent = 
                    Math.round(analysis.units.I.finalScore || 0);
                this.elements.efficiencyI.textContent = 
                    `${Math.round((analysis.units.I.efficiency || 0) * 100)}%`;
            }
        }
    }

    hideEndScreen() {
        this.elements.endScreen.classList.remove('visible');
    }

    // Flash turn indicator
    flashTurnIndicator() {
        this.elements.turnIndicator.classList.add('visible');
        setTimeout(() => {
            this.elements.turnIndicator.classList.remove('visible');
        }, 1000);
    }

    // Reset UI for new game
    reset() {
        this.hideEndScreen();
        this.isPaused = false;
        this.elements.pauseBtn.textContent = 'Pause';
        this.elements.pauseBtn.classList.remove('active');
        
        // Reset HUD values
        this.elements.scoreS.textContent = '0';
        this.elements.scoreI.textContent = '0';
        this.elements.healthBarS.style.width = '100%';
        this.elements.healthBarI.style.width = '100%';
        this.elements.energyBarS.style.width = '100%';
        this.elements.energyBarI.style.width = '100%';
    }

    // Callbacks (to be set by main.js)
    onSpeedChange = null;
    onPauseToggle = null;
    onReset = null;
}

// Export
window.UIManager = UIManager;
