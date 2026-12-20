import { useEffect, useRef } from "react";

/**
 * Gooey ink trail. Strokes are drawn as soft circles on a canvas, then an SVG "goo" filter
 * (blur + alpha threshold) merges nearby circles into liquid shapes. Each point grows in,
 * holds, then shrinks away oldest-first (grow 0.35s, hold to 4.0s, shrink 0.6s).
 * Corner blobs are static ink clusters that the trail merges into.
 */

const GROW = 0.35;
const HOLD_END = 4.0;
const SHRINK = 0.6;
const LIFE = HOLD_END + SHRINK;
const STEP = 16; // px between painted points
const MAX_POINTS = 1400;
const BRUSH = 46; // px radius at full size

interface Pt { x: number; y: number; t: number }

function radiusAt(age: number): number {
  if (age < 0) return 0;
  if (age < GROW) {
    const k = age / GROW;
    return BRUSH * (1 - (1 - k) ** 3); // ease-out cubic
  }
  if (age < HOLD_END) return BRUSH;
  if (age < LIFE) {
    const k = (age - HOLD_END) / SHRINK;
    return BRUSH * (1 - k * k * (3 - 2 * k)); // smoothstep shrink
  }
  return 0;
}

export function paintingEnabled(): boolean {
  return !window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

export default function InkField() {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const ringRef = useRef<HTMLDivElement>(null);
  const pts = useRef<Pt[]>([]);
  const last = useRef<{ x: number; y: number } | null>(null);
  const rafRef = useRef<number | null>(null);

  useEffect(() => {
    const canvas = canvasRef.current!;
    const ring = ringRef.current!;
    const ctx = canvas.getContext("2d")!;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);

    const resize = () => {
      canvas.width = Math.floor(window.innerWidth * dpr);
      canvas.height = Math.floor(window.innerHeight * dpr);
      draw();
    };

    const drawBlobs = () => {
      const w = window.innerWidth;
      const h = window.innerHeight;
      const blob = (cx: number, cy: number, r: number) => {
        ctx.beginPath();
        ctx.arc(cx * dpr, cy * dpr, r * dpr, 0, Math.PI * 2);
        ctx.fill();
      };
      ctx.fillStyle = "#0b2238";
      // top-left (behind the logo), bottom-left, bottom-right: clusters of overlapping circles
      blob(0, 0, Math.max(90, w * 0.14));
      blob(w * 0.05, h * 0.12, Math.max(60, w * 0.07));
      blob(0, h, Math.max(110, w * 0.16));
      blob(w * 0.08, h * 0.9, Math.max(70, w * 0.09));
      blob(w, h, Math.max(120, w * 0.18));
      blob(w * 0.92, h * 0.86, Math.max(70, w * 0.08));
    };

    const draw = () => {
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      drawBlobs();
      const now = performance.now() / 1000;
      ctx.fillStyle = "#0b2238";
      for (const p of pts.current) {
        const r = radiusAt(now - p.t);
        if (r <= 0) continue;
        ctx.beginPath();
        ctx.arc(p.x * dpr, p.y * dpr, r * dpr, 0, Math.PI * 2);
        ctx.fill();
      }
    };

    const tick = () => {
      const now = performance.now() / 1000;
      pts.current = pts.current.filter((p) => now - p.t < LIFE);
      draw();
      rafRef.current = pts.current.length > 0 ? requestAnimationFrame(tick) : null;
    };

    const ensureTicking = () => {
      if (rafRef.current === null) rafRef.current = requestAnimationFrame(tick);
    };

    const onMove = (e: PointerEvent) => {
      ring.style.transform = `translate(${e.clientX}px, ${e.clientY}px)`;
      ring.classList.add("on");
      if (!paintingEnabled()) return;
      if (e.pointerType !== "mouse" && e.buttons === 0) return; // touch/pen paint only while pressed
      const now = performance.now() / 1000;
      const prev = last.current;
      if (!prev) {
        pts.current.push({ x: e.clientX, y: e.clientY, t: now });
        last.current = { x: e.clientX, y: e.clientY };
      } else {
        const dx = e.clientX - prev.x;
        const dy = e.clientY - prev.y;
        const dist = Math.hypot(dx, dy);
        const steps = Math.max(1, Math.floor(dist / STEP));
        for (let i = 1; i <= steps; i++) {
          const f = i / steps;
          pts.current.push({ x: prev.x + dx * f, y: prev.y + dy * f, t: now });
        }
        if (dist >= STEP) last.current = { x: e.clientX, y: e.clientY };
      }
      if (pts.current.length > MAX_POINTS) pts.current.splice(0, pts.current.length - MAX_POINTS);
      ensureTicking();
    };
    const onDown = () => { last.current = null; };
    const onLeave = () => { ring.classList.remove("on"); last.current = null; };
    const onUp = (e: PointerEvent) => { if (e.pointerType !== "mouse") ring.classList.remove("on"); last.current = null; };

    resize();
    window.addEventListener("resize", resize);
    window.addEventListener("pointermove", onMove);
    window.addEventListener("pointerdown", onDown);
    window.addEventListener("pointerup", onUp);
    document.addEventListener("pointerleave", onLeave);
    return () => {
      window.removeEventListener("resize", resize);
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerdown", onDown);
      window.removeEventListener("pointerup", onUp);
      document.removeEventListener("pointerleave", onLeave);
      if (rafRef.current !== null) cancelAnimationFrame(rafRef.current);
    };
  }, []);

  return (
    <>
      <svg width="0" height="0" style={{ position: "absolute" }} aria-hidden="true" focusable="false">
        <filter id="goo">
          <feGaussianBlur in="SourceGraphic" stdDeviation="14" result="blur" />
          <feColorMatrix in="blur" mode="matrix" values="1 0 0 0 0  0 1 0 0 0  0 0 1 0 0  0 0 0 20 -9" result="goo" />
          <feComposite in="SourceGraphic" in2="goo" operator="atop" />
        </filter>
      </svg>
      <canvas ref={canvasRef} className="ink-canvas" aria-hidden="true" />
      <div ref={ringRef} className="ring" aria-hidden="true" />
    </>
  );
}
