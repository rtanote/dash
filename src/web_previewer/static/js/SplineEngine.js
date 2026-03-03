/**
 * Catmull-Rom spline and easing — JS port of src/hash_generator/spline.py
 * and the evaluate() method from camera_path.py.
 */

export const Easing = {
    LINEAR: 'linear',
    EASE_IN: 'ease_in',
    EASE_OUT: 'ease_out',
    EASE_IN_OUT: 'ease_in_out',
};

export function applyEasing(t, easing) {
    switch (easing) {
        case 'linear': return t;
        case 'ease_in': return t * t;
        case 'ease_out': return 1.0 - (1.0 - t) ** 2;
        case 'ease_in_out':
            return t < 0.5 ? 2.0 * t * t : 1.0 - (-2.0 * t + 2.0) ** 2 / 2.0;
        default: return t;
    }
}

function catmullRom(p0, p1, p2, p3, t, tension) {
    const t2 = t * t;
    const t3 = t2 * t;
    const s = tension;

    const m1x = s * (p2[0] - p0[0]);
    const m1y = s * (p2[1] - p0[1]);
    const m1z = s * (p2[2] - p0[2]);
    const m2x = s * (p3[0] - p1[0]);
    const m2y = s * (p3[1] - p1[1]);
    const m2z = s * (p3[2] - p1[2]);

    const a0 = 2 * t3 - 3 * t2 + 1;
    const a1 = t3 - 2 * t2 + t;
    const a2 = -2 * t3 + 3 * t2;
    const a3 = t3 - t2;

    return [
        a0 * p1[0] + a1 * m1x + a2 * p2[0] + a3 * m2x,
        a0 * p1[1] + a1 * m1y + a2 * p2[1] + a3 * m2y,
        a0 * p1[2] + a1 * m1z + a2 * p2[2] + a3 * m2z,
    ];
}

export class CatmullRomSpline {
    constructor(points, tension = 0.5) {
        this.points = points; // array of [x, y, z]
        this.tension = tension;
    }

    _pt(idx) {
        const p = this.points;
        if (idx < 0) {
            return [
                2 * p[0][0] - p[1][0],
                2 * p[0][1] - p[1][1],
                2 * p[0][2] - p[1][2],
            ];
        }
        if (idx >= p.length) {
            const last = p.length - 1;
            return [
                2 * p[last][0] - p[last - 1][0],
                2 * p[last][1] - p[last - 1][1],
                2 * p[last][2] - p[last - 1][2],
            ];
        }
        return p[idx];
    }

    evaluate(t) {
        const n = this.points.length - 1;
        if (n <= 0) {
            return this.points.length ? [...this.points[0]] : [0, 0, 0];
        }
        if (n === 1) {
            const a = this.points[0], b = this.points[1];
            return [
                a[0] + (b[0] - a[0]) * t,
                a[1] + (b[1] - a[1]) * t,
                a[2] + (b[2] - a[2]) * t,
            ];
        }

        t = Math.max(0, Math.min(1, t));
        const seg = t * n;
        let i = Math.floor(seg);
        if (i >= n) i = n - 1;
        const localT = seg - i;

        return catmullRom(
            this._pt(i - 1), this._pt(i), this._pt(i + 1), this._pt(i + 2),
            localT, this.tension
        );
    }
}

/**
 * Evaluate a full camera path at a given time.
 * Mirrors CameraPath.evaluate() from camera_path.py.
 *
 * @param {Object} cameraPath - Camera path data from JSON
 * @param {number} time - Time in seconds
 * @returns {{eye: number[], lookAt: number[], du: number, up: number[]}}
 */
export function evaluateCameraPath(cameraPath, time) {
    const cp = cameraPath.camera_path || cameraPath;
    const kfs = [...(cp.keyframes || [])].sort((a, b) => a.time - b.time);
    const tension = cp.tension || 0.5;

    if (!kfs.length) {
        return { eye: [0, 0, 0], lookAt: [0, 0, 0], du: 80, up: [0, 0, 1] };
    }
    if (kfs.length === 1) {
        const kf = kfs[0];
        return {
            eye: [...kf.eye],
            lookAt: [...kf.look_at],
            du: kf.du || 80,
            up: [...(kf.up || [0, 0, 1])],
        };
    }

    const totalDur = kfs[kfs.length - 1].time - kfs[0].time;
    if (totalDur <= 0) {
        const kf = kfs[0];
        return {
            eye: [...kf.eye],
            lookAt: [...kf.look_at],
            du: kf.du || 80,
            up: [...(kf.up || [0, 0, 1])],
        };
    }

    const eyeSpline = new CatmullRomSpline(kfs.map(k => k.eye), tension);
    const laSpline = new CatmullRomSpline(kfs.map(k => k.look_at), tension);
    const upSpline = new CatmullRomSpline(kfs.map(k => k.up || [0, 0, 1]), tension);

    let tGlobal = Math.max(0, Math.min(1, (time - kfs[0].time) / totalDur));

    // Per-segment easing (matches camera_path.py lines 86-93)
    for (let i = 0; i < kfs.length - 1; i++) {
        const tStart = (kfs[i].time - kfs[0].time) / totalDur;
        const tEnd = (kfs[i + 1].time - kfs[0].time) / totalDur;
        if (tGlobal <= tEnd || i === kfs.length - 2) {
            const segT = tEnd > tStart ? (tGlobal - tStart) / (tEnd - tStart) : 0;
            const eased = applyEasing(segT, kfs[i].easing || 'ease_in_out');
            tGlobal = tStart + eased * (tEnd - tStart);
            break;
        }
    }

    const eye = eyeSpline.evaluate(tGlobal);
    const lookAt = laSpline.evaluate(tGlobal);
    const up = upSpline.evaluate(tGlobal);

    // Linearly interpolate du
    const duValues = kfs.map(k => k.du || 80);
    const idx = tGlobal * (duValues.length - 1);
    const ii = Math.floor(idx);
    let du;
    if (ii >= duValues.length - 1) {
        du = duValues[duValues.length - 1];
    } else {
        const frac = idx - ii;
        du = duValues[ii] + (duValues[ii + 1] - duValues[ii]) * frac;
    }

    return { eye, lookAt, du, up };
}

/**
 * Sample the camera path spline curve for visualization.
 * @returns {number[][]} Array of [x,y,z] points along the eye path
 */
export function sampleEyePath(cameraPath, numSamples = 200) {
    const cp = cameraPath.camera_path || cameraPath;
    const kfs = (cp.keyframes || []).sort((a, b) => a.time - b.time);
    if (kfs.length < 2) return kfs.map(k => k.eye);

    const tension = cp.tension || 0.5;
    const spline = new CatmullRomSpline(kfs.map(k => k.eye), tension);
    const points = [];
    for (let i = 0; i <= numSamples; i++) {
        points.push(spline.evaluate(i / numSamples));
    }
    return points;
}

export function sampleLookAtPath(cameraPath, numSamples = 200) {
    const cp = cameraPath.camera_path || cameraPath;
    const kfs = (cp.keyframes || []).sort((a, b) => a.time - b.time);
    if (kfs.length < 2) return kfs.map(k => k.look_at);

    const tension = cp.tension || 0.5;
    const spline = new CatmullRomSpline(kfs.map(k => k.look_at), tension);
    const points = [];
    for (let i = 0; i <= numSamples; i++) {
        points.push(spline.evaluate(i / numSamples));
    }
    return points;
}
