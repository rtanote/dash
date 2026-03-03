/**
 * DASH Previewer - Entry point and application state management.
 */
import { SceneView } from './SceneView.js';
import { CameraPathEditor } from './CameraPathEditor.js';
import { Timeline } from './Timeline.js';
import { PreviewCamera } from './PreviewCamera.js';
import { evaluateCameraPath } from './SplineEngine.js';

// --- Application State ---
const state = {
    sceneData: null,
    cameraPath: null,
    selectedKeyframe: -1,
    currentTime: 0,
    isPlaying: false,
    playbackSpeed: 1.0,
    loop: true,
};

// --- Components ---
let sceneView, pathEditor, timeline, previewCam;

// --- DOM refs ---
const sceneSelect = document.getElementById('scene-select');
const pathSelect = document.getElementById('path-select');
const btnNewPath = document.getElementById('btn-new-path');
const btnPlay = document.getElementById('btn-play');
const btnAddKf = document.getElementById('btn-add-kf');
const btnSave = document.getElementById('btn-save');
const btnDeleteKf = document.getElementById('btn-delete-kf');
const timeDisplay = document.getElementById('time-display');
const speedSelect = document.getElementById('speed-select');
const loopToggle = document.getElementById('loop-toggle');
const propsPanel = document.getElementById('properties-panel');

// Property inputs
const propTime = document.getElementById('prop-time');
const propEyeX = document.getElementById('prop-eye-x');
const propEyeY = document.getElementById('prop-eye-y');
const propEyeZ = document.getElementById('prop-eye-z');
const propLaX = document.getElementById('prop-la-x');
const propLaY = document.getElementById('prop-la-y');
const propLaZ = document.getElementById('prop-la-z');
const propDu = document.getElementById('prop-du');
const propEasing = document.getElementById('prop-easing');

// --- Initialize ---
async function init() {
    // Create components
    sceneView = new SceneView(document.getElementById('canvas-main'));
    pathEditor = new CameraPathEditor(sceneView);
    timeline = new Timeline(document.getElementById('timeline-canvas'));
    previewCam = new PreviewCamera(
        document.getElementById('canvas-preview'),
        sceneView.scene
    );

    // Load scene/path lists
    await loadSceneList();
    await loadPathList();

    // Wire up events
    sceneSelect.addEventListener('change', () => loadScene(sceneSelect.value));
    pathSelect.addEventListener('change', () => loadCameraPath(pathSelect.value));
    btnPlay.addEventListener('click', togglePlay);
    speedSelect.addEventListener('change', () => {
        state.playbackSpeed = parseFloat(speedSelect.value);
    });
    loopToggle.addEventListener('change', () => {
        state.loop = loopToggle.checked;
    });

    timeline.onChange = (t) => {
        state.currentTime = t;
        updateAtTime(t);
    };

    pathEditor.onSelect = (idx) => {
        state.selectedKeyframe = idx;
        pathEditor.setSelected(idx);
        pathEditor.updatePath(state.cameraPath);
        updatePropsPanel();
    };

    btnAddKf.addEventListener('click', addKeyframe);
    btnDeleteKf.addEventListener('click', deleteKeyframe);
    btnSave.addEventListener('click', savePath);
    btnNewPath.addEventListener('click', newPath);

    // Property change handlers
    for (const input of [propTime, propEyeX, propEyeY, propEyeZ,
                          propLaX, propLaY, propLaZ, propDu, propEasing]) {
        input.addEventListener('change', applyPropChanges);
    }

    // Window resize
    window.addEventListener('resize', onResize);
    onResize();

    // Load first scene
    if (sceneSelect.options.length > 0) {
        await loadScene(sceneSelect.value);
    }
    if (pathSelect.options.length > 1) {
        pathSelect.selectedIndex = 1;
        await loadCameraPath(pathSelect.value);
    }

    // Start render loop
    animate();
}

// --- Data Loading ---
async function loadSceneList() {
    const res = await fetch('/api/scenes');
    const scenes = await res.json();
    sceneSelect.innerHTML = '';
    for (const s of scenes) {
        const opt = document.createElement('option');
        opt.value = s.path;
        opt.textContent = s.name;
        sceneSelect.appendChild(opt);
    }
}

async function loadPathList() {
    const res = await fetch('/api/camera-paths');
    const paths = await res.json();
    pathSelect.innerHTML = '<option value="">-- none --</option>';
    for (const p of paths) {
        const opt = document.createElement('option');
        opt.value = p.path;
        opt.textContent = p.name;
        pathSelect.appendChild(opt);
    }
}

async function loadScene(filename) {
    if (!filename) return;
    const res = await fetch(`/api/scene/${filename}`);
    state.sceneData = await res.json();
    sceneView.loadScene(state.sceneData);
}

async function loadCameraPath(filename) {
    if (!filename) {
        state.cameraPath = null;
        pathEditor.updatePath(null);
        return;
    }
    const res = await fetch(`/api/camera-path/${filename}`);
    state.cameraPath = await res.json();
    state.currentTime = 0;

    const duration = state.cameraPath.duration || 10.0;
    timeline.duration = duration;
    timeline.setKeyframes(state.cameraPath.camera_path?.keyframes || []);
    timeline.setTime(0);

    pathEditor.setSelected(-1);
    pathEditor.updatePath(state.cameraPath);
    updatePropsPanel();
    updateAtTime(0);
}

// --- Playback ---
let lastTimestamp = 0;

function togglePlay() {
    state.isPlaying = !state.isPlaying;
    btnPlay.textContent = state.isPlaying ? '\u23F8' : '\u25B6';
    if (state.isPlaying) {
        lastTimestamp = performance.now();
    }
}

function updatePlayback(timestamp) {
    if (!state.isPlaying || !state.cameraPath) return;

    const dt = (timestamp - lastTimestamp) / 1000 * state.playbackSpeed;
    lastTimestamp = timestamp;

    state.currentTime += dt;
    const duration = state.cameraPath.duration || 10.0;

    if (state.currentTime >= duration) {
        if (state.loop) {
            state.currentTime = state.currentTime % duration;
        } else {
            state.currentTime = duration;
            state.isPlaying = false;
            btnPlay.textContent = '\u25B6';
        }
    }

    timeline.setTime(state.currentTime);
    updateAtTime(state.currentTime);
}

function updateAtTime(time) {
    if (!state.cameraPath) return;

    const result = evaluateCameraPath(state.cameraPath, time);
    pathEditor.updateIndicator(result.eye, result.lookAt);
    previewCam.updateCamera(result.eye, result.lookAt, result.du, result.up);

    const duration = state.cameraPath.duration || 10.0;
    timeDisplay.textContent = `${time.toFixed(2)} / ${duration.toFixed(2)}`;
}

// --- Keyframe Editing ---
function updatePropsPanel() {
    const idx = state.selectedKeyframe;
    if (idx < 0 || !state.cameraPath) {
        propsPanel.classList.add('hidden');
        return;
    }
    const kfs = state.cameraPath.camera_path?.keyframes || [];
    if (idx >= kfs.length) {
        propsPanel.classList.add('hidden');
        return;
    }

    propsPanel.classList.remove('hidden');
    const kf = kfs[idx];
    propTime.value = kf.time;
    propEyeX.value = kf.eye[0];
    propEyeY.value = kf.eye[1];
    propEyeZ.value = kf.eye[2];
    propLaX.value = kf.look_at[0];
    propLaY.value = kf.look_at[1];
    propLaZ.value = kf.look_at[2];
    propDu.value = kf.du || 80;
    propEasing.value = kf.easing || 'ease_in_out';
}

function applyPropChanges() {
    const idx = state.selectedKeyframe;
    if (idx < 0 || !state.cameraPath) return;
    const kfs = state.cameraPath.camera_path.keyframes;
    if (idx >= kfs.length) return;

    const kf = kfs[idx];
    kf.time = parseFloat(propTime.value) || 0;
    kf.eye = [parseFloat(propEyeX.value) || 0, parseFloat(propEyeY.value) || 0, parseFloat(propEyeZ.value) || 0];
    kf.look_at = [parseFloat(propLaX.value) || 0, parseFloat(propLaY.value) || 0, parseFloat(propLaZ.value) || 0];
    kf.du = parseFloat(propDu.value) || 80;
    kf.easing = propEasing.value;

    // Re-sort by time
    kfs.sort((a, b) => a.time - b.time);
    // Update selected index after sort
    state.selectedKeyframe = kfs.indexOf(kf);

    pathEditor.setSelected(state.selectedKeyframe);
    pathEditor.updatePath(state.cameraPath);
    timeline.setKeyframes(kfs);
    timeline.draw();
    updateAtTime(state.currentTime);
}

function addKeyframe() {
    if (!state.cameraPath) return;
    const kfs = state.cameraPath.camera_path.keyframes;
    const duration = state.cameraPath.duration || 10.0;

    // Add at current time, interpolating position
    const time = state.currentTime;
    const result = evaluateCameraPath(state.cameraPath, time);

    kfs.push({
        time: Math.round(time * 10) / 10,
        eye: result.eye.map(v => Math.round(v)),
        look_at: result.lookAt.map(v => Math.round(v)),
        du: Math.round(result.du),
        up: [0, 0, 1],
        easing: 'ease_in_out',
    });
    kfs.sort((a, b) => a.time - b.time);

    state.selectedKeyframe = kfs.findIndex(k => k.time === Math.round(time * 10) / 10);
    pathEditor.setSelected(state.selectedKeyframe);
    pathEditor.updatePath(state.cameraPath);
    timeline.setKeyframes(kfs);
    updatePropsPanel();
}

function deleteKeyframe() {
    const idx = state.selectedKeyframe;
    if (idx < 0 || !state.cameraPath) return;
    const kfs = state.cameraPath.camera_path.keyframes;
    if (kfs.length <= 2) return; // need at least 2

    kfs.splice(idx, 1);
    state.selectedKeyframe = -1;
    pathEditor.setSelected(-1);
    pathEditor.updatePath(state.cameraPath);
    timeline.setKeyframes(kfs);
    updatePropsPanel();
}

function newPath() {
    const duration = 10.0;
    state.cameraPath = {
        version: 1,
        scene_file: 'samples/' + (sceneSelect.value || 'PYRAMID.Hsh'),
        fps: 15,
        duration: duration,
        camera_path: {
            interpolation: 'catmull_rom',
            tension: 0.5,
            keyframes: [
                { time: 0, eye: [-200, -200, 150], look_at: [0, 0, 50], du: 100, up: [0, 0, 1], easing: 'ease_in_out' },
                { time: duration, eye: [200, 200, 150], look_at: [0, 0, 50], du: 100, up: [0, 0, 1], easing: 'ease_in_out' },
            ],
        },
        render_settings: { width: 512, height: 512, bit: 16, mesh: 40, dx: 1, dy: 1 },
    };
    timeline.duration = duration;
    timeline.setKeyframes(state.cameraPath.camera_path.keyframes);
    timeline.setTime(0);
    pathEditor.updatePath(state.cameraPath);
    updateAtTime(0);
}

async function savePath() {
    if (!state.cameraPath) return;
    const name = prompt('Save as:', pathSelect.value || 'custom_path.json');
    if (!name) return;

    const data = { ...state.cameraPath, _filename: name };
    const res = await fetch('/api/camera-path', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data),
    });
    const result = await res.json();
    if (result.status === 'ok') {
        await loadPathList();
        // Select the saved path
        for (const opt of pathSelect.options) {
            if (opt.value === name || opt.value === name.replace(/\.json$/, '') + '.json') {
                pathSelect.value = opt.value;
                break;
            }
        }
    }
}

// --- Render Loop ---
function animate(timestamp = 0) {
    requestAnimationFrame(animate);
    updatePlayback(timestamp);
    sceneView.render();
    previewCam.render();
}

// --- Resize ---
function onResize() {
    sceneView.resize();
    previewCam.resize();
    timeline.draw();
}

// --- Start ---
init().catch(err => console.error('Init error:', err));
