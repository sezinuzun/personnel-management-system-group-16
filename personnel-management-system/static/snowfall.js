/* Set to false to disable the snow animation everywhere. */
const SNOWFALL_ENABLED = true;
(() => {
    if (!SNOWFALL_ENABLED) return;
    const canvas = document.createElement('canvas');
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    canvas.className = 'snowfall';
    canvas.setAttribute('aria-hidden', 'true');
    document.body.prepend(canvas);
    const motion = window.matchMedia('(prefers-reduced-motion: reduce)');
    let width, height, flakes = [], frame = 0, last = 0, elapsed = 0;
    const content = document.querySelector('.login-container, .main-content');
    function draw(seconds = 0) {
        ctx.clearRect(0, 0, width, height);
        elapsed += seconds;
        const panel = content && content.getBoundingClientRect();
        for (const f of flakes) {
            f.x = f.lane + Math.sin(elapsed * 0.35 + f.phase) * f.sway;
            const overPanel = panel && f.x >= panel.left && f.x <= panel.right &&
                f.y >= panel.top && f.y <= panel.bottom;
            const opacity = f.opacity * (overPanel && f.muted ? 0.05 : 1);
            const side = f.lane < width * 0.27 || f.lane > width * 0.73;
            const size = side && !overPanel && f.large ? f.size * (f.extraLarge ? 2.5 : 1.65) : f.size;
            ctx.strokeStyle = `rgba(255,255,255,${opacity})`;
            ctx.lineWidth = 1;
            ctx.lineCap = 'round';
            ctx.beginPath();
            for (let i = 0; i < 6; i++) {
                const angle = i * Math.PI / 3 + f.rotation;
                const dx = Math.cos(angle), dy = Math.sin(angle);
                const endX = f.x + dx * size, endY = f.y + dy * size;
                ctx.moveTo(f.x, f.y);
                ctx.lineTo(endX, endY);
                const levels = size >= 8 ? [[0.48, 0.72], [0.38, 0.64, 0.82], [0.54], [0.42, 0.68]][f.variant] : [[0.62], [0.52, 0.75], [0.68], [0.45, 0.7]][f.variant];
                for (const level of levels) {
                    const baseX = f.x + dx * size * level;
                    const baseY = f.y + dy * size * level;
                    const length = size * (level < 0.6 ? 0.27 : 0.2) * [1, 0.8, 1.25, 1.1][f.variant];
                    for (const side of [-1, 1]) {
                        const branch = angle + side * Math.PI * [0.33, 0.27, 0.38, 0.3][f.variant];
                        ctx.moveTo(baseX, baseY);
                        ctx.lineTo(baseX + Math.cos(branch) * length,
                                   baseY + Math.sin(branch) * length);
                    }
                }
            }
            ctx.stroke();
            f.y += f.speed * seconds;
            if (f.y > height + 8) f.y = -8;
        }
    }
    function resize() {
        width = window.innerWidth;
        height = window.innerHeight;
        const ratio = Math.min(window.devicePixelRatio || 1, 1.5);
        canvas.width = Math.round(width * ratio);
        canvas.height = Math.round(height * ratio);
        ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
        const count = Math.min(70, Math.max(28, Math.round(width * height / 19000)));
        const columns = Math.max(1, Math.round(Math.sqrt(count * width / height)));
        const rows = Math.ceil(count / columns);
        flakes = Array.from({ length: count }, (_, i) => {
            const position = ((i % columns) + 0.25 + Math.random() * 0.5) / columns;
            const offset = (position - 0.5) * 2;
            const lane = (0.5 + Math.sign(offset) * Math.pow(Math.abs(offset), 0.65) / 2) * width;
            return {
            lane,
            x: 0, y: (Math.floor(i / columns) + 0.25 + Math.random() * 0.5) * height / rows,
            size: 3.6 + Math.random() * 2.4, opacity: 0.3 + Math.random() * 0.22,
            speed: 6 + Math.random() * 5, phase: Math.random() * Math.PI * 2,
            sway: Math.min(6, width / columns * 0.1), muted: i % 8 !== 0, large: Math.random() < 0.45, extraLarge: Math.random() < 0.3,
            variant: Math.floor(Math.random() * 4), rotation: Math.random() * Math.PI / 3
        }; });
        draw();
    }
    function tick(time) {
        if (document.hidden || motion.matches) { frame = 0; return; }
        if (!last || time - last >= 40) {
            draw(last ? Math.min((time - last) / 1000, 0.1) : 0);
            last = time;
        }
        frame = requestAnimationFrame(tick);
    }
    function updateMotion() {
        if (frame) cancelAnimationFrame(frame);
        frame = 0;
        last = 0;
        if (!document.hidden && !motion.matches) frame = requestAnimationFrame(tick);
        else draw();
    }
    window.addEventListener('resize', resize, { passive: true });
    document.addEventListener('visibilitychange', updateMotion);
    if (motion.addEventListener) motion.addEventListener('change', updateMotion);
    else if (motion.addListener) motion.addListener(updateMotion);
    resize();
    updateMotion();
})();
