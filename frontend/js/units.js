/**
 * Unit renderer for Sky Island Combat Simulation
 * Creates and animates the combat units
 */
class UnitRenderer {
    constructor(scene) {
        this.scene = scene;
        this.units = {};
        this.animations = {};
        
        // Animation parameters
        this.walkCycleSpeed = 5;
        this.attackAnimDuration = 0.5;
    }

    createUnits(unitsData) {
        Object.entries(unitsData).forEach(([id, data]) => {
            const unit = this.createUnit(data);
            this.units[id] = unit;
            this.scene.add(unit.mesh);
        });
    }

    createUnit(data) {
        const group = new THREE.Group();
        const isStrategic = data.unitType === 'S';
        
        // Base colors
        const primaryColor = isStrategic ? 0x4488ff : 0xff4444;
        const secondaryColor = isStrategic ? 0x2255aa : 0xaa2222;
        const glowColor = isStrategic ? 0x66aaff : 0xff6666;
        
        // Body (main chassis)
        const bodyGeom = new THREE.CylinderGeometry(0.4, 0.5, 1.4, 8);
        const bodyMat = new THREE.MeshStandardMaterial({
            color: secondaryColor,
            roughness: 0.3,
            metalness: 0.8
        });
        const body = new THREE.Mesh(bodyGeom, bodyMat);
        body.position.y = 0.9;
        body.castShadow = true;
        group.add(body);
        
        // Torso armor
        const torsoGeom = new THREE.BoxGeometry(0.8, 0.6, 0.4);
        const torsoMat = new THREE.MeshStandardMaterial({
            color: primaryColor,
            roughness: 0.2,
            metalness: 0.9
        });
        const torso = new THREE.Mesh(torsoGeom, torsoMat);
        torso.position.y = 1.3;
        torso.castShadow = true;
        group.add(torso);
        
        // Head (sensor dome)
        const headGeom = new THREE.SphereGeometry(0.25, 16, 16);
        const headMat = new THREE.MeshStandardMaterial({
            color: 0x333333,
            roughness: 0.1,
            metalness: 0.9
        });
        const head = new THREE.Mesh(headGeom, headMat);
        head.position.y = 1.9;
        head.castShadow = true;
        group.add(head);
        
        // Eye/sensor (glowing)
        const eyeGeom = new THREE.SphereGeometry(0.1, 8, 8);
        const eyeMat = new THREE.MeshBasicMaterial({
            color: glowColor
        });
        const eye = new THREE.Mesh(eyeGeom, eyeMat);
        eye.position.set(0, 1.95, 0.2);
        group.add(eye);
        
        // Arms
        const armGeom = new THREE.CylinderGeometry(0.08, 0.1, 0.6, 8);
        const armMat = new THREE.MeshStandardMaterial({
            color: secondaryColor,
            roughness: 0.4,
            metalness: 0.7
        });
        
        const leftArm = new THREE.Mesh(armGeom, armMat);
        leftArm.position.set(-0.5, 1.2, 0);
        leftArm.rotation.z = 0.3;
        leftArm.castShadow = true;
        group.add(leftArm);
        
        const rightArm = new THREE.Mesh(armGeom, armMat);
        rightArm.position.set(0.5, 1.2, 0);
        rightArm.rotation.z = -0.3;
        rightArm.castShadow = true;
        group.add(rightArm);
        
        // Weapon (attached to right arm)
        const weaponGeom = new THREE.BoxGeometry(0.15, 0.15, 0.5);
        const weaponMat = new THREE.MeshStandardMaterial({
            color: 0x222222,
            roughness: 0.2,
            metalness: 0.9
        });
        const weapon = new THREE.Mesh(weaponGeom, weaponMat);
        weapon.position.set(0.55, 1.0, 0.25);
        weapon.castShadow = true;
        group.add(weapon);
        
        // Legs
        const legGeom = new THREE.CylinderGeometry(0.1, 0.12, 0.6, 8);
        const legMat = new THREE.MeshStandardMaterial({
            color: secondaryColor,
            roughness: 0.4,
            metalness: 0.7
        });
        
        const leftLeg = new THREE.Mesh(legGeom, legMat);
        leftLeg.position.set(-0.2, 0.3, 0);
        leftLeg.castShadow = true;
        group.add(leftLeg);
        
        const rightLeg = new THREE.Mesh(legGeom, legMat);
        rightLeg.position.set(0.2, 0.3, 0);
        rightLeg.castShadow = true;
        group.add(rightLeg);
        
        // Feet
        const footGeom = new THREE.BoxGeometry(0.2, 0.1, 0.3);
        const footMat = new THREE.MeshStandardMaterial({
            color: 0x333333,
            roughness: 0.5,
            metalness: 0.6
        });
        
        const leftFoot = new THREE.Mesh(footGeom, footMat);
        leftFoot.position.set(-0.2, 0.05, 0.05);
        leftFoot.castShadow = true;
        group.add(leftFoot);
        
        const rightFoot = new THREE.Mesh(footGeom, footMat);
        rightFoot.position.set(0.2, 0.05, 0.05);
        rightFoot.castShadow = true;
        group.add(rightFoot);
        
        // Unit indicator ring
        const ringGeom = new THREE.RingGeometry(0.6, 0.7, 32);
        const ringMat = new THREE.MeshBasicMaterial({
            color: primaryColor,
            side: THREE.DoubleSide,
            transparent: true,
            opacity: 0.7
        });
        const ring = new THREE.Mesh(ringGeom, ringMat);
        ring.rotation.x = -Math.PI / 2;
        ring.position.y = 0.02;
        group.add(ring);
        
        // Cover indicator (shown when in cover)
        const coverGeom = new THREE.TorusGeometry(0.8, 0.05, 8, 32);
        const coverMat = new THREE.MeshBasicMaterial({
            color: 0x00ff00,
            transparent: true,
            opacity: 0
        });
        const coverRing = new THREE.Mesh(coverGeom, coverMat);
        coverRing.rotation.x = Math.PI / 2;
        coverRing.position.y = 0.1;
        group.add(coverRing);
        
        // Health bar (billboard)
        const healthBarGroup = this.createHealthBar(primaryColor);
        healthBarGroup.position.y = 2.5;
        group.add(healthBarGroup);
        
        // Set position
        group.position.set(
            data.position.x,
            data.position.y,
            data.position.z
        );
        group.rotation.y = data.rotation;
        
        // Store references
        group.userData = {
            id: data.id,
            unitType: data.unitType,
            leftArm,
            rightArm,
            leftLeg,
            rightLeg,
            weapon,
            eye,
            ring,
            coverRing,
            healthBar: healthBarGroup.userData.fill,
            energyBar: healthBarGroup.userData.energyFill
        };
        
        return {
            mesh: group,
            data: data,
            walkPhase: 0,
            targetPosition: null,
            isMoving: false,
            isAttacking: false,
            attackTimer: 0
        };
    }

    createHealthBar(color) {
        const group = new THREE.Group();
        
        // Background
        const bgGeom = new THREE.PlaneGeometry(1.2, 0.15);
        const bgMat = new THREE.MeshBasicMaterial({
            color: 0x333333,
            side: THREE.DoubleSide
        });
        const bg = new THREE.Mesh(bgGeom, bgMat);
        group.add(bg);
        
        // Health fill
        const fillGeom = new THREE.PlaneGeometry(1.1, 0.1);
        const fillMat = new THREE.MeshBasicMaterial({
            color: 0x44ff44,
            side: THREE.DoubleSide
        });
        const fill = new THREE.Mesh(fillGeom, fillMat);
        fill.position.z = 0.01;
        group.add(fill);
        
        // Energy bar (smaller, below health)
        const energyBg = new THREE.Mesh(
            new THREE.PlaneGeometry(1.2, 0.08),
            new THREE.MeshBasicMaterial({ color: 0x222244, side: THREE.DoubleSide })
        );
        energyBg.position.y = -0.15;
        group.add(energyBg);
        
        const energyFill = new THREE.Mesh(
            new THREE.PlaneGeometry(1.1, 0.05),
            new THREE.MeshBasicMaterial({ color: 0x4488ff, side: THREE.DoubleSide })
        );
        energyFill.position.set(0, -0.15, 0.01);
        group.add(energyFill);
        
        group.userData = { fill, energyFill };
        
        return group;
    }

    updateUnits(unitsData, deltaTime) {
        Object.entries(unitsData).forEach(([id, data]) => {
            const unit = this.units[id];
            if (!unit) return;
            
            // Update alive state
            if (!data.isAlive) {
                this.playDeathAnimation(unit);
                return;
            }
            
            // Interpolate position
            const targetPos = new THREE.Vector3(
                data.position.x,
                data.position.y,
                data.position.z
            );
            
            const currentPos = unit.mesh.position;
            const distance = currentPos.distanceTo(targetPos);
            
            if (distance > 0.1) {
                // Moving
                unit.isMoving = true;
                unit.mesh.position.lerp(targetPos, Math.min(1, deltaTime * 5));
                
                // Face movement direction
                const moveDir = targetPos.clone().sub(currentPos).normalize();
                if (moveDir.length() > 0.01) {
                    unit.mesh.rotation.y = Math.atan2(moveDir.x, moveDir.z);
                }
                
                // Walk animation
                this.animateWalk(unit, deltaTime);
            } else {
                unit.isMoving = false;
                unit.mesh.position.copy(targetPos);
                
                // Idle stance
                this.animateIdle(unit, deltaTime);
            }
            
            // Update rotation
            unit.mesh.rotation.y = THREE.MathUtils.lerp(
                unit.mesh.rotation.y,
                data.rotation,
                deltaTime * 3
            );
            
            // Update health bar
            this.updateHealthBar(unit, data);
            
            // Update cover indicator
            this.updateCoverIndicator(unit, data);
            
            // Attack animation
            if (unit.isAttacking) {
                this.animateAttack(unit, deltaTime);
            }
            
            // Store latest data
            unit.data = data;
        });
    }

    animateWalk(unit, deltaTime) {
        unit.walkPhase += deltaTime * this.walkCycleSpeed;
        
        const mesh = unit.mesh;
        const legSwing = Math.sin(unit.walkPhase) * 0.5;
        const armSwing = Math.sin(unit.walkPhase) * 0.3;
        const bobbing = Math.abs(Math.sin(unit.walkPhase * 2)) * 0.05;
        
        // Leg animation
        if (mesh.userData.leftLeg) {
            mesh.userData.leftLeg.rotation.x = legSwing;
        }
        if (mesh.userData.rightLeg) {
            mesh.userData.rightLeg.rotation.x = -legSwing;
        }
        
        // Arm swing
        if (mesh.userData.leftArm) {
            mesh.userData.leftArm.rotation.x = -armSwing;
        }
        if (mesh.userData.rightArm) {
            mesh.userData.rightArm.rotation.x = armSwing;
        }
        
        // Body bobbing
        mesh.children.forEach(child => {
            if (child.position.y > 0.5) {
                child.position.y += bobbing * 0.5;
            }
        });
    }

    animateIdle(unit, deltaTime) {
        const mesh = unit.mesh;
        const breathe = Math.sin(Date.now() * 0.002) * 0.02;
        
        // Subtle breathing motion
        if (mesh.userData.leftArm) {
            mesh.userData.leftArm.rotation.x = breathe;
            mesh.userData.leftArm.rotation.z = 0.3;
        }
        if (mesh.userData.rightArm) {
            mesh.userData.rightArm.rotation.x = breathe;
            mesh.userData.rightArm.rotation.z = -0.3;
        }
        
        // Reset legs
        if (mesh.userData.leftLeg) {
            mesh.userData.leftLeg.rotation.x = 0;
        }
        if (mesh.userData.rightLeg) {
            mesh.userData.rightLeg.rotation.x = 0;
        }
        
        // Eye glow pulse
        if (mesh.userData.eye) {
            const pulse = 0.8 + Math.sin(Date.now() * 0.005) * 0.2;
            mesh.userData.eye.material.opacity = pulse;
        }
    }

    animateAttack(unit, deltaTime) {
        unit.attackTimer += deltaTime;
        const progress = unit.attackTimer / this.attackAnimDuration;
        
        if (progress >= 1) {
            unit.isAttacking = false;
            unit.attackTimer = 0;
            return;
        }
        
        const mesh = unit.mesh;
        
        // Weapon raise and fire
        if (mesh.userData.rightArm) {
            if (progress < 0.3) {
                // Raise
                mesh.userData.rightArm.rotation.x = -progress * 2;
            } else if (progress < 0.5) {
                // Hold
                mesh.userData.rightArm.rotation.x = -0.6;
            } else {
                // Lower
                mesh.userData.rightArm.rotation.x = -0.6 + (progress - 0.5) * 1.2;
            }
        }
        
        if (mesh.userData.weapon) {
            mesh.userData.weapon.rotation.x = Math.sin(progress * Math.PI) * -0.5;
        }
    }

    playDeathAnimation(unit) {
        const mesh = unit.mesh;
        
        // Fall over
        mesh.rotation.z = THREE.MathUtils.lerp(mesh.rotation.z, Math.PI / 2, 0.05);
        mesh.position.y = THREE.MathUtils.lerp(mesh.position.y, 0.3, 0.05);
        
        // Fade out
        mesh.traverse(child => {
            if (child.material) {
                child.material.transparent = true;
                child.material.opacity = THREE.MathUtils.lerp(
                    child.material.opacity || 1,
                    0.3,
                    0.02
                );
            }
        });
    }

    updateHealthBar(unit, data) {
        const mesh = unit.mesh;
        
        if (mesh.userData.healthBar) {
            const healthPercent = data.health / data.maxHealth;
            mesh.userData.healthBar.scale.x = healthPercent;
            mesh.userData.healthBar.position.x = -(1 - healthPercent) * 0.55;
            
            // Color based on health
            if (healthPercent > 0.6) {
                mesh.userData.healthBar.material.color.setHex(0x44ff44);
            } else if (healthPercent > 0.3) {
                mesh.userData.healthBar.material.color.setHex(0xffaa44);
            } else {
                mesh.userData.healthBar.material.color.setHex(0xff4444);
            }
        }
        
        if (mesh.userData.energyBar) {
            const energyPercent = data.energy / data.maxEnergy;
            mesh.userData.energyBar.scale.x = energyPercent;
            mesh.userData.energyBar.position.x = -(1 - energyPercent) * 0.55;
        }
    }

    updateCoverIndicator(unit, data) {
        const mesh = unit.mesh;
        
        if (mesh.userData.coverRing) {
            const targetOpacity = data.isInCover ? 0.5 : 0;
            mesh.userData.coverRing.material.opacity = THREE.MathUtils.lerp(
                mesh.userData.coverRing.material.opacity,
                targetOpacity,
                0.1
            );
        }
    }

    triggerAttackAnimation(unitId, targetPosition) {
        const unit = this.units[unitId];
        if (unit) {
            unit.isAttacking = true;
            unit.attackTimer = 0;
            
            // Face target
            if (targetPosition) {
                const dir = new THREE.Vector3(
                    targetPosition.x - unit.mesh.position.x,
                    0,
                    targetPosition.z - unit.mesh.position.z
                ).normalize();
                unit.mesh.rotation.y = Math.atan2(dir.x, dir.z);
            }
        }
    }

    getUnitPosition(unitId) {
        const unit = this.units[unitId];
        if (unit) {
            return unit.mesh.position.clone();
        }
        return null;
    }

    billboardHealthBars(camera) {
        // Make health bars face camera
        Object.values(this.units).forEach(unit => {
            const healthBar = unit.mesh.children.find(
                c => c.userData.fill !== undefined
            );
            if (healthBar) {
                healthBar.quaternion.copy(camera.quaternion);
            }
        });
    }
}

// Export
window.UnitRenderer = UnitRenderer;
