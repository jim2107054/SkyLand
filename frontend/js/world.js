/**
 * World renderer for Sky Island Combat Simulation
 * Creates and manages all environment objects using Three.js
 */
class WorldRenderer {
    constructor(scene) {
        this.scene = scene;
        this.objects = {};
        this.birds = [];
        this.clouds = [];
        this.trees = [];
        
        // Environmental state
        this.timeOfDay = 0.5;
        this.windStrength = 0.3;
        this.windDirection = { x: 1, y: 0, z: 0 };
        
        // Animation time
        this.time = 0;
    }

    createWorld(gameState, config) {
        // Clear existing objects
        this.clearWorld();
        
        // Create sky and atmosphere
        this.createSky();
        
        // Create the island base
        this.createIsland();
        
        // Create lighting
        this.createLighting(gameState.timeOfDay);
        
        // Create environment objects from game state
        this.createEnvironmentObjects(gameState.objects);
        
        // Create ambient life
        this.createBirds(gameState.birds);
        
        // Create clouds below
        this.createClouds();
        
        // Store environmental state
        this.timeOfDay = gameState.timeOfDay;
        this.windStrength = gameState.windStrength;
        this.windDirection = gameState.windDirection;
    }

    clearWorld() {
        // Remove all dynamic objects
        Object.values(this.objects).forEach(obj => {
            if (obj.mesh) this.scene.remove(obj.mesh);
        });
        this.objects = {};
        
        this.birds.forEach(bird => {
            if (bird.mesh) this.scene.remove(bird.mesh);
        });
        this.birds = [];
        
        this.clouds.forEach(cloud => {
            if (cloud.mesh) this.scene.remove(cloud.mesh);
        });
        this.clouds = [];
    }

    createSky() {
        // Gradient sky using a large sphere
        const skyGeometry = new THREE.SphereGeometry(500, 32, 32);
        const skyMaterial = new THREE.ShaderMaterial({
            uniforms: {
                topColor: { value: new THREE.Color(0x0077be) },
                bottomColor: { value: new THREE.Color(0xffffff) },
                offset: { value: 33 },
                exponent: { value: 0.6 }
            },
            vertexShader: `
                varying vec3 vWorldPosition;
                void main() {
                    vec4 worldPosition = modelMatrix * vec4(position, 1.0);
                    vWorldPosition = worldPosition.xyz;
                    gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
                }
            `,
            fragmentShader: `
                uniform vec3 topColor;
                uniform vec3 bottomColor;
                uniform float offset;
                uniform float exponent;
                varying vec3 vWorldPosition;
                void main() {
                    float h = normalize(vWorldPosition + offset).y;
                    gl_FragColor = vec4(mix(bottomColor, topColor, max(pow(max(h, 0.0), exponent), 0.0)), 1.0);
                }
            `,
            side: THREE.BackSide
        });
        
        const sky = new THREE.Mesh(skyGeometry, skyMaterial);
        this.scene.add(sky);
        this.sky = sky;
    }

    createIsland() {
        // Main island platform
        const islandGeometry = new THREE.CylinderGeometry(55, 45, 15, 32);
        const islandMaterial = new THREE.MeshStandardMaterial({
            color: 0x4a5568,
            roughness: 0.9,
            metalness: 0.1
        });
        const island = new THREE.Mesh(islandGeometry, islandMaterial);
        island.position.y = -7.5;
        island.receiveShadow = true;
        this.scene.add(island);
        
        // Ground plane on top
        const groundGeometry = new THREE.PlaneGeometry(100, 100);
        const groundMaterial = new THREE.MeshStandardMaterial({
            color: 0x3d4f3d,
            roughness: 0.95,
            metalness: 0.0
        });
        const ground = new THREE.Mesh(groundGeometry, groundMaterial);
        ground.rotation.x = -Math.PI / 2;
        ground.position.y = 0.01;
        ground.receiveShadow = true;
        this.scene.add(ground);
        
        // Add some terrain variation
        this.addTerrainDetails();
    }

    addTerrainDetails() {
        // Grass patches
        const grassMaterial = new THREE.MeshStandardMaterial({
            color: 0x4a6b4a,
            roughness: 1.0
        });
        
        for (let i = 0; i < 50; i++) {
            const patchGeometry = new THREE.CircleGeometry(
                Math.random() * 3 + 1,
                8
            );
            const patch = new THREE.Mesh(patchGeometry, grassMaterial);
            patch.rotation.x = -Math.PI / 2;
            patch.position.set(
                (Math.random() - 0.5) * 80,
                0.02,
                (Math.random() - 0.5) * 80
            );
            this.scene.add(patch);
        }
    }

    createLighting(timeOfDay) {
        // Ambient light
        const ambientLight = new THREE.AmbientLight(0x404050, 0.4);
        this.scene.add(ambientLight);
        this.ambientLight = ambientLight;
        
        // Directional light (sun)
        const sunLight = new THREE.DirectionalLight(0xffeedd, 1.0);
        sunLight.position.set(50, 100, 30);
        sunLight.castShadow = true;
        sunLight.shadow.mapSize.width = 2048;
        sunLight.shadow.mapSize.height = 2048;
        sunLight.shadow.camera.near = 0.5;
        sunLight.shadow.camera.far = 500;
        sunLight.shadow.camera.left = -100;
        sunLight.shadow.camera.right = 100;
        sunLight.shadow.camera.top = 100;
        sunLight.shadow.camera.bottom = -100;
        this.scene.add(sunLight);
        this.sunLight = sunLight;
        
        // Hemisphere light for sky color
        const hemiLight = new THREE.HemisphereLight(0x88aacc, 0x444422, 0.5);
        this.scene.add(hemiLight);
        this.hemiLight = hemiLight;
        
        this.updateLighting(timeOfDay);
    }

    updateLighting(timeOfDay) {
        this.timeOfDay = timeOfDay;
        
        // Calculate sun position based on time
        const sunAngle = timeOfDay * Math.PI;
        const sunHeight = Math.sin(sunAngle) * 100;
        const sunDist = Math.cos(sunAngle) * 80;
        
        if (this.sunLight) {
            this.sunLight.position.set(sunDist, sunHeight + 20, 30);
            
            // Adjust light color based on time
            if (timeOfDay < 0.2 || timeOfDay > 0.8) {
                // Dawn/dusk - warmer colors
                this.sunLight.color.setHex(0xffaa66);
                this.sunLight.intensity = 0.6;
            } else {
                // Daytime
                this.sunLight.color.setHex(0xffeedd);
                this.sunLight.intensity = 1.0;
            }
        }
    }

    createEnvironmentObjects(objectsData) {
        Object.entries(objectsData).forEach(([id, objData]) => {
            const mesh = this.createObject(objData);
            if (mesh) {
                this.objects[id] = {
                    data: objData,
                    mesh: mesh
                };
                this.scene.add(mesh);
            }
        });
    }

    createObject(data) {
        let mesh;
        const position = new THREE.Vector3(
            data.position.x,
            data.position.y,
            data.position.z
        );
        const scale = new THREE.Vector3(
            data.scale.x,
            data.scale.y,
            data.scale.z
        );

        switch (data.objectType) {
            case 'wall':
                mesh = this.createWall(position, scale, data.rotation);
                break;
            case 'door':
                mesh = this.createDoor(position, scale, data.rotation, data.doorProgress);
                break;
            case 'window':
                mesh = this.createWindow(position, scale, data.rotation);
                break;
            case 'tree':
                mesh = this.createTree(position, scale);
                this.trees.push({ mesh, baseRotation: data.rotation });
                break;
            case 'rock':
                mesh = this.createRock(position, scale, data.rotation);
                break;
            case 'crate':
                mesh = this.createCrate(position, scale, data.rotation);
                break;
            default:
                console.warn('Unknown object type:', data.objectType);
                return null;
        }

        mesh.userData.id = data.id;
        mesh.userData.objectType = data.objectType;

        return mesh;
    }

    createWall(position, scale, rotation) {
        const geometry = new THREE.BoxGeometry(scale.x, scale.y, scale.z);
        
        // Weathered stone material
        const material = new THREE.MeshStandardMaterial({
            color: 0x6b7280,
            roughness: 0.9,
            metalness: 0.1
        });
        
        const mesh = new THREE.Mesh(geometry, material);
        mesh.position.copy(position);
        mesh.rotation.y = rotation || 0;
        mesh.castShadow = true;
        mesh.receiveShadow = true;
        
        // Add erosion details (smaller geometry variations)
        this.addWallDetails(mesh, scale);
        
        return mesh;
    }

    addWallDetails(wallMesh, scale) {
        // Add some visual erosion/cracks
        const crackMaterial = new THREE.MeshStandardMaterial({
            color: 0x4a5568,
            roughness: 1.0
        });
        
        const numCracks = Math.floor(scale.x * scale.y / 5);
        for (let i = 0; i < numCracks; i++) {
            const crackGeom = new THREE.BoxGeometry(
                Math.random() * 0.3 + 0.1,
                Math.random() * 0.5 + 0.2,
                0.1
            );
            const crack = new THREE.Mesh(crackGeom, crackMaterial);
            crack.position.set(
                (Math.random() - 0.5) * scale.x * 0.8,
                (Math.random() - 0.5) * scale.y * 0.8,
                scale.z / 2 + 0.05
            );
            wallMesh.add(crack);
        }
    }

    createDoor(position, scale, rotation, progress = 0) {
        const group = new THREE.Group();
        
        // Door frame
        const frameGeom = new THREE.BoxGeometry(scale.x + 0.4, scale.y + 0.2, scale.z + 0.1);
        const frameMat = new THREE.MeshStandardMaterial({
            color: 0x5a4a3a,
            roughness: 0.8
        });
        const frame = new THREE.Mesh(frameGeom, frameMat);
        group.add(frame);
        
        // Door panel (rusty metal)
        const doorGeom = new THREE.BoxGeometry(scale.x - 0.1, scale.y - 0.1, scale.z);
        const doorMat = new THREE.MeshStandardMaterial({
            color: 0x8b4513,
            roughness: 0.7,
            metalness: 0.6
        });
        const door = new THREE.Mesh(doorGeom, doorMat);
        
        // Pivot point on the left edge
        door.position.x = -scale.x / 2;
        door.geometry.translate(scale.x / 2, 0, 0);
        
        // Apply door opening
        door.rotation.y = progress * Math.PI / 2;
        
        group.add(door);
        group.userData.doorPanel = door;
        
        group.position.copy(position);
        group.rotation.y = rotation || 0;
        group.castShadow = true;
        
        return group;
    }

    createWindow(position, scale, rotation) {
        const group = new THREE.Group();
        
        // Window frame
        const frameGeom = new THREE.BoxGeometry(scale.x + 0.2, scale.y + 0.2, scale.z);
        const frameMat = new THREE.MeshStandardMaterial({
            color: 0x5a4a3a,
            roughness: 0.8
        });
        const frame = new THREE.Mesh(frameGeom, frameMat);
        group.add(frame);
        
        // Broken glass (transparent with cracks)
        const glassGeom = new THREE.PlaneGeometry(scale.x - 0.1, scale.y - 0.1);
        const glassMat = new THREE.MeshStandardMaterial({
            color: 0x88ccff,
            transparent: true,
            opacity: 0.3,
            side: THREE.DoubleSide
        });
        const glass = new THREE.Mesh(glassGeom, glassMat);
        group.add(glass);
        
        group.position.copy(position);
        group.rotation.y = rotation || 0;
        group.castShadow = true;
        
        return group;
    }

    createTree(position, scale) {
        const group = new THREE.Group();
        
        // Trunk
        const trunkGeom = new THREE.CylinderGeometry(
            scale.x * 0.15,
            scale.x * 0.2,
            scale.y * 0.6,
            8
        );
        const trunkMat = new THREE.MeshStandardMaterial({
            color: 0x4a3728,
            roughness: 0.9
        });
        const trunk = new THREE.Mesh(trunkGeom, trunkMat);
        trunk.position.y = scale.y * 0.3;
        trunk.castShadow = true;
        group.add(trunk);
        
        // Foliage (multiple spheres for organic look)
        const foliageMat = new THREE.MeshStandardMaterial({
            color: 0x2d5a27,
            roughness: 0.8
        });
        
        const foliagePositions = [
            { x: 0, y: scale.y * 0.7, z: 0, s: scale.x * 0.8 },
            { x: scale.x * 0.3, y: scale.y * 0.6, z: 0, s: scale.x * 0.5 },
            { x: -scale.x * 0.2, y: scale.y * 0.65, z: scale.z * 0.2, s: scale.x * 0.55 },
        ];
        
        foliagePositions.forEach(pos => {
            const foliageGeom = new THREE.SphereGeometry(pos.s, 8, 8);
            const foliage = new THREE.Mesh(foliageGeom, foliageMat);
            foliage.position.set(pos.x, pos.y, pos.z);
            foliage.castShadow = true;
            group.add(foliage);
        });
        
        group.position.copy(position);
        group.castShadow = true;
        
        return group;
    }

    createRock(position, scale, rotation) {
        // Irregular rock shape
        const geometry = new THREE.DodecahedronGeometry(
            Math.max(scale.x, scale.z) / 2,
            0
        );
        
        // Randomize vertices slightly for natural look
        const posAttr = geometry.getAttribute('position');
        for (let i = 0; i < posAttr.count; i++) {
            posAttr.setXYZ(
                i,
                posAttr.getX(i) * (0.8 + Math.random() * 0.4),
                posAttr.getY(i) * (0.7 + Math.random() * 0.3),
                posAttr.getZ(i) * (0.8 + Math.random() * 0.4)
            );
        }
        geometry.computeVertexNormals();
        
        const material = new THREE.MeshStandardMaterial({
            color: 0x6b7280,
            roughness: 0.95,
            metalness: 0.05
        });
        
        const mesh = new THREE.Mesh(geometry, material);
        mesh.position.copy(position);
        mesh.scale.set(scale.x / 2, scale.y, scale.z / 2);
        mesh.rotation.y = rotation || 0;
        mesh.castShadow = true;
        mesh.receiveShadow = true;
        
        return mesh;
    }

    createCrate(position, scale, rotation) {
        const geometry = new THREE.BoxGeometry(scale.x, scale.y, scale.z);
        
        const material = new THREE.MeshStandardMaterial({
            color: 0x8b7355,
            roughness: 0.85
        });
        
        const mesh = new THREE.Mesh(geometry, material);
        mesh.position.copy(position);
        mesh.rotation.y = rotation || 0;
        mesh.castShadow = true;
        mesh.receiveShadow = true;
        
        // Add wooden slat details
        const slatMat = new THREE.MeshStandardMaterial({
            color: 0x6b5344,
            roughness: 0.9
        });
        
        for (let i = 0; i < 3; i++) {
            const slat = new THREE.Mesh(
                new THREE.BoxGeometry(scale.x + 0.05, 0.1, scale.z + 0.05),
                slatMat
            );
            slat.position.y = (i - 1) * scale.y * 0.35;
            mesh.add(slat);
        }
        
        return mesh;
    }

    createBirds(birdsData) {
        birdsData.forEach((birdData, index) => {
            const bird = this.createBird(birdData);
            this.birds.push(bird);
            this.scene.add(bird.mesh);
        });
    }

    createBird(data) {
        const group = new THREE.Group();
        
        // Simple bird shape
        const bodyGeom = new THREE.SphereGeometry(0.2, 8, 8);
        const bodyMat = new THREE.MeshStandardMaterial({ color: 0x2a2a2a });
        const body = new THREE.Mesh(bodyGeom, bodyMat);
        group.add(body);
        
        // Wings
        const wingGeom = new THREE.BoxGeometry(0.8, 0.05, 0.3);
        const wingMat = new THREE.MeshStandardMaterial({ color: 0x333333 });
        
        const leftWing = new THREE.Mesh(wingGeom, wingMat);
        leftWing.position.x = 0.3;
        group.add(leftWing);
        
        const rightWing = new THREE.Mesh(wingGeom, wingMat);
        rightWing.position.x = -0.3;
        group.add(rightWing);
        
        group.userData.leftWing = leftWing;
        group.userData.rightWing = rightWing;
        
        group.position.set(data.position.x, data.position.y, data.position.z);
        
        return {
            mesh: group,
            data: data,
            wingPhase: Math.random() * Math.PI * 2
        };
    }

    createClouds() {
        // Create clouds below the island
        for (let i = 0; i < 15; i++) {
            const cloud = this.createCloud();
            cloud.position.set(
                (Math.random() - 0.5) * 300,
                -30 - Math.random() * 50,
                (Math.random() - 0.5) * 300
            );
            this.clouds.push({
                mesh: cloud,
                speed: 0.5 + Math.random() * 0.5,
                originalX: cloud.position.x
            });
            this.scene.add(cloud);
        }
    }

    createCloud() {
        const group = new THREE.Group();
        
        const cloudMat = new THREE.MeshStandardMaterial({
            color: 0xffffff,
            transparent: true,
            opacity: 0.8
        });
        
        // Create puffy cloud from multiple spheres
        const numPuffs = 5 + Math.floor(Math.random() * 5);
        for (let i = 0; i < numPuffs; i++) {
            const puffGeom = new THREE.SphereGeometry(
                5 + Math.random() * 10,
                8, 8
            );
            const puff = new THREE.Mesh(puffGeom, cloudMat);
            puff.position.set(
                (Math.random() - 0.5) * 20,
                (Math.random() - 0.5) * 5,
                (Math.random() - 0.5) * 15
            );
            group.add(puff);
        }
        
        return group;
    }

    updateObjects(objectsData) {
        Object.entries(objectsData).forEach(([id, data]) => {
            const obj = this.objects[id];
            if (obj) {
                // Update door animation
                if (data.objectType === 'door' && obj.mesh.userData.doorPanel) {
                    const door = obj.mesh.userData.doorPanel;
                    door.rotation.y = (data.doorProgress || 0) * Math.PI / 2;
                }
            }
        });
    }

    updateBirds(birdsData, deltaTime) {
        birdsData.forEach((data, i) => {
            if (i < this.birds.length) {
                const bird = this.birds[i];
                
                // Update position
                bird.mesh.position.set(
                    data.position.x,
                    data.position.y,
                    data.position.z
                );
                
                // Animate wings
                bird.wingPhase += deltaTime * 15;
                const wingAngle = Math.sin(bird.wingPhase) * 0.5;
                
                if (bird.mesh.userData.leftWing) {
                    bird.mesh.userData.leftWing.rotation.z = wingAngle;
                }
                if (bird.mesh.userData.rightWing) {
                    bird.mesh.userData.rightWing.rotation.z = -wingAngle;
                }
                
                // Face movement direction
                if (data.velocity.x !== 0 || data.velocity.z !== 0) {
                    bird.mesh.rotation.y = Math.atan2(
                        data.velocity.x,
                        data.velocity.z
                    );
                }
            }
        });
    }

    update(deltaTime, gameState) {
        this.time += deltaTime;
        
        // Update environment from game state
        if (gameState) {
            this.updateLighting(gameState.timeOfDay);
            this.updateObjects(gameState.objects);
            this.updateBirds(gameState.birds, deltaTime);
            this.windStrength = gameState.windStrength;
            this.windDirection = gameState.windDirection;
        }
        
        // Animate trees swaying
        this.trees.forEach((tree, i) => {
            const swayAmount = this.windStrength * 0.1;
            tree.mesh.rotation.z = Math.sin(this.time * 0.5 + i) * swayAmount;
            tree.mesh.rotation.x = Math.cos(this.time * 0.3 + i * 0.5) * swayAmount * 0.5;
        });
        
        // Animate clouds
        this.clouds.forEach(cloud => {
            cloud.mesh.position.x += cloud.speed * deltaTime * 2;
            
            // Wrap around
            if (cloud.mesh.position.x > 200) {
                cloud.mesh.position.x = -200;
            }
        });
    }
}

// Export
window.WorldRenderer = WorldRenderer;
