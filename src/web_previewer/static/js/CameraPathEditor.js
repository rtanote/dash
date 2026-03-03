/**
 * Camera path visualization - keyframe markers and spline curves.
 */
import * as THREE from 'three';
import { sampleEyePath, sampleLookAtPath } from './SplineEngine.js';

export class CameraPathEditor {
    constructor(sceneView) {
        this.sceneView = sceneView;
        this.group = sceneView.pathGroup;
        this.keyframeMarkers = [];
        this.eyeCurve = null;
        this.lookAtCurve = null;
        this.viewLines = [];
        this.selectedIndex = -1;
        this.onSelect = null; // callback(index)

        // Raycaster for click selection
        this.raycaster = new THREE.Raycaster();
        this.raycaster.params.Points = { threshold: 5 };
        this.mouse = new THREE.Vector2();

        sceneView.canvas.addEventListener('click', (e) => this._onClick(e));
    }

    updatePath(cameraPath) {
        this._clear();
        if (!cameraPath) return;

        const cp = cameraPath.camera_path || cameraPath;
        const kfs = cp.keyframes || [];

        // Keyframe markers
        for (let i = 0; i < kfs.length; i++) {
            const kf = kfs[i];
            // Eye marker (cone)
            const eyeGeom = new THREE.ConeGeometry(4, 10, 8);
            eyeGeom.rotateX(Math.PI / 2);
            const eyeMat = new THREE.MeshBasicMaterial({
                color: i === this.selectedIndex ? 0xffff00 : 0x00ffff,
            });
            const eyeMesh = new THREE.Mesh(eyeGeom, eyeMat);
            eyeMesh.position.set(kf.eye[0], kf.eye[1], kf.eye[2]);
            eyeMesh.userData = { type: 'keyframe', index: i };
            this.group.add(eyeMesh);
            this.keyframeMarkers.push(eyeMesh);

            // Look-at marker (small sphere)
            const laGeom = new THREE.SphereGeometry(3, 8, 6);
            const laMat = new THREE.MeshBasicMaterial({
                color: i === this.selectedIndex ? 0xffff00 : 0xff8800,
                transparent: true,
                opacity: 0.7,
            });
            const laMesh = new THREE.Mesh(laGeom, laMat);
            laMesh.position.set(kf.look_at[0], kf.look_at[1], kf.look_at[2]);
            this.group.add(laMesh);
            this.keyframeMarkers.push(laMesh);

            // View direction line
            const lineGeom = new THREE.BufferGeometry().setFromPoints([
                new THREE.Vector3(kf.eye[0], kf.eye[1], kf.eye[2]),
                new THREE.Vector3(kf.look_at[0], kf.look_at[1], kf.look_at[2]),
            ]);
            const lineMat = new THREE.LineBasicMaterial({
                color: 0x444466,
                transparent: true,
                opacity: 0.4,
            });
            const line = new THREE.Line(lineGeom, lineMat);
            this.group.add(line);
            this.viewLines.push(line);
        }

        // Eye path spline curve
        if (kfs.length >= 2) {
            const eyePoints = sampleEyePath(cameraPath);
            const eyeGeom = new THREE.BufferGeometry().setFromPoints(
                eyePoints.map(p => new THREE.Vector3(p[0], p[1], p[2]))
            );
            const eyeMat = new THREE.LineBasicMaterial({ color: 0x00ffff, linewidth: 2 });
            this.eyeCurve = new THREE.Line(eyeGeom, eyeMat);
            this.group.add(this.eyeCurve);

            // Look-at path spline curve (dashed)
            const laPoints = sampleLookAtPath(cameraPath);
            const laGeom = new THREE.BufferGeometry().setFromPoints(
                laPoints.map(p => new THREE.Vector3(p[0], p[1], p[2]))
            );
            const laMat = new THREE.LineDashedMaterial({
                color: 0xff8800,
                dashSize: 5,
                gapSize: 3,
            });
            this.lookAtCurve = new THREE.Line(laGeom, laMat);
            this.lookAtCurve.computeLineDistances();
            this.group.add(this.lookAtCurve);
        }
    }

    /**
     * Update the camera position indicator for current playback time.
     */
    updateIndicator(eye, lookAt) {
        if (!this._indicator) {
            const geom = new THREE.SphereGeometry(5, 12, 8);
            const mat = new THREE.MeshBasicMaterial({ color: 0xff0066 });
            this._indicator = new THREE.Mesh(geom, mat);
            this.group.add(this._indicator);

            // Line from eye to lookAt
            this._indicatorLine = new THREE.Line(
                new THREE.BufferGeometry(),
                new THREE.LineBasicMaterial({ color: 0xff0066, linewidth: 2 })
            );
            this.group.add(this._indicatorLine);
        }
        this._indicator.position.set(eye[0], eye[1], eye[2]);

        // Update indicator line
        const positions = new Float32Array([
            eye[0], eye[1], eye[2],
            lookAt[0], lookAt[1], lookAt[2],
        ]);
        this._indicatorLine.geometry.dispose();
        this._indicatorLine.geometry = new THREE.BufferGeometry();
        this._indicatorLine.geometry.setAttribute(
            'position', new THREE.BufferAttribute(positions, 3)
        );
    }

    setSelected(index) {
        this.selectedIndex = index;
    }

    _clear() {
        while (this.group.children.length > 0) {
            const obj = this.group.children[0];
            obj.geometry?.dispose();
            obj.material?.dispose();
            this.group.remove(obj);
        }
        this.keyframeMarkers = [];
        this.viewLines = [];
        this.eyeCurve = null;
        this.lookAtCurve = null;
        this._indicator = null;
        this._indicatorLine = null;
    }

    _onClick(event) {
        const rect = this.sceneView.canvas.getBoundingClientRect();
        this.mouse.x = ((event.clientX - rect.left) / rect.width) * 2 - 1;
        this.mouse.y = -((event.clientY - rect.top) / rect.height) * 2 + 1;

        this.raycaster.setFromCamera(this.mouse, this.sceneView.camera);

        // Only test keyframe cone markers (every other marker in the array)
        const cones = this.keyframeMarkers.filter((_, i) => i % 2 === 0);
        const intersects = this.raycaster.intersectObjects(cones);

        if (intersects.length > 0) {
            const idx = intersects[0].object.userData.index;
            if (this.onSelect) this.onSelect(idx);
        } else {
            if (this.onSelect) this.onSelect(-1);
        }
    }
}
