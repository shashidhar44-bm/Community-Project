/**
 * CraftConnect - 3D Handicraft Visualizer Engine
 * Built with Three.js & OrbitControls
 * Supports procedural heritage craft models and custom GLB/GLTF loading.
 */

window.Craft3D = (function () {
    const activeViewers = new Map();

    // Helper to generate dynamic canvas textures
    function createWoodTexture() {
        const canvas = document.createElement('canvas');
        canvas.width = 512;
        canvas.height = 512;
        const ctx = canvas.getContext('2d');
        
        ctx.fillStyle = '#4a2c1b';
        ctx.fillRect(0, 0, 512, 512);

        // Grain lines
        for (let i = 0; i < 120; i++) {
            ctx.fillStyle = i % 2 === 0 ? 'rgba(74, 38, 20, 0.4)' : 'rgba(107, 56, 31, 0.3)';
            ctx.fillRect(0, Math.sin(i * 0.2) * 50 + i * 4.5, 512, 3);
        }
        return new THREE.CanvasTexture(canvas);
    }

    function createTerracottaTexture() {
        const canvas = document.createElement('canvas');
        canvas.width = 512;
        canvas.height = 512;
        const ctx = canvas.getContext('2d');

        ctx.fillStyle = '#b8512e';
        ctx.fillRect(0, 0, 512, 512);

        // Clay specks
        for (let i = 0; i < 4000; i++) {
            const x = Math.random() * 512;
            const y = Math.random() * 512;
            const r = Math.random() * 1.5;
            ctx.fillStyle = Math.random() > 0.5 ? 'rgba(255, 230, 200, 0.15)' : 'rgba(80, 30, 10, 0.15)';
            ctx.beginPath();
            ctx.arc(x, y, r, 0, Math.PI * 2);
            ctx.fill();
        }

        // Decorative band rings
        ctx.fillStyle = 'rgba(255, 240, 220, 0.7)';
        ctx.fillRect(0, 180, 512, 10);
        ctx.fillRect(0, 200, 512, 6);
        ctx.fillRect(0, 310, 512, 8);
        return new THREE.CanvasTexture(canvas);
    }

    function createMadhubaniCanvasTexture() {
        const canvas = document.createElement('canvas');
        canvas.width = 512;
        canvas.height = 512;
        const ctx = canvas.getContext('2d');

        // Warm parchment canvas base
        ctx.fillStyle = '#f5eedb';
        ctx.fillRect(0, 0, 512, 512);

        // Ornate border
        ctx.lineWidth = 14;
        ctx.strokeStyle = '#8B2500';
        ctx.strokeRect(10, 10, 492, 492);
        ctx.lineWidth = 4;
        ctx.strokeStyle = '#006400';
        ctx.strokeRect(26, 26, 460, 460);

        // Sacred Tree of Life Trunk
        ctx.fillStyle = '#4a2c1b';
        ctx.beginPath();
        ctx.moveTo(230, 470);
        ctx.quadraticCurveTo(256, 320, 256, 220);
        ctx.quadraticCurveTo(270, 350, 282, 470);
        ctx.fill();

        // Branches and leaves
        const colors = ['#006400', '#B8860B', '#C8321B', '#2E8B57'];
        for (let i = 0; i < 36; i++) {
            const angle = (i / 36) * Math.PI * 2;
            const r = 110 + (i % 3) * 35;
            const x = 256 + Math.cos(angle) * r;
            const y = 220 + Math.sin(angle) * (r * 0.85);

            ctx.fillStyle = colors[i % colors.length];
            ctx.beginPath();
            ctx.ellipse(x, y, 16, 9, angle, 0, Math.PI * 2);
            ctx.fill();
            ctx.strokeStyle = '#1a1a1a';
            ctx.lineWidth = 1.5;
            ctx.stroke();
        }

        // Two folk birds perched
        ctx.fillStyle = '#C8321B';
        ctx.beginPath();
        ctx.ellipse(220, 190, 14, 8, -0.4, 0, Math.PI * 2);
        ctx.fill();
        ctx.beginPath();
        ctx.ellipse(290, 190, 14, 8, 0.4, 0, Math.PI * 2);
        ctx.fill();

        // Sun motif in top corner
        ctx.fillStyle = '#DAA520';
        ctx.beginPath();
        ctx.arc(80, 80, 24, 0, Math.PI * 2);
        ctx.fill();

        return new THREE.CanvasTexture(canvas);
    }

    function createBambooTexture() {
        const canvas = document.createElement('canvas');
        canvas.width = 512;
        canvas.height = 512;
        const ctx = canvas.getContext('2d');

        ctx.fillStyle = '#d8b589';
        ctx.fillRect(0, 0, 512, 512);

        // Bamboo lattice strips
        ctx.strokeStyle = 'rgba(160, 110, 60, 0.5)';
        ctx.lineWidth = 4;
        for (let i = -512; i < 1024; i += 24) {
            ctx.beginPath();
            ctx.moveTo(i, 0);
            ctx.lineTo(i + 512, 512);
            ctx.stroke();

            ctx.beginPath();
            ctx.moveTo(i + 512, 0);
            ctx.lineTo(i, 512);
            ctx.stroke();
        }
        return new THREE.CanvasTexture(canvas);
    }

    // Reference-inspired Artisan Packaging Box Texture
    function createArtisanBoxTexture() {
        const canvas = document.createElement('canvas');
        canvas.width = 1024;
        canvas.height = 1024;
        const ctx = canvas.getContext('2d');

        // Unbleached linen paper background
        ctx.fillStyle = '#f4efe6';
        ctx.fillRect(0, 0, 1024, 1024);

        // Subtle paper fiber grain
        for (let i = 0; i < 9000; i++) {
            const x = Math.random() * 1024;
            const y = Math.random() * 1024;
            ctx.fillStyle = Math.random() > 0.5 ? 'rgba(230, 220, 205, 0.5)' : 'rgba(180, 165, 145, 0.25)';
            ctx.fillRect(x, y, 1.5, 1.5);
        }

        const terracottaInk = '#9d4f36';
        const darkTerracotta = '#783822';

        // Honeycomb Hexagon Lattice
        function drawHex(cx, cy, r) {
            ctx.beginPath();
            for (let i = 0; i < 6; i++) {
                const angle = (Math.PI / 3) * i;
                const hx = cx + r * Math.cos(angle);
                const hy = cy + r * Math.sin(angle);
                if (i === 0) ctx.moveTo(hx, hy);
                else ctx.lineTo(hx, hy);
            }
            ctx.closePath();
        }

        // Diagonal Honeycomb cluster across top-right
        ctx.strokeStyle = terracottaInk;
        ctx.lineWidth = 3.5;
        const hexRadius = 42;
        const hexWidth = hexRadius * Math.sqrt(3);
        const hexHeight = hexRadius * 1.5;

        for (let row = 0; row < 12; row++) {
            for (let col = 0; col < 14; col++) {
                const cx = 340 + col * hexWidth + (row % 2 ? hexWidth / 2 : 0);
                const cy = 20 + row * hexHeight;
                if (cx + cy > 420 && cx + cy < 1650) {
                    drawHex(cx, cy, hexRadius - 2);
                    ctx.stroke();

                    // Linocut hatching
                    if ((row + col) % 3 === 0) {
                        ctx.save();
                        ctx.clip();
                        ctx.lineWidth = 1.2;
                        ctx.strokeStyle = 'rgba(157, 79, 54, 0.35)';
                        for (let l = -50; l < 50; l += 5) {
                            ctx.beginPath();
                            ctx.moveTo(cx - 30 + l, cy - 30);
                            ctx.lineTo(cx + 30 + l, cy + 30);
                            ctx.stroke();
                        }
                        ctx.restore();
                        ctx.strokeStyle = terracottaInk;
                        ctx.lineWidth = 3.5;
                    }
                }
            }
        }

        // Botanical Poppies & Wildflowers (bottom and left)
        function drawFlower(fx, fy, scale) {
            ctx.save();
            ctx.translate(fx, fy);
            ctx.scale(scale, scale);
            ctx.strokeStyle = darkTerracotta;
            ctx.fillStyle = 'rgba(157, 79, 54, 0.15)';
            ctx.lineWidth = 2.5;

            // Center
            ctx.beginPath();
            ctx.arc(0, 0, 24, 0, Math.PI * 2);
            ctx.fillStyle = '#6b321e';
            ctx.fill();
            ctx.stroke();

            // Radiating stamens
            for (let s = 0; s < 18; s++) {
                const sa = (s / 18) * Math.PI * 2;
                ctx.beginPath();
                ctx.moveTo(Math.cos(sa) * 24, Math.sin(sa) * 24);
                ctx.lineTo(Math.cos(sa) * 42, Math.sin(sa) * 42);
                ctx.stroke();
            }

            // Petals
            for (let p = 0; p < 5; p++) {
                const pa = (p / 5) * Math.PI * 2;
                ctx.beginPath();
                ctx.arc(Math.cos(pa) * 65, Math.sin(pa) * 65, 52, 0, Math.PI * 2);
                ctx.fillStyle = 'rgba(157, 79, 54, 0.12)';
                ctx.fill();
                ctx.stroke();
            }
            ctx.restore();
        }

        drawFlower(220, 830, 1.4);
        drawFlower(680, 880, 1.1);
        drawFlower(140, 560, 0.9);

        // Illustrated Honeybees
        function drawBee(bx, by, angle, bScale) {
            ctx.save();
            ctx.translate(bx, by);
            ctx.rotate(angle);
            ctx.scale(bScale, bScale);
            ctx.strokeStyle = darkTerracotta;
            ctx.fillStyle = '#9d4f36';
            ctx.lineWidth = 2;

            // Abdomen with stripes
            ctx.beginPath();
            ctx.ellipse(0, 12, 18, 32, 0, 0, Math.PI * 2);
            ctx.stroke();
            for (let st = -12; st <= 28; st += 7) {
                ctx.beginPath();
                ctx.moveTo(-15, st);
                ctx.lineTo(15, st);
                ctx.stroke();
            }

            // Thorax
            ctx.beginPath();
            ctx.ellipse(0, -18, 15, 17, 0, 0, Math.PI * 2);
            ctx.fill();
            ctx.stroke();

            // Head
            ctx.beginPath();
            ctx.arc(0, -34, 9, 0, Math.PI * 2);
            ctx.fill();

            // Wings
            ctx.fillStyle = 'rgba(244, 239, 230, 0.75)';
            ctx.beginPath();
            ctx.ellipse(-32, -12, 14, 40, -0.6, 0, Math.PI * 2);
            ctx.fill();
            ctx.stroke();

            ctx.beginPath();
            ctx.ellipse(32, -12, 14, 40, 0.6, 0, Math.PI * 2);
            ctx.fill();
            ctx.stroke();

            ctx.restore();
        }

        drawBee(520, 480, -0.3, 1.0);
        drawBee(360, 240, 0.5, 0.85);
        drawBee(780, 390, -0.8, 0.9);
        drawBee(780, 820, 0.2, 1.1);

        // Reference Typographic Stamp Badge Box
        ctx.strokeStyle = darkTerracotta;
        ctx.lineWidth = 3;
        ctx.fillStyle = darkTerracotta;

        const bx = 60, by = 60, bw = 400, bh = 240;
        ctx.strokeRect(bx, by, bw, bh);

        ctx.beginPath();
        ctx.moveTo(bx, by + 60);
        ctx.lineTo(bx + bw, by + 60);
        ctx.moveTo(bx, by + 130);
        ctx.lineTo(bx + bw, by + 130);
        ctx.moveTo(bx, by + 185);
        ctx.lineTo(bx + bw, by + 185);
        ctx.moveTo(bx + 260, by);
        ctx.lineTo(bx + 260, by + 130);
        ctx.stroke();

        ctx.font = 'bold 22px "Plus Jakarta Sans", sans-serif';
        ctx.fillText('PARABEN and', bx + 16, by + 32);
        ctx.font = '16px "Plus Jakarta Sans", sans-serif';
        ctx.fillText('PHTHALATE-FREE', bx + 16, by + 52);

        ctx.font = 'bold 42px "Cinzel", Georgia, serif';
        ctx.fillText('60', bx + 275, by + 48);
        ctx.font = 'bold 13px "Plus Jakarta Sans", sans-serif';
        ctx.fillText('HOURS', bx + 340, by + 34);
        ctx.fillText('BURN TIME', bx + 340, by + 50);

        ctx.font = 'bold 15px "Plus Jakarta Sans", sans-serif';
        ctx.fillText('CRACKLING FSC-CERTIFIED WOODEN WICKS', bx + 14, by + 100);

        ctx.font = 'bold 18px "Plus Jakarta Sans", sans-serif';
        ctx.fillText('SMALL BATCH', bx + 16, by + 162);
        ctx.fillText('HAND-POURED', bx + 220, by + 162);

        ctx.font = 'italic bold 28px "Cinzel", Georgia, serif';
        ctx.fillText('light me up!', bx + 60, by + 220);

        // Circular Stamp
        ctx.save();
        ctx.translate(bx + 325, by + 215);
        ctx.beginPath();
        ctx.arc(0, 0, 24, 0, Math.PI * 2);
        ctx.setLineDash([3, 3]);
        ctx.stroke();
        ctx.font = 'bold 8px "Plus Jakarta Sans", sans-serif';
        ctx.fillText('• CRAFTCONNECT •', -36, -26);
        ctx.fillText('100% ARTISAN', -28, 3);
        ctx.restore();

        return new THREE.CanvasTexture(canvas);
    }

    // Builder for Procedural Models
    function buildCraftModel(modelKey) {
        const group = new THREE.Group();

        switch (modelKey) {
            case 'vase_terracotta': {
                // Lathe curve for pottery vase
                const points = [];
                points.push(new THREE.Vector2(0.8, 0));
                points.push(new THREE.Vector2(1.2, 0.2));
                points.push(new THREE.Vector2(1.6, 0.8));
                points.push(new THREE.Vector2(1.75, 1.4));
                points.push(new THREE.Vector2(1.3, 2.2));
                points.push(new THREE.Vector2(0.65, 2.7));
                points.push(new THREE.Vector2(0.6, 3.2));
                points.push(new THREE.Vector2(0.9, 3.6));
                points.push(new THREE.Vector2(0.85, 3.7));
                points.push(new THREE.Vector2(0.7, 3.6));
                points.push(new THREE.Vector2(0.5, 3.2));
                points.push(new THREE.Vector2(0.5, 2.6));
                points.push(new THREE.Vector2(1.1, 1.8));
                points.push(new THREE.Vector2(1.4, 1.0));
                points.push(new THREE.Vector2(0.6, 0.1));

                const latheGeo = new THREE.LatheGeometry(points, 48);
                const terracottaTex = createTerracottaTexture();
                const mat = new THREE.MeshStandardMaterial({
                    map: terracottaTex,
                    roughness: 0.75,
                    metalness: 0.08,
                    bumpScale: 0.03
                });

                const vaseMesh = new THREE.Mesh(latheGeo, mat);
                vaseMesh.position.y = -1.8;
                vaseMesh.castShadow = true;
                vaseMesh.receiveShadow = true;
                group.add(vaseMesh);

                // Add decorative neck ring
                const ringGeo = new THREE.TorusGeometry(0.68, 0.06, 16, 48);
                const goldMat = new THREE.MeshStandardMaterial({ color: 0xd4af37, metalness: 0.85, roughness: 0.25 });
                const ringMesh = new THREE.Mesh(ringGeo, goldMat);
                ringMesh.rotation.x = Math.PI / 2;
                ringMesh.position.y = 1.0;
                group.add(ringMesh);
                break;
            }

            case 'wooden_box': {
                // Main box base
                const woodTex = createWoodTexture();
                const woodMat = new THREE.MeshStandardMaterial({
                    map: woodTex,
                    roughness: 0.55,
                    metalness: 0.1
                });
                const brassMat = new THREE.MeshStandardMaterial({
                    color: 0xd4a017,
                    metalness: 0.9,
                    roughness: 0.25
                });

                const boxGeo = new THREE.BoxGeometry(3.0, 1.6, 2.0);
                const boxMesh = new THREE.Mesh(boxGeo, woodMat);
                boxMesh.position.y = -0.3;
                boxMesh.castShadow = true;
                group.add(boxMesh);

                // Box Lid
                const lidGeo = new THREE.BoxGeometry(3.1, 0.45, 2.1);
                const lidMesh = new THREE.Mesh(lidGeo, woodMat);
                lidMesh.position.y = 0.72;
                lidMesh.castShadow = true;
                group.add(lidMesh);

                // Brass Corner Brackets
                const cornerPositions = [
                    [1.52, -0.3, 1.02], [-1.52, -0.3, 1.02],
                    [1.52, -0.3, -1.02], [-1.52, -0.3, -1.02]
                ];
                cornerPositions.forEach(pos => {
                    const bracket = new THREE.Mesh(new THREE.BoxGeometry(0.12, 1.4, 0.12), brassMat);
                    bracket.position.set(...pos);
                    group.add(bracket);
                });

                // Front brass latch
                const latch = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.16, 0.4, 16), brassMat);
                latch.rotation.x = Math.PI / 2;
                latch.position.set(0, 0.45, 1.08);
                group.add(latch);

                const handle = new THREE.Mesh(new THREE.TorusGeometry(0.18, 0.04, 8, 24), brassMat);
                handle.position.set(0, 0.2, 1.09);
                group.add(handle);
                break;
            }

            case 'jewelry_necklace': {
                const goldMat = new THREE.MeshStandardMaterial({
                    color: 0xf5b700,
                    metalness: 0.92,
                    roughness: 0.2
                });
                const emeraldMat = new THREE.MeshPhysicalMaterial({
                    color: 0x037a4b,
                    transmission: 0.6,
                    roughness: 0.1,
                    metalness: 0.1,
                    reflectivity: 0.9
                });
                const rubyMat = new THREE.MeshPhysicalMaterial({
                    color: 0x9b111e,
                    transmission: 0.5,
                    roughness: 0.15,
                    metalness: 0.2
                });
                const pearlMat = new THREE.MeshStandardMaterial({
                    color: 0xfffaf0,
                    roughness: 0.2,
                    metalness: 0.15
                });

                // Neck choker arc
                const arcGeo = new THREE.TorusGeometry(1.5, 0.08, 16, 48, Math.PI * 1.3);
                const arcMesh = new THREE.Mesh(arcGeo, goldMat);
                arcMesh.rotation.z = -Math.PI * 0.65;
                group.add(arcMesh);

                // Central Kundan Medallion
                const medGeo = new THREE.CylinderGeometry(0.8, 0.8, 0.15, 32);
                const medallion = new THREE.Mesh(medGeo, goldMat);
                medallion.rotation.x = Math.PI / 2;
                medallion.position.y = -1.2;
                group.add(medallion);

                // Center faceted Emerald
                const gemGeo = new THREE.OctahedronGeometry(0.42, 1);
                const gem = new THREE.Mesh(gemGeo, emeraldMat);
                gem.position.set(0, -1.2, 0.12);
                gem.scale.set(1, 1, 0.5);
                group.add(gem);

                // Surrounding Ruby cabochons
                for (let i = 0; i < 8; i++) {
                    const angle = (i / 8) * Math.PI * 2;
                    const r = 0.6;
                    const subGem = new THREE.Mesh(new THREE.SphereGeometry(0.1, 12, 12), rubyMat);
                    subGem.position.set(Math.cos(angle) * r, -1.2 + Math.sin(angle) * r, 0.1);
                    group.add(subGem);
                }

                // Hanging Pearl drop
                const drop = new THREE.Mesh(new THREE.SphereGeometry(0.25, 24, 24), pearlMat);
                drop.scale.set(0.7, 1.4, 0.7);
                drop.position.set(0, -2.15, 0);
                group.add(drop);
                break;
            }

            case 'madhubani_canvas': {
                // Easel and Stretched Canvas
                const woodTex = createWoodTexture();
                const woodMat = new THREE.MeshStandardMaterial({ map: woodTex, roughness: 0.6 });
                const canvasTex = createMadhubaniCanvasTexture();
                const canvasMat = new THREE.MeshStandardMaterial({
                    map: canvasTex,
                    roughness: 0.85,
                    metalness: 0.05
                });

                // Stretched Canvas panel
                const panelGeo = new THREE.BoxGeometry(2.8, 3.4, 0.15);
                const panelMesh = new THREE.Mesh(panelGeo, canvasMat);
                panelMesh.position.set(0, 0.3, 0);
                panelMesh.castShadow = true;
                group.add(panelMesh);

                // Outer Teak Frame
                const frameMat = new THREE.MeshStandardMaterial({ color: 0x3d2314, roughness: 0.4 });
                const topBar = new THREE.Mesh(new THREE.BoxGeometry(3.05, 0.15, 0.22), frameMat);
                topBar.position.set(0, 2.05, 0);
                group.add(topBar);

                const bottomBar = new THREE.Mesh(new THREE.BoxGeometry(3.05, 0.15, 0.22), frameMat);
                bottomBar.position.set(0, -1.45, 0);
                group.add(bottomBar);

                const leftBar = new THREE.Mesh(new THREE.BoxGeometry(0.15, 3.65, 0.22), frameMat);
                leftBar.position.set(-1.45, 0.3, 0);
                group.add(leftBar);

                const rightBar = new THREE.Mesh(new THREE.BoxGeometry(0.15, 3.65, 0.22), frameMat);
                rightBar.position.set(1.45, 0.3, 0);
                group.add(rightBar);
                break;
            }

            case 'handloom_stole': {
                // Flowing draped silk roll / fabric folds
                const silkMat = new THREE.MeshPhysicalMaterial({
                    color: 0x8b1e2d, // Rich Banarasi Crimson
                    roughness: 0.35,
                    metalness: 0.2,
                    sheen: 1.0,
                    sheenRoughness: 0.3,
                    sheenColor: new THREE.Color(0xffd700)
                });
                const goldZariMat = new THREE.MeshStandardMaterial({
                    color: 0xd4af37,
                    metalness: 0.9,
                    roughness: 0.25
                });

                // Cylinder drape
                const drapeGeo = new THREE.CylinderGeometry(1.1, 1.3, 3.2, 32, 16, true);
                const drapeMesh = new THREE.Mesh(drapeGeo, silkMat);
                drapeMesh.position.y = 0;
                group.add(drapeMesh);

                // Metallic Gold Zari Borders
                const topBorder = new THREE.Mesh(new THREE.TorusGeometry(1.12, 0.07, 16, 48), goldZariMat);
                topBorder.rotation.x = Math.PI / 2;
                topBorder.position.y = 1.45;
                group.add(topBorder);

                const bottomBorder = new THREE.Mesh(new THREE.TorusGeometry(1.32, 0.08, 16, 48), goldZariMat);
                bottomBorder.rotation.x = Math.PI / 2;
                bottomBorder.position.y = -1.45;
                group.add(bottomBorder);

                // Draped side tassel ribbons
                for (let i = 0; i < 6; i++) {
                    const tassel = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.08, 0.45, 8), goldZariMat);
                    const angle = (i / 6) * Math.PI;
                    tassel.position.set(Math.cos(angle) * 1.32, -1.75, Math.sin(angle) * 1.32);
                    group.add(tassel);
                }
                break;
            }

            case 'bamboo_basket': {
                // Handcrafted bamboo weave basket
                const bambooTex = createBambooTexture();
                const bambooMat = new THREE.MeshStandardMaterial({
                    map: bambooTex,
                    roughness: 0.7,
                    metalness: 0.05
                });

                // Basket body (lathe)
                const points = [];
                points.push(new THREE.Vector2(0.8, 0));
                points.push(new THREE.Vector2(1.2, 0.3));
                points.push(new THREE.Vector2(1.65, 0.9));
                points.push(new THREE.Vector2(1.85, 1.8));
                points.push(new THREE.Vector2(1.9, 2.0));
                points.push(new THREE.Vector2(1.75, 2.0));
                points.push(new THREE.Vector2(1.5, 0.9));
                points.push(new THREE.Vector2(0.7, 0.1));

                const basketGeo = new THREE.LatheGeometry(points, 32);
                const basketMesh = new THREE.Mesh(basketGeo, bambooMat);
                basketMesh.position.y = -1.0;
                group.add(basketMesh);

                // Cane rim ring
                const rim = new THREE.Mesh(new THREE.TorusGeometry(1.85, 0.1, 16, 32), bambooMat);
                rim.rotation.x = Math.PI / 2;
                rim.position.y = 1.0;
                group.add(rim);

                // Bamboo arch handle
                const handleGeo = new THREE.TorusGeometry(1.85, 0.09, 16, 32, Math.PI);
                const handle = new THREE.Mesh(handleGeo, bambooMat);
                handle.rotation.z = Math.PI;
                handle.position.y = 1.0;
                group.add(handle);
                break;
            }

            case 'brass_diya': {
                // Traditional South Indian Brass Diya / Urli
                const brassMat = new THREE.MeshStandardMaterial({
                    color: 0xcd9b1d,
                    metalness: 0.88,
                    roughness: 0.22
                });

                // Base pedestal
                const pedestal = new THREE.Mesh(new THREE.CylinderGeometry(0.9, 1.3, 0.4, 32), brassMat);
                pedestal.position.y = -1.3;
                group.add(pedestal);

                // Stem column
                const stem = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.35, 1.4, 24), brassMat);
                stem.position.y = -0.5;
                group.add(stem);

                // Diya Bowl / Urli basin
                const basinGeo = new THREE.SphereGeometry(1.6, 32, 16, 0, Math.PI * 2, 0, Math.PI * 0.45);
                const basin = new THREE.Mesh(basinGeo, brassMat);
                basin.rotation.x = Math.PI;
                basin.position.y = 0.5;
                group.add(basin);

                // Wick Spouts
                for (let i = 0; i < 5; i++) {
                    const angle = (i / 5) * Math.PI * 2;
                    const spout = new THREE.Mesh(new THREE.ConeGeometry(0.16, 0.4, 12), brassMat);
                    spout.rotation.z = -Math.PI / 2;
                    spout.rotation.y = angle;
                    spout.position.set(Math.cos(angle) * 1.5, 0.42, Math.sin(angle) * 1.5);
                    group.add(spout);
                }

                // Flame (Flickering emissive mesh + warm point light)
                const flameMat = new THREE.MeshStandardMaterial({
                    color: 0xff6600,
                    emissive: 0xffaa00,
                    emissiveIntensity: 2.0,
                    roughness: 0.1
                });
                const flame = new THREE.Mesh(new THREE.ConeGeometry(0.15, 0.45, 16), flameMat);
                flame.position.set(0, 0.65, 0);
                group.add(flame);

                const flameLight = new THREE.PointLight(0xffa500, 1.8, 8);
                flameLight.position.set(0, 0.8, 0);
                group.add(flameLight);

                // Attach flicker metadata
                group.userData.flame = flame;
                group.userData.flameLight = flameLight;
                break;
            }

            case 'eco_planter': {
                // Terracotta Planter with foliage
                const clayTex = createTerracottaTexture();
                const potMat = new THREE.MeshStandardMaterial({
                    map: clayTex,
                    roughness: 0.8,
                    metalness: 0.05
                });
                const plantMat = new THREE.MeshStandardMaterial({
                    color: 0x2e7d32,
                    roughness: 0.4,
                    metalness: 0.05
                });
                const soilMat = new THREE.MeshStandardMaterial({
                    color: 0x3e2723,
                    roughness: 0.9
                });

                // Pot
                const potGeo = new THREE.CylinderGeometry(1.4, 0.9, 1.8, 32);
                const pot = new THREE.Mesh(potGeo, potMat);
                pot.position.y = -0.5;
                group.add(pot);

                // Soil top
                const soil = new THREE.Mesh(new THREE.CylinderGeometry(1.35, 1.35, 0.1, 32), soilMat);
                soil.position.y = 0.38;
                group.add(soil);

                // Green botanical leaves
                for (let i = 0; i < 9; i++) {
                    const leaf = new THREE.Mesh(new THREE.SphereGeometry(0.4, 16, 12), plantMat);
                    leaf.scale.set(0.4, 1.4, 0.15);
                    const angle = (i / 9) * Math.PI * 2;
                    const tilt = 0.4 + (i % 3) * 0.15;
                    leaf.rotation.set(Math.cos(angle) * tilt, angle, Math.sin(angle) * tilt);
                    leaf.position.set(Math.cos(angle) * 0.45, 0.85 + (i % 2) * 0.25, Math.sin(angle) * 0.45);
                    group.add(leaf);
                }
                break;
            }

            case 'artisan_packaging_box':
            case 'botanical_box':
            case 'candle_box': {
                // Precision Artisan Packaging Box directly inspired by reference packaging
                const boxTex = createArtisanBoxTexture();
                const boxMat = new THREE.MeshStandardMaterial({
                    map: boxTex,
                    roughness: 0.85,
                    metalness: 0.04
                });

                // Main cube carton body
                const boxGeo = new THREE.BoxGeometry(2.3, 2.3, 2.3);
                const boxMesh = new THREE.Mesh(boxGeo, boxMat);
                boxMesh.position.y = 0;
                boxMesh.castShadow = true;
                boxMesh.receiveShadow = true;
                group.add(boxMesh);

                // Top carton tuck-in flap seam
                const flapGeo = new THREE.BoxGeometry(2.32, 0.06, 1.25);
                const flapMat = new THREE.MeshStandardMaterial({
                    map: boxTex,
                    roughness: 0.88,
                    metalness: 0.04
                });
                const flapMesh = new THREE.Mesh(flapGeo, flapMat);
                flapMesh.position.set(0, 1.17, -0.54);
                flapMesh.castShadow = true;
                group.add(flapMesh);

                // Second companion box in background for studio arrangement matching reference
                const companionMesh = new THREE.Mesh(new THREE.BoxGeometry(1.6, 1.6, 1.6), boxMat);
                companionMesh.position.set(-2.4, 0.8, -2.0);
                companionMesh.rotation.y = 0.4;
                companionMesh.castShadow = true;
                companionMesh.receiveShadow = true;
                group.add(companionMesh);

                const companionMesh2 = new THREE.Mesh(new THREE.BoxGeometry(1.5, 1.5, 1.5), boxMat);
                companionMesh2.position.set(2.5, 0.9, -1.8);
                companionMesh2.rotation.y = -0.3;
                companionMesh2.castShadow = true;
                companionMesh2.receiveShadow = true;
                group.add(companionMesh2);
                break;
            }

            default: {
                // Fallback elegant artisan Kalash vase
                return buildCraftModel('vase_terracotta');
            }
        }

        return group;
    }

    class Viewer {
        constructor(containerEl, options = {}) {
            this.container = containerEl;
            this.modelKey = options.modelKey || 'vase_terracotta';
            this.customGlb = options.customGlb || null;
            this.autoRotate = options.autoRotate !== false;
            this.lightMode = 'warm'; // 'warm', 'studio', 'daylight'
            
            this.scene = null;
            this.camera = null;
            this.renderer = null;
            this.controls = null;
            this.craftModel = null;
            this.ambientLight = null;
            this.dirLight1 = null;
            this.dirLight2 = null;
            this.animId = null;

            this.init();
        }

        init() {
            const width = this.container.clientWidth || 400;
            const height = this.container.clientHeight || 400;

            // 1. Scene
            this.scene = new THREE.Scene();
            const isArtisanPackaging = (this.modelKey === 'artisan_packaging_box' || this.modelKey === 'candle_box' || this.modelKey === 'botanical_box');
            this.scene.background = new THREE.Color(isArtisanPackaging ? 0xc57d56 : 0xfcf8f2); // warm terracotta studio backdrop or cream

            // 2. Camera
            this.camera = new THREE.PerspectiveCamera(45, width / height, 0.1, 100);
            this.camera.position.set(3.5, 2.2, 4.8);

            // 3. Renderer
            this.renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
            this.renderer.setSize(width, height);
            this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
            this.renderer.shadowMap.enabled = true;
            this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
            this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
            this.renderer.toneMappingExposure = 1.1;

            this.container.innerHTML = '';
            this.container.appendChild(this.renderer.domElement);

            // 4. Orbit Controls
            if (typeof THREE.OrbitControls !== 'undefined') {
                this.controls = new THREE.OrbitControls(this.camera, this.renderer.domElement);
                this.controls.enableDamping = true;
                this.controls.dampingFactor = 0.05;
                this.controls.autoRotate = this.autoRotate;
                this.controls.autoRotateSpeed = 2.0;
                this.controls.minDistance = 2.0;
                this.controls.maxDistance = 10.0;
                this.controls.maxPolarAngle = Math.PI * 0.85;
            }

            // 5. Lighting
            this.setupLighting();

            // 6. Ground soft shadow plane
            const planeGeo = new THREE.PlaneGeometry(16, 16);
            const planeMat = new THREE.ShadowMaterial({ opacity: 0.18 });
            const ground = new THREE.Mesh(planeGeo, planeMat);
            ground.rotation.x = -Math.PI / 2;
            ground.position.y = -1.82;
            ground.receiveShadow = true;
            this.scene.add(ground);

            // 7. Load or Build Model
            this.loadCraftModel();

            // 8. Add Overlay Controls
            this.buildOverlayControls();

            // 9. Resize Listener
            this.handleResize = this.onResize.bind(this);
            window.addEventListener('resize', this.handleResize);

            // 10. Render Loop
            this.animate = this.animate.bind(this);
            this.animate();
        }

        setupLighting() {
            // Remove existing lights if any
            if (this.ambientLight) this.scene.remove(this.ambientLight);
            if (this.dirLight1) this.scene.remove(this.dirLight1);
            if (this.dirLight2) this.scene.remove(this.dirLight2);

            if (this.lightMode === 'warm') {
                this.ambientLight = new THREE.AmbientLight(0xfff1dc, 1.2);
                this.dirLight1 = new THREE.DirectionalLight(0xffecd2, 1.6);
                this.dirLight1.position.set(5, 8, 5);
                this.dirLight2 = new THREE.DirectionalLight(0xd4af37, 0.8);
                this.dirLight2.position.set(-5, 4, -4);
            } else if (this.lightMode === 'studio') {
                this.ambientLight = new THREE.AmbientLight(0xffffff, 1.4);
                this.dirLight1 = new THREE.DirectionalLight(0xffffff, 1.8);
                this.dirLight1.position.set(6, 10, 6);
                this.dirLight2 = new THREE.DirectionalLight(0xeeeeff, 1.0);
                this.dirLight2.position.set(-6, 3, -5);
            } else {
                // Daylight
                this.ambientLight = new THREE.AmbientLight(0xedf4fa, 1.3);
                this.dirLight1 = new THREE.DirectionalLight(0xfffaed, 2.0);
                this.dirLight1.position.set(4, 9, 3);
                this.dirLight2 = new THREE.DirectionalLight(0x90caf9, 0.6);
                this.dirLight2.position.set(-4, -2, -4);
            }

            this.dirLight1.castShadow = true;
            this.dirLight1.shadow.mapSize.width = 1024;
            this.dirLight1.shadow.mapSize.height = 1024;
            this.dirLight1.shadow.bias = -0.001;

            this.scene.add(this.ambientLight);
            this.scene.add(this.dirLight1);
            this.scene.add(this.dirLight2);
        }

        loadCraftModel() {
            if (this.craftModel) {
                this.scene.remove(this.craftModel);
            }

            // Check if custom GLB supplied and GLTFLoader is available
            if (this.customGlb && typeof THREE.GLTFLoader !== 'undefined') {
                const loader = new THREE.GLTFLoader();
                loader.load(
                    this.customGlb,
                    (gltf) => {
                        this.craftModel = gltf.scene;
                        this.craftModel.traverse((child) => {
                            if (child.isMesh) {
                                child.castShadow = true;
                                child.receiveShadow = true;
                            }
                        });
                        this.scene.add(this.craftModel);
                    },
                    undefined,
                    () => {
                        // On error, gracefully fallback to procedural model
                        this.craftModel = buildCraftModel(this.modelKey);
                        this.scene.add(this.craftModel);
                    }
                );
            } else {
                this.craftModel = buildCraftModel(this.modelKey);
                this.scene.add(this.craftModel);
            }
        }

        buildOverlayControls() {
            const overlay = document.createElement('div');
            overlay.className = 'craft3d-overlay';
            overlay.innerHTML = `
                <div class="craft3d-badge">
                    <span class="craft3d-pulse"></span> 360° 3D Interactive
                </div>
                <div class="craft3d-toolbar">
                    <button type="button" class="craft3d-btn" title="Toggle Auto Rotation" data-action="rotate">
                        🔄
                    </button>
                    <button type="button" class="craft3d-btn" title="Zoom In" data-action="zoom-in">
                        ➕
                    </button>
                    <button type="button" class="craft3d-btn" title="Zoom Out" data-action="zoom-out">
                        ➖
                    </button>
                    <button type="button" class="craft3d-btn" title="Toggle Studio Lighting" data-action="light">
                        💡
                    </button>
                    <button type="button" class="craft3d-btn" title="Reset Viewpoint" data-action="reset">
                        🎯
                    </button>
                </div>
                <div class="craft3d-hint">
                    🖱️ Drag to rotate • Scroll to zoom • Touch supported
                </div>
            `;

            this.container.style.position = 'relative';
            this.container.appendChild(overlay);

            // Attach button click events
            overlay.querySelectorAll('.craft3d-btn').forEach(btn => {
                btn.addEventListener('click', (e) => {
                    e.preventDefault();
                    e.stopPropagation();
                    const action = btn.getAttribute('data-action');
                    if (action === 'rotate') {
                        if (this.controls) {
                            this.controls.autoRotate = !this.controls.autoRotate;
                            btn.classList.toggle('active', this.controls.autoRotate);
                        }
                    } else if (action === 'zoom-in') {
                        if (this.controls) {
                            this.camera.position.multiplyScalar(0.85);
                        }
                    } else if (action === 'zoom-out') {
                        if (this.controls) {
                            this.camera.position.multiplyScalar(1.15);
                        }
                    } else if (action === 'light') {
                        const modes = ['warm', 'studio', 'daylight'];
                        const idx = modes.indexOf(this.lightMode);
                        this.lightMode = modes[(idx + 1) % modes.length];
                        this.setupLighting();
                    } else if (action === 'reset') {
                        this.camera.position.set(3.5, 2.2, 4.8);
                        if (this.controls) this.controls.target.set(0, 0, 0);
                    }
                });
            });
        }

        onResize() {
            if (!this.container || !this.renderer || !this.camera) return;
            const width = this.container.clientWidth;
            const height = this.container.clientHeight;
            if (width > 0 && height > 0) {
                this.camera.aspect = width / height;
                this.camera.updateProjectionMatrix();
                this.renderer.setSize(width, height);
            }
        }

        animate() {
            this.animId = requestAnimationFrame(this.animate);

            // Animate flickering diya flame if present
            if (this.craftModel && this.craftModel.userData && this.craftModel.userData.flame) {
                const time = Date.now() * 0.006;
                const scaleY = 1.0 + Math.sin(time * 3) * 0.12 + Math.cos(time * 7) * 0.08;
                this.craftModel.userData.flame.scale.y = scaleY;
                this.craftModel.userData.flameLight.intensity = 1.8 + Math.sin(time * 5) * 0.4;
            }

            if (this.controls) {
                this.controls.update();
            }

            if (this.renderer && this.scene && this.camera) {
                this.renderer.render(this.scene, this.camera);
            }
        }

        destroy() {
            if (this.animId) cancelAnimationFrame(this.animId);
            window.removeEventListener('resize', this.handleResize);
            if (this.renderer) {
                this.renderer.dispose();
                if (this.renderer.domElement && this.renderer.domElement.parentNode) {
                    this.renderer.domElement.parentNode.removeChild(this.renderer.domElement);
                }
            }
        }
    }

    return {
        mount: function (containerEl, options) {
            if (!containerEl) return null;
            const id = containerEl.id || Math.random().toString(36).substring(7);
            if (activeViewers.has(id)) {
                activeViewers.get(id).destroy();
            }
            const viewer = new Viewer(containerEl, options);
            activeViewers.set(id, viewer);
            return viewer;
        },
        destroy: function (containerId) {
            if (activeViewers.has(containerId)) {
                activeViewers.get(containerId).destroy();
                activeViewers.delete(containerId);
            }
        }
    };
})();
