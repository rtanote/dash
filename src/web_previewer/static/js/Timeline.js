/**
 * Timeline canvas - playback controls, keyframe markers, time scrubbing.
 */
export class Timeline {
    constructor(canvas) {
        this.canvas = canvas;
        this.ctx = canvas.getContext('2d');
        this.duration = 10.0;
        this.currentTime = 0;
        this.keyframeTimes = [];
        this.isPlaying = false;
        this.onChange = null; // callback(time)

        this._dragging = false;
        canvas.addEventListener('mousedown', (e) => this._onMouseDown(e));
        canvas.addEventListener('mousemove', (e) => this._onMouseMove(e));
        canvas.addEventListener('mouseup', () => this._dragging = false);
        canvas.addEventListener('mouseleave', () => this._dragging = false);
    }

    setKeyframes(keyframes) {
        this.keyframeTimes = keyframes.map(kf => kf.time);
        this.draw();
    }

    setTime(t) {
        this.currentTime = Math.max(0, Math.min(t, this.duration));
        this.draw();
    }

    draw() {
        const c = this.canvas;
        const dpr = window.devicePixelRatio || 1;
        const w = c.parentElement.clientWidth;
        const h = 40;
        c.width = w * dpr;
        c.height = h * dpr;
        c.style.width = w + 'px';
        c.style.height = h + 'px';
        const ctx = this.ctx;
        ctx.scale(dpr, dpr);

        const pad = 20;
        const trackW = w - pad * 2;

        // Background
        ctx.fillStyle = '#0f1a30';
        ctx.fillRect(0, 0, w, h);

        // Track
        ctx.fillStyle = '#1a2a4a';
        ctx.fillRect(pad, h / 2 - 2, trackW, 4);

        // Time ticks
        ctx.fillStyle = '#405070';
        ctx.font = '10px monospace';
        ctx.textAlign = 'center';
        for (let t = 0; t <= this.duration; t += 1) {
            const x = pad + (t / this.duration) * trackW;
            ctx.fillRect(x, h / 2 - 6, 1, 12);
            if (t % 2 === 0) {
                ctx.fillText(t.toFixed(0) + 's', x, h / 2 + 16);
            }
        }

        // Keyframe diamonds
        ctx.fillStyle = '#e94560';
        for (const t of this.keyframeTimes) {
            const x = pad + (t / this.duration) * trackW;
            ctx.beginPath();
            ctx.moveTo(x, h / 2 - 8);
            ctx.lineTo(x + 5, h / 2);
            ctx.lineTo(x, h / 2 + 8);
            ctx.lineTo(x - 5, h / 2);
            ctx.closePath();
            ctx.fill();
        }

        // Playhead
        const px = pad + (this.currentTime / this.duration) * trackW;
        ctx.fillStyle = '#ff0066';
        ctx.fillRect(px - 1, 2, 3, h - 4);
        ctx.beginPath();
        ctx.moveTo(px - 5, 2);
        ctx.lineTo(px + 5, 2);
        ctx.lineTo(px, 8);
        ctx.closePath();
        ctx.fill();
    }

    _timeFromX(clientX) {
        const rect = this.canvas.getBoundingClientRect();
        const pad = 20;
        const trackW = rect.width - pad * 2;
        const x = clientX - rect.left - pad;
        return Math.max(0, Math.min(this.duration, (x / trackW) * this.duration));
    }

    _onMouseDown(e) {
        this._dragging = true;
        const t = this._timeFromX(e.clientX);
        this.currentTime = t;
        this.draw();
        if (this.onChange) this.onChange(t);
    }

    _onMouseMove(e) {
        if (!this._dragging) return;
        const t = this._timeFromX(e.clientX);
        this.currentTime = t;
        this.draw();
        if (this.onChange) this.onChange(t);
    }
}
