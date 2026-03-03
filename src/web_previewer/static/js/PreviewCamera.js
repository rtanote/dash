/**
 * Preview camera that simulates the HASH renderer's perspective.
 */
import * as THREE from 'three';

export class PreviewCamera {
    constructor(canvas, sharedScene) {
        this.canvas = canvas;
        this.scene = sharedScene;
        this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
        this.renderer.setPixelRatio(window.devicePixelRatio);

        // Start with default camera
        this.camera = new THREE.PerspectiveCamera(60, 1, 1, 10000);
        this.camera.up.set(0, 0, 1);
        this.resize();
    }

    /**
     * Update camera to match HASH renderer perspective.
     * @param {number[]} eye - Camera position [x, y, z]
     * @param {number[]} lookAt - Look-at point [x, y, z]
     * @param {number} du - HASH du parameter (half-screen width)
     * @param {number[]} up - Up vector [x, y, z]
     */
    updateCamera(eye, lookAt, du, up) {
        // Calculate FOV from du
        // In HASH: ray_dir = normalize(u*uu + v*vv - ww)
        // where ww = eye - look_at (direction vector)
        // u_max = du (at screen edge), so half_angle = atan(du / |ww|)
        const dx = eye[0] - lookAt[0];
        const dy = eye[1] - lookAt[1];
        const dz = eye[2] - lookAt[2];
        const dist = Math.sqrt(dx * dx + dy * dy + dz * dz);

        if (dist < 0.01) return;

        // Horizontal half-FOV
        const halfFovH = Math.atan(du / dist);
        // CRT aspect correction: pixels are 1.5x wide
        const aspectCRT = 1.5;
        const halfFovV = Math.atan(du / dist / aspectCRT);
        const fovDeg = 2 * halfFovV * 180 / Math.PI;

        this.camera.fov = Math.max(5, Math.min(120, fovDeg));
        this.camera.position.set(eye[0], eye[1], eye[2]);
        this.camera.up.set(up[0], up[1], up[2]);
        this.camera.lookAt(lookAt[0], lookAt[1], lookAt[2]);
        this.camera.updateProjectionMatrix();
    }

    resize() {
        const w = this.canvas.parentElement.clientWidth;
        const h = this.canvas.parentElement.clientHeight;
        this.renderer.setSize(w, h);
        this.camera.aspect = w / h;
        this.camera.updateProjectionMatrix();
    }

    render() {
        this.renderer.render(this.scene, this.camera);
    }
}
