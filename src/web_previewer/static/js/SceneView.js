/**
 * Three.js 3D scene renderer - displays spheres, ground, and lights from .Hsh data.
 */
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

export class SceneView {
    constructor(canvas) {
        this.canvas = canvas;
        this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
        this.renderer.setPixelRatio(window.devicePixelRatio);
        this.renderer.shadowMap.enabled = true;

        this.scene = new THREE.Scene();
        this.camera = new THREE.PerspectiveCamera(60, 1, 1, 10000);
        this.camera.up.set(0, 0, 1); // Z-up to match HASH
        this.camera.position.set(-300, -300, 200);

        this.controls = new OrbitControls(this.camera, canvas);
        this.controls.target.set(0, 0, 50);
        this.controls.update();

        // Scene object groups
        this.sceneGroup = new THREE.Group();
        this.pathGroup = new THREE.Group();
        this.scene.add(this.sceneGroup);
        this.scene.add(this.pathGroup);

        this._setupDefaultLighting();
        this.resize();
    }

    _setupDefaultLighting() {
        this.scene.add(new THREE.AmbientLight(0x404060, 0.5));
        const dirLight = new THREE.DirectionalLight(0xffffff, 0.8);
        dirLight.position.set(100, -100, 200);
        this.scene.add(dirLight);
    }

    loadScene(sceneData) {
        // Clear existing scene objects
        while (this.sceneGroup.children.length > 0) {
            const obj = this.sceneGroup.children[0];
            obj.geometry?.dispose();
            obj.material?.dispose();
            this.sceneGroup.remove(obj);
        }

        const attrs = sceneData.attributes || [];
        const attrMap = {};
        attrs.forEach(a => { attrMap[a.no] = a; });

        // Add spheres
        for (const s of sceneData.spheres || []) {
            const geom = new THREE.SphereGeometry(s.r, 32, 24);
            const attr = attrMap[s.atr] || { color: [0.7, 0.7, 0.7], refl: 0 };
            const mat = new THREE.MeshStandardMaterial({
                color: new THREE.Color(attr.color[0], attr.color[1], attr.color[2]),
                metalness: Math.min(attr.refl, 1.0),
                roughness: 1.0 - Math.min(attr.refl * 0.5, 1.0),
            });
            const mesh = new THREE.Mesh(geom, mat);
            mesh.position.set(s.v[0], s.v[1], s.v[2]);
            this.sceneGroup.add(mesh);
        }

        // Add light markers
        for (const l of sceneData.lights || []) {
            if (l.atn >= 0) {
                // Spherical light - show as emissive sphere
                const geom = new THREE.SphereGeometry(l.r * 0.3, 16, 12);
                const mat = new THREE.MeshBasicMaterial({
                    color: new THREE.Color(l.color[0], l.color[1], l.color[2]),
                    transparent: true,
                    opacity: 0.6,
                });
                const mesh = new THREE.Mesh(geom, mat);
                mesh.position.set(l.v[0], l.v[1], l.v[2]);
                this.sceneGroup.add(mesh);
            }
        }

        // Ground plane
        const ground = sceneData.ground || {};
        const groundGeom = new THREE.PlaneGeometry(2000, 2000);
        let groundMat;
        if (ground.chkr > 0) {
            // Procedural checkerboard
            groundMat = this._createCheckerMaterial(ground, attrMap);
        } else {
            groundMat = new THREE.MeshStandardMaterial({
                color: 0x444444,
                roughness: 0.9,
                side: THREE.DoubleSide,
            });
        }
        const groundMesh = new THREE.Mesh(groundGeom, groundMat);
        // Plane defaults to XY, we need XY at Z=0 (already correct for Z-up)
        this.sceneGroup.add(groundMesh);

        // Grid helper (on XY plane at Z=0)
        const grid = new THREE.GridHelper(2000, 40, 0x303050, 0x202040);
        grid.rotation.x = Math.PI / 2; // rotate to XY plane
        this.sceneGroup.add(grid);

        // Sky color
        const sky = ground.sky || [0, 0, 0];
        this.scene.background = new THREE.Color(sky[0], sky[1], sky[2]);

        // Center camera on scene
        this._centerOnScene(sceneData);
    }

    _createCheckerMaterial(ground, attrMap) {
        const size = 512;
        const canvas = document.createElement('canvas');
        canvas.width = size;
        canvas.height = size;
        const ctx = canvas.getContext('2d');

        const a1 = attrMap[ground.gnd1] || { color: [0.3, 0.3, 0.3] };
        const a2 = attrMap[ground.gnd2] || { color: [0.6, 0.6, 0.6] };
        const c1 = `rgb(${a1.color.map(v => Math.round(v * 255)).join(',')})`;
        const c2 = `rgb(${a2.color.map(v => Math.round(v * 255)).join(',')})`;

        const cells = 16;
        const cellSize = size / cells;
        for (let y = 0; y < cells; y++) {
            for (let x = 0; x < cells; x++) {
                ctx.fillStyle = (x + y) % 2 === 0 ? c1 : c2;
                ctx.fillRect(x * cellSize, y * cellSize, cellSize, cellSize);
            }
        }

        const texture = new THREE.CanvasTexture(canvas);
        texture.wrapS = THREE.RepeatWrapping;
        texture.wrapT = THREE.RepeatWrapping;
        texture.repeat.set(8, 8);
        return new THREE.MeshStandardMaterial({
            map: texture,
            roughness: 0.9,
            side: THREE.DoubleSide,
        });
    }

    _centerOnScene(sceneData) {
        const spheres = sceneData.spheres || [];
        if (spheres.length === 0) return;

        let cx = 0, cy = 0, cz = 0;
        for (const s of spheres) {
            cx += s.v[0]; cy += s.v[1]; cz += s.v[2];
        }
        cx /= spheres.length; cy /= spheres.length; cz /= spheres.length;

        this.controls.target.set(cx, cy, cz);

        // Position camera at a reasonable distance
        let maxR = 0;
        for (const s of spheres) {
            const dx = s.v[0] - cx, dy = s.v[1] - cy, dz = s.v[2] - cz;
            const d = Math.sqrt(dx * dx + dy * dy + dz * dz) + s.r;
            if (d > maxR) maxR = d;
        }
        const dist = maxR * 3;
        this.camera.position.set(cx - dist * 0.7, cy - dist * 0.7, cz + dist * 0.5);
        this.controls.update();
    }

    resize() {
        const w = this.canvas.parentElement.clientWidth;
        const h = this.canvas.parentElement.clientHeight;
        this.renderer.setSize(w, h);
        this.camera.aspect = w / h;
        this.camera.updateProjectionMatrix();
    }

    render() {
        this.controls.update();
        this.renderer.render(this.scene, this.camera);
    }
}
