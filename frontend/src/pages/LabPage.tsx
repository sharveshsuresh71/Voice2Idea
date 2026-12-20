import { useState } from "react";
import LineChart from "../components/LineChart";
import { parsePoints, type Pt } from "../lib/chart";
import { api, ApiError } from "../services/api";
import type { CompareResult, SimulateResult } from "../types";

interface Variable { name: string; value: number }

const EXAMPLE_EXPECTED = "0, 20\n1, 22\n2, 24\n3, 26";
const EXAMPLE_ACTUAL = "0, 20\n1, 21\n2, 23\n3, 23.5";

export default function LabPage() {
  const [experiment, setExperiment] = useState("Heating water in a beaker");
  const [variables, setVariables] = useState<Variable[]>([{ name: "power (W)", value: 500 }]);
  const [xLabel, setXLabel] = useState("time (s)");
  const [yLabel, setYLabel] = useState("temperature (°C)");
  const [sim, setSim] = useState<SimulateResult | null>(null);
  const [simBusy, setSimBusy] = useState(false);
  const [simError, setSimError] = useState<string | null>(null);

  const [expectedText, setExpectedText] = useState(EXAMPLE_EXPECTED);
  const [actualText, setActualText] = useState(EXAMPLE_ACTUAL);
  const [notes, setNotes] = useState("");
  const [cmp, setCmp] = useState<CompareResult | null>(null);
  const [cmpBusy, setCmpBusy] = useState(false);
  const [cmpError, setCmpError] = useState<string | null>(null);

  const expected = parsePoints(expectedText);
  const actual = parsePoints(actualText);

  function updateVar(i: number, patch: Partial<Variable>) {
    setVariables((vs) => vs.map((v, idx) => (idx === i ? { ...v, ...patch } : v)));
  }

  async function runSimulation() {
    setSimError(null);
    setSimBusy(true);
    try {
      const vars = Object.fromEntries(
        variables.filter((v) => v.name.trim()).map((v) => [v.name.trim(), v.value]),
      );
      setSim(await api.simulate({ experiment, variables: vars, x_label: xLabel, y_label: yLabel }));
    } catch (err) {
      setSimError(err instanceof ApiError ? err.message : "Simulation failed.");
    } finally {
      setSimBusy(false);
    }
  }

  async function runComparison() {
    setCmpError(null);
    setCmpBusy(true);
    try {
      setCmp(await api.compare({ experiment, expected: expected.points as Pt[], actual: actual.points as Pt[], notes }));
    } catch (err) {
      setCmpError(err instanceof ApiError ? err.message : "Comparison failed.");
    } finally {
      setCmpBusy(false);
    }
  }

  return (
    <section>
      <h1>STEM Lab</h1>
      <p className="muted">Simulate an experiment before building it, change a variable, and compare with what you measure.</p>

      <div className="card">
        <h2>1. Simulate</h2>
        <label>
          Experiment
          <input aria-label="Experiment" value={experiment} onChange={(e) => setExperiment(e.target.value)} maxLength={300} />
        </label>

        {variables.map((v, i) => (
          <div className="grid-2" key={i} style={{ alignItems: "end" }}>
            <label>
              Variable {i + 1} name
              <input aria-label={`Variable ${i + 1} name`} value={v.name} onChange={(e) => updateVar(i, { name: e.target.value })} maxLength={60} />
            </label>
            <label>
              Value: {v.value}
              <input
                type="range"
                aria-label={`Variable ${i + 1} value`}
                min={0}
                max={1000}
                step={1}
                value={v.value}
                onChange={(e) => updateVar(i, { value: Number(e.target.value) })}
              />
            </label>
          </div>
        ))}
        <div className="row">
          <button className="ghost" onClick={() => setVariables((vs) => [...vs, { name: "", value: 0 }])} disabled={variables.length >= 6}>
            Add variable
          </button>
          <div className="row" style={{ justifyContent: "flex-end" }}>
            <label>
              x-axis
              <input aria-label="x-axis label" value={xLabel} onChange={(e) => setXLabel(e.target.value)} maxLength={60} />
            </label>
            <label>
              y-axis
              <input aria-label="y-axis label" value={yLabel} onChange={(e) => setYLabel(e.target.value)} maxLength={60} />
            </label>
          </div>
        </div>
        <button onClick={runSimulation} disabled={simBusy || experiment.trim().length < 3} style={{ marginTop: "0.75rem" }}>
          {simBusy ? "Simulating…" : "Run simulation"}
        </button>
        {simError && <p role="alert" className="error">{simError}</p>}

        {sim && (
          <div style={{ marginTop: "1rem" }}>
            <LineChart series={sim.series} xLabel={sim.x_label} yLabel={sim.y_label} />
            <p>{sim.summary}</p>
            <p className="muted small">{sim.disclaimer}</p>
            <ul>{sim.assumptions.map((a) => <li key={a}>{a}</li>)}</ul>
          </div>
        )}
      </div>

      <div className="card">
        <h2>2. Compare with your measurements</h2>
        <p className="muted small">One point per line as <span className="mono">x, y</span>. Lines that can't be read are skipped.</p>
        <div className="grid-2">
          <label>
            Expected
            <textarea rows={6} aria-label="Expected points" value={expectedText} onChange={(e) => setExpectedText(e.target.value)} />
            <span className="small muted">{expected.points.length} points read{expected.skipped ? `, ${expected.skipped} skipped` : ""}</span>
          </label>
          <label>
            Actual (your measurements)
            <textarea rows={6} aria-label="Actual points" value={actualText} onChange={(e) => setActualText(e.target.value)} />
            <span className="small muted">{actual.points.length} points read{actual.skipped ? `, ${actual.skipped} skipped` : ""}</span>
          </label>
        </div>
        <label style={{ marginTop: "0.75rem" }}>
          Notes (optional)
          <input aria-label="Notes" value={notes} onChange={(e) => setNotes(e.target.value)} maxLength={1000} />
        </label>
        <button
          onClick={runComparison}
          disabled={cmpBusy || expected.points.length < 2 || actual.points.length < 2}
          style={{ marginTop: "0.75rem" }}
        >
          {cmpBusy ? "Comparing…" : "Compare results"}
        </button>
        {cmpError && <p role="alert" className="error">{cmpError}</p>}

        {expected.points.length >= 2 && actual.points.length >= 2 && (
          <div style={{ marginTop: "1rem" }}>
            <LineChart
              series={[
                { name: "expected", points: expected.points },
                { name: "actual", points: actual.points },
              ]}
              xLabel="x"
              yLabel="y"
            />
          </div>
        )}

        {cmp && (
          <div style={{ marginTop: "1rem" }}>
            <h3>Match score: {cmp.match_score}/100</h3>
            <p>{cmp.explanation}</p>
            <h3>Differences</h3>
            <ul>{cmp.differences.map((d) => <li key={d}>{d}</li>)}</ul>
            <h3>Likely causes</h3>
            <ul>{cmp.likely_causes.map((c) => <li key={c}>{c}</li>)}</ul>
            <h3>Try next</h3>
            <p>{cmp.next_experiment}</p>
          </div>
        )}
      </div>
    </section>
  );
}
