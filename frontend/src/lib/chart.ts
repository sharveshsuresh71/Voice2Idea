export interface Pt { x: number; y: number }

export interface Scale {
  x: (v: number) => number;
  y: (v: number) => number;
  xTicks: number[];
  yTicks: number[];
  domain: { x: [number, number]; y: [number, number] };
}

/** Linear scale fitted to all points, with padding and a little headroom so lines don't touch the frame. */
export function makeScale(points: Pt[], width: number, height: number, pad = 44): Scale {
  const xs = points.map((p) => p.x);
  const ys = points.map((p) => p.y);
  let [x0, x1] = [Math.min(...xs), Math.max(...xs)];
  let [y0, y1] = [Math.min(...ys), Math.max(...ys)];
  if (x0 === x1) x1 = x0 + 1;
  if (y0 === y1) { y0 -= 1; y1 += 1; }
  const yPad = (y1 - y0) * 0.08;
  y0 -= yPad; y1 += yPad;
  const sx = (v: number) => pad + ((v - x0) / (x1 - x0)) * (width - pad * 2);
  const sy = (v: number) => height - pad - ((v - y0) / (y1 - y0)) * (height - pad * 2);
  return {
    x: sx,
    y: sy,
    xTicks: niceTicks(x0, x1, 5),
    yTicks: niceTicks(y0, y1, 5),
    domain: { x: [x0, x1], y: [y0, y1] },
  };
}

/** Round step sizes (1, 2, 5 × 10^n) so axis labels read cleanly. */
export function niceTicks(min: number, max: number, count: number): number[] {
  const span = max - min || 1;
  const raw = span / count;
  const mag = 10 ** Math.floor(Math.log10(raw));
  const norm = raw / mag;
  const step = (norm <= 1 ? 1 : norm <= 2 ? 2 : norm <= 5 ? 5 : 10) * mag;
  const start = Math.ceil(min / step) * step;
  const ticks: number[] = [];
  for (let v = start; v <= max + step * 1e-9; v += step) ticks.push(Number(v.toFixed(10)));
  return ticks;
}

/** Parse "x, y" lines (also accepts tabs or semicolons). Ignores blank and header-like lines. */
export function parsePoints(text: string): { points: Pt[]; skipped: number } {
  const points: Pt[] = [];
  let skipped = 0;
  for (const raw of text.split(/\r?\n/)) {
    const line = raw.trim();
    if (!line) continue;
    const parts = line.split(/[,;\t ]+/).map((s) => s.trim()).filter(Boolean);
    const x = Number(parts[0]);
    const y = Number(parts[1]);
    if (parts.length >= 2 && Number.isFinite(x) && Number.isFinite(y)) points.push({ x, y });
    else skipped += 1;
  }
  return { points, skipped };
}
