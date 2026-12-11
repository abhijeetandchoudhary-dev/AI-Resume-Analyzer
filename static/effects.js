/**
 * ResumeMatchFX — Cards Pinch, Click Path Reveal, Particle Disintegration & Momentum
 */
window.ResumeMatchFX = (() => {
  let enabled = true;

  function isEnabled() { return enabled; }
  function setEnabled(v) { enabled = Boolean(v); }

  const ripples = [];
  let rippleLoopActive = false;

  function ensureRippleCanvas() {
    let c = document.getElementById("water-ripple-canvas");
    if (!c) {
      c = document.createElement("canvas");
      c.id = "water-ripple-canvas";
      c.setAttribute("aria-hidden", "true");
      Object.assign(c.style, {
        position: "fixed", inset: "0", width: "100%", height: "100%",
        pointerEvents: "none", zIndex: "975",
      });
      document.body.appendChild(c);
    }
    return c;
  }

  function spawnWaterRipple(x, y, maxR = 85, rings = 3, duration = 640, rgb = "16, 185, 129", highlightRgb = "20, 184, 166") {
    if (!enabled) return;
    const now = performance.now();
    for (let i = 0; i < rings; i++) {
      ripples.push({
        x, y, maxR: maxR * (1 - i * 0.14),
        start: now + i * 75,
        duration: duration + i * 85,
        rgb: i % 2 === 0 ? rgb : highlightRgb,
        lineWidth: Math.max(1.2, 2.7 - i * 0.55),
      });
    }
    if (!rippleLoopActive) {
      rippleLoopActive = true;
      requestAnimationFrame(drawRipples);
    }
  }

  function drawRipples(now) {
    const c = ensureRippleCanvas();
    const ctx = c.getContext("2d");
    if (c.width !== window.innerWidth || c.height !== window.innerHeight) {
      c.width = window.innerWidth;
      c.height = window.innerHeight;
    }
    ctx.clearRect(0, 0, c.width, c.height);

    for (let i = ripples.length - 1; i >= 0; i--) {
      const rp = ripples[i];
      if (now < rp.start) continue;
      const t = (now - rp.start) / rp.duration;
      if (t >= 1) { ripples.splice(i, 1); continue; }
      const ease = 1 - Math.pow(1 - t, 3);
      const radius = Math.max(1, rp.maxR * ease);
      const alpha = (1 - t) * 0.65;

      const grad = ctx.createRadialGradient(rp.x, rp.y, Math.max(0, radius - 14), rp.x, rp.y, radius + 4);
      grad.addColorStop(0, `rgba(${rp.rgb}, 0)`);
      grad.addColorStop(0.7, `rgba(${rp.rgb}, ${(alpha * 0.35).toFixed(3)})`);
      grad.addColorStop(1, `rgba(${rp.rgb}, 0)`);
      ctx.fillStyle = grad;
      ctx.beginPath();
      ctx.arc(rp.x, rp.y, radius + 4, 0, Math.PI * 2);
      ctx.fill();

      ctx.strokeStyle = `rgba(${rp.rgb}, ${alpha.toFixed(3)})`;
      ctx.lineWidth = rp.lineWidth * (1 - t * 0.5);
      ctx.beginPath();
      ctx.arc(rp.x, rp.y, radius, 0, Math.PI * 2);
      ctx.stroke();
    }

    if (ripples.length > 0) requestAnimationFrame(drawRipples);
    else { ctx.clearRect(0, 0, c.width, c.height); rippleLoopActive = false; }
  }

  function triggerClickReveal(event, _color, onMidpoint) {
    if (!enabled || !event) { if (onMidpoint) onMidpoint(); return; }
    const x = event.clientX ?? window.innerWidth / 2;
    const y = event.clientY ?? window.innerHeight / 2;
    const maxR = Math.hypot(Math.max(x, window.innerWidth - x), Math.max(y, window.innerHeight - y));
    spawnWaterRipple(x, y, maxR * 0.92, 4, 780, "16, 185, 129", "20, 184, 166");

    if (typeof document.startViewTransition === "function") {
      const vt = document.startViewTransition(() => { if (onMidpoint) onMidpoint(); });
      vt.ready.then(() => {
        document.documentElement.animate(
          { clipPath: [`circle(0px at ${x}px ${y}px)`, `circle(${maxR}px at ${x}px ${y}px)`] },
          { duration: 600, easing: "cubic-bezier(0.22, 1, 0.36, 1)", pseudoElement: "::view-transition-new(root)" }
        );
      }).catch(() => {});
      return;
    }
    if (onMidpoint) onMidpoint();
  }

  function disintegrateElement(el) {
    if (!enabled || !el) return;
    const canvas = document.getElementById("particle-canvas");
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    canvas.width = window.innerWidth;
    canvas.height = window.innerHeight;
    const rect = el.getBoundingClientRect();
    const palette = ["#6366f1", "#10b981", "#f59e0b", "#e2e8f0"];
    const parts = Array.from({ length: 48 }, (_, i) => ({
      x: rect.left + Math.random() * rect.width,
      y: rect.top + Math.random() * rect.height,
      vx: (Math.random() - 0.5) * 4,
      vy: (Math.random() - 0.7) * 3.5,
      size: 2 + Math.random() * 3,
      alpha: 1,
      color: palette[i % palette.length],
    }));
    function tick() {
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      let alive = false;
      for (const p of parts) {
        p.x += p.vx; p.y += p.vy; p.vy += 0.08; p.alpha -= 0.032;
        if (p.alpha > 0) {
          alive = true;
          ctx.globalAlpha = p.alpha;
          ctx.fillStyle = p.color;
          ctx.beginPath();
          ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2);
          ctx.fill();
        }
      }
      ctx.globalAlpha = 1;
      if (alive) requestAnimationFrame(tick);
      else ctx.clearRect(0, 0, canvas.width, canvas.height);
    }
    requestAnimationFrame(tick);
  }

  function initMomentum() {
    document.addEventListener("pointerdown", (e) => {
      if (!enabled) return;
      spawnWaterRipple(e.clientX, e.clientY, 72, 3, 560, "16, 185, 129", "20, 184, 166");
      const btn = e.target.closest(".momentum-btn");
      if (!btn || btn.disabled) return;
      btn.animate(
        [{ transform: "scale(1)" }, { transform: "scale(0.93)" }, { transform: "scale(1.03)" }, { transform: "scale(1)" }],
        { duration: 260, easing: "cubic-bezier(0.34, 1.56, 0.64, 1)" }
      );
    });
  }

  function applyPinchSpread(stage, spreadPx) {
    if (!stage) return;
    const cards = stage.querySelectorAll(".pinch-card");
    const mid = (cards.length - 1) / 2;
    cards.forEach((card, idx) => {
      const offset = idx - mid;
      const rot = spreadPx < 0 ? offset * 2.2 : offset * 0.6;
      card.style.marginLeft = idx === 0 ? "0px" : `${spreadPx}px`;
      card.style.transform = `rotate(${rot}deg)`;
      card.style.zIndex = String(idx + 1);
    });
  }

  return { isEnabled, setEnabled, triggerClickReveal, disintegrateElement, initMomentum, applyPinchSpread };
})();
