/**
 * Visual effects for Sky Island Combat Simulation
 * Handles particles, projectiles, and impact effects
 */
class EffectsManager {
    constructor(scene) {
        this.scene = scene;
        this.effects = [];
        this.projectiles = [];
        this.particles = [];
    }

    createMuzzleFlash(position, direction) {
        const group = new THREE.Group();
        
        // Flash light
        const light = new THREE.PointLight(0xffaa00, 2, 5);
        light.position.copy(position);
        group.add(light);
        
        // Flash sprite
        const flashMat = new THREE.SpriteMaterial({
            color: 0xffff00,
            transparent: true,
            opacity: 1
        });
        const flash = new THREE.Sprite(flashMat);
        flash.position.copy(position);
        flash.scale.set(1, 1, 1);
        group.add(flash);
        
        this.scene.add(group);
        
        this.effects.push({
            mesh: group,
            type: 'muzzleFlash',
            lifetime: 0.1,
            age: 0,
            light: light
        });
    }

    createProjectile(startPos, endPos, color = 0xffaa00) {
        const direction = new THREE.Vector3()
            .subVectors(endPos, startPos)
            .normalize();
        const distance = startPos.distanceTo(endPos);
        
        // Projectile geometry (elongated for motion blur effect)
        const geometry = new THREE.CylinderGeometry(0.05, 0.05, 0.5, 8);
        geometry.rotateX(Math.PI / 2);
        
        const material = new THREE.MeshBasicMaterial({
            color: color,
            transparent: true,
            opacity: 0.9
        });
        
        const projectile = new THREE.Mesh(geometry, material);
        projectile.position.copy(startPos);
        
        // Orient toward target
        projectile.lookAt(endPos);
        
        // Trail
        const trailGeom = new THREE.BufferGeometry();
        const trailPositions = new Float32Array(30 * 3);
        for (let i = 0; i < 30; i++) {
            trailPositions[i * 3] = startPos.x;
            trailPositions[i * 3 + 1] = startPos.y;
            trailPositions[i * 3 + 2] = startPos.z;
        }
        trailGeom.setAttribute('position', new THREE.BufferAttribute(trailPositions, 3));
        
        const trailMat = new THREE.LineBasicMaterial({
            color: color,
            transparent: true,
            opacity: 0.5
        });
        const trail = new THREE.Line(trailGeom, trailMat);
        
        this.scene.add(projectile);
        this.scene.add(trail);
        
        this.projectiles.push({
            mesh: projectile,
            trail: trail,
            start: startPos.clone(),
            end: endPos.clone(),
            direction: direction,
            distance: distance,
            speed: 80,
            traveled: 0,
            trailPositions: []
        });
    }

    createImpact(position, isHit = true) {
        const group = new THREE.Group();
        
        // Impact flash
        const flashMat = new THREE.SpriteMaterial({
            color: isHit ? 0xff4400 : 0x888888,
            transparent: true,
            opacity: 1
        });
        const flash = new THREE.Sprite(flashMat);
        flash.position.copy(position);
        flash.scale.set(2, 2, 2);
        group.add(flash);
        
        // Particles
        const particleCount = isHit ? 20 : 10;
        const particles = [];
        
        for (let i = 0; i < particleCount; i++) {
            const particleGeom = new THREE.SphereGeometry(0.05, 4, 4);
            const particleMat = new THREE.MeshBasicMaterial({
                color: isHit ? 0xff6600 : 0x666666,
                transparent: true,
                opacity: 1
            });
            const particle = new THREE.Mesh(particleGeom, particleMat);
            particle.position.copy(position);
            
            const velocity = new THREE.Vector3(
                (Math.random() - 0.5) * 5,
                Math.random() * 5,
                (Math.random() - 0.5) * 5
            );
            
            particles.push({
                mesh: particle,
                velocity: velocity,
                gravity: -15
            });
            
            group.add(particle);
        }
        
        this.scene.add(group);
        
        this.effects.push({
            mesh: group,
            type: 'impact',
            lifetime: 0.5,
            age: 0,
            flash: flash,
            particles: particles
        });
        
        // Impact light
        const light = new THREE.PointLight(isHit ? 0xff4400 : 0x888888, 3, 8);
        light.position.copy(position);
        this.scene.add(light);
        
        this.effects.push({
            mesh: light,
            type: 'light',
            lifetime: 0.2,
            age: 0
        });
    }

    createDamageNumber(position, damage, isCritical = false) {
        // Create canvas for text
        const canvas = document.createElement('canvas');
        canvas.width = 128;
        canvas.height = 64;
        const ctx = canvas.getContext('2d');
        
        ctx.font = isCritical ? 'bold 48px Arial' : '36px Arial';
        ctx.fillStyle = isCritical ? '#ff4444' : '#ffaa00';
        ctx.textAlign = 'center';
        ctx.fillText(Math.round(damage).toString(), 64, 48);
        
        const texture = new THREE.CanvasTexture(canvas);
        const material = new THREE.SpriteMaterial({
            map: texture,
            transparent: true
        });
        
        const sprite = new THREE.Sprite(material);
        sprite.position.copy(position);
        sprite.position.y += 2;
        sprite.scale.set(2, 1, 1);
        
        this.scene.add(sprite);
        
        this.effects.push({
            mesh: sprite,
            type: 'damageNumber',
            lifetime: 1.5,
            age: 0,
            velocity: new THREE.Vector3(
                (Math.random() - 0.5) * 0.5,
                2,
                (Math.random() - 0.5) * 0.5
            )
        });
    }

    createCoverEffect(position) {
        // Shield-like effect when taking cover
        const geometry = new THREE.TorusGeometry(1, 0.1, 8, 32);
        const material = new THREE.MeshBasicMaterial({
            color: 0x00ff88,
            transparent: true,
            opacity: 0.5
        });
        
        const ring = new THREE.Mesh(geometry, material);
        ring.position.copy(position);
        ring.position.y = 0.5;
        ring.rotation.x = Math.PI / 2;
        
        this.scene.add(ring);
        
        this.effects.push({
            mesh: ring,
            type: 'coverEffect',
            lifetime: 0.8,
            age: 0,
            startScale: 0.5,
            endScale: 1.5
        });
    }

    createActionLine(startPos, endPos, color = 0x4488ff) {
        // Line showing movement path or attack direction
        const points = [startPos.clone(), endPos.clone()];
        const geometry = new THREE.BufferGeometry().setFromPoints(points);
        
        const material = new THREE.LineDashedMaterial({
            color: color,
            dashSize: 0.5,
            gapSize: 0.2,
            transparent: true,
            opacity: 0.6
        });
        
        const line = new THREE.Line(geometry, material);
        line.computeLineDistances();
        
        this.scene.add(line);
        
        this.effects.push({
            mesh: line,
            type: 'actionLine',
            lifetime: 1.0,
            age: 0
        });
    }

    update(deltaTime) {
        // Update effects
        this.effects = this.effects.filter(effect => {
            effect.age += deltaTime;
            
            if (effect.age >= effect.lifetime) {
                this.scene.remove(effect.mesh);
                return false;
            }
            
            const progress = effect.age / effect.lifetime;
            
            switch (effect.type) {
                case 'muzzleFlash':
                    if (effect.light) {
                        effect.light.intensity = 2 * (1 - progress);
                    }
                    effect.mesh.children.forEach(child => {
                        if (child.material) {
                            child.material.opacity = 1 - progress;
                        }
                    });
                    break;
                    
                case 'impact':
                    // Fade flash
                    if (effect.flash) {
                        effect.flash.material.opacity = 1 - progress;
                        effect.flash.scale.multiplyScalar(1.02);
                    }
                    
                    // Animate particles
                    if (effect.particles) {
                        effect.particles.forEach(p => {
                            p.velocity.y += p.gravity * deltaTime;
                            p.mesh.position.add(
                                p.velocity.clone().multiplyScalar(deltaTime)
                            );
                            p.mesh.material.opacity = 1 - progress;
                        });
                    }
                    break;
                    
                case 'damageNumber':
                    effect.mesh.position.add(
                        effect.velocity.clone().multiplyScalar(deltaTime)
                    );
                    effect.velocity.y -= 5 * deltaTime;
                    effect.mesh.material.opacity = 1 - progress * 0.5;
                    break;
                    
                case 'coverEffect':
                    const scale = effect.startScale + 
                        (effect.endScale - effect.startScale) * progress;
                    effect.mesh.scale.set(scale, scale, scale);
                    effect.mesh.material.opacity = 0.5 * (1 - progress);
                    break;
                    
                case 'actionLine':
                    effect.mesh.material.opacity = 0.6 * (1 - progress);
                    break;
                    
                case 'light':
                    effect.mesh.intensity = 3 * (1 - progress);
                    break;
            }
            
            return true;
        });
        
        // Update projectiles
        this.projectiles = this.projectiles.filter(proj => {
            const moveDistance = proj.speed * deltaTime;
            proj.traveled += moveDistance;
            
            if (proj.traveled >= proj.distance) {
                // Reached target
                this.scene.remove(proj.mesh);
                this.scene.remove(proj.trail);
                this.createImpact(proj.end, true);
                return false;
            }
            
            // Move projectile
            const moveVector = proj.direction.clone().multiplyScalar(moveDistance);
            proj.mesh.position.add(moveVector);
            
            // Update trail
            proj.trailPositions.unshift(proj.mesh.position.clone());
            if (proj.trailPositions.length > 10) {
                proj.trailPositions.pop();
            }
            
            const positions = proj.trail.geometry.getAttribute('position');
            for (let i = 0; i < proj.trailPositions.length && i < 10; i++) {
                positions.setXYZ(
                    i,
                    proj.trailPositions[i].x,
                    proj.trailPositions[i].y,
                    proj.trailPositions[i].z
                );
            }
            positions.needsUpdate = true;
            
            return true;
        });
    }

    // Action-based effect triggers
    onActionStart(action, units) {
        const actionType = action.actionType;
        const unitId = action.unitId;
        
        if (!units[unitId]) return;
        
        const startPos = units[unitId].mesh.position.clone();
        startPos.y += 1.2;
        
        switch (actionType) {
            case 'attack':
                if (action.targetPosition) {
                    const endPos = new THREE.Vector3(
                        action.targetPosition.x,
                        action.targetPosition.y + 1,
                        action.targetPosition.z
                    );
                    
                    this.createMuzzleFlash(startPos, endPos);
                    
                    setTimeout(() => {
                        this.createProjectile(startPos, endPos, 0xffaa00);
                    }, 100);
                }
                break;
                
            case 'melee':
                if (action.targetPosition) {
                    const endPos = new THREE.Vector3(
                        action.targetPosition.x,
                        action.targetPosition.y + 1,
                        action.targetPosition.z
                    );
                    this.createActionLine(startPos, endPos, 0xff4444);
                }
                break;
                
            case 'move':
                if (action.targetPosition) {
                    const endPos = new THREE.Vector3(
                        action.targetPosition.x,
                        0.1,
                        action.targetPosition.z
                    );
                    this.createActionLine(
                        new THREE.Vector3(startPos.x, 0.1, startPos.z),
                        endPos,
                        0x44aaff
                    );
                }
                break;
                
            case 'take_cover':
                this.createCoverEffect(startPos);
                break;
        }
    }

    clear() {
        this.effects.forEach(effect => {
            this.scene.remove(effect.mesh);
        });
        this.effects = [];
        
        this.projectiles.forEach(proj => {
            this.scene.remove(proj.mesh);
            this.scene.remove(proj.trail);
        });
        this.projectiles = [];
    }
}

// Export
window.EffectsManager = EffectsManager;
