import { makeScale, type Pt } from "../lib/chart";

const COLORS = ["#0b2238", "#4f7a9a", "#9b2c2c", "#6b5b95"];

export interface ChartSeries { name: string; points: Pt[] }

export default function LineChart({
  series,
  xLabel,
  yLabel,
  width = 560,
  height = 300,
}: {
  series: ChartSeries[];
  xLabel: string;
  yLabel: string;
  width?: number;
  height?: number;
}) {
  const all = series.flatMap((s) => s.points);
  if (all.length < 2) return <p className="muted">Not enough data to draw a chart.</p>;
  const scale = makeScale(all, width, height);
  return (
    <figure style={{ margin: 0 }}>
      <svg className="chart" viewBox={`0 0 ${width} ${height}`} role="img" aria-label={`${yLabel} against ${xLabel}`}>
        <line x1={44} y1={height - 44} x2={width - 44} y2={height - 44} stroke="#0b2238" strokeWidth={1.5} />
        <line x1={44} y1={44} x2={44} y2={height - 44} stroke="#0b2238" strokeWidth={1.5} />
        {scale.xTicks.map((t) => (
          <text key={`x${t}`} x={scale.x(t)} y={height - 22} textAnchor="middle">{t}</text>
        ))}
        {scale.yTicks.map((t) => (
          <text key={`y${t}`} x={38} y={scale.y(t) + 4} textAnchor="end">{t}</text>
        ))}
        <text x={width / 2} y={height - 4} textAnchor="middle">{xLabel}</text>
        <text x={12} y={18} textAnchor="start">{yLabel}</text>
        {series.map((s, i) => (
          <polyline
            key={s.name + i}
            fill="none"
            stroke={COLORS[i % COLORS.length]}
            strokeWidth={2.5}
            strokeDasharray={i === 1 ? "6 4" : undefined}
            points={s.points.map((p) => `${scale.x(p.x)},${scale.y(p.y)}`).join(" ")}
          />
        ))}
      </svg>
      <figcaption className="small muted">
        {series.map((s, i) => (
          <span key={s.name + i} style={{ marginRight: "1rem" }}>
            <span aria-hidden="true" style={{ color: COLORS[i % COLORS.length] }}>━</span> {s.name}
          </span>
        ))}
      </figcaption>
    </figure>
  );
}
