import { describe, expect, it } from "vitest";
import { makeScale, niceTicks, parsePoints } from "../lib/chart";

describe("parsePoints", () => {
  it("reads comma, tab and space separated pairs and skips bad lines", () => {
    const { points, skipped } = parsePoints("0, 20\n1\t22\n2 24\nnot a point\n\n3;26");
    expect(points).toEqual([
      { x: 0, y: 20 },
      { x: 1, y: 22 },
      { x: 2, y: 24 },
      { x: 3, y: 26 },
    ]);
    expect(skipped).toBe(1); // "not a point" has no numeric pair
  });

  it("accepts decimals and negatives", () => {
    expect(parsePoints("-1.5, 2.25").points).toEqual([{ x: -1.5, y: 2.25 }]);
  });
});

describe("niceTicks", () => {
  it("picks round steps that cover the range", () => {
    expect(niceTicks(0, 10, 5)).toEqual([0, 2, 4, 6, 8, 10]);
    const t = niceTicks(0.3, 97, 5);
    expect(t[0]).toBeGreaterThanOrEqual(0.3);
    expect(t[t.length - 1]).toBeLessThanOrEqual(97);
    expect(new Set(t.map((v, i) => (i ? Number((v - t[i - 1]).toFixed(6)) : 0))).size).toBeLessThanOrEqual(2);
  });
});

describe("makeScale", () => {
  it("maps the min and max inside the plotting area, with y inverted for SVG", () => {
    const s = makeScale([{ x: 0, y: 0 }, { x: 10, y: 100 }], 500, 300, 40);
    expect(s.x(0)).toBeCloseTo(40);
    expect(s.x(10)).toBeCloseTo(460);
    expect(s.y(100)).toBeLessThan(s.y(0)); // higher values are higher on screen (smaller SVG y)
    expect(s.y(0)).toBeLessThanOrEqual(260);
  });

  it("handles a flat series without dividing by zero", () => {
    const s = makeScale([{ x: 1, y: 5 }, { x: 1, y: 5 }], 300, 200);
    expect(Number.isFinite(s.x(1))).toBe(true);
    expect(Number.isFinite(s.y(5))).toBe(true);
  });
});
