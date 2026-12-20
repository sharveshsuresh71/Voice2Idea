import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useSpeech } from "../hooks/useSpeech";
import { api, ApiError } from "../services/api";
import type { Blueprint } from "../types";

export default function StudioPage() {
  const navigate = useNavigate();
  const speech = useSpeech();
  const [transcript, setTranscript] = useState("");
  const [interim, setInterim] = useState("");
  const [blueprint, setBlueprint] = useState<Blueprint | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function toggleMic() {
    if (speech.listening) {
      speech.stop();
      setInterim("");
      return;
    }
    speech.start((text, isFinal) => {
      if (isFinal) {
        setTranscript((t) => (t ? `${t} ${text}` : text).trim());
        setInterim("");
      } else {
        setInterim(text);
      }
    });
  }

  async function generate() {
    setError(null);
    setBusy(true);
    try {
      const { blueprint } = await api.generateIdea(transcript.trim());
      setBlueprint(blueprint);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not generate a project.");
    } finally {
      setBusy(false);
    }
  }

  async function save() {
    if (!blueprint) return;
    setBusy(true);
    try {
      const project = await api.saveProject(transcript.trim(), blueprint);
      navigate(`/projects/${project.id}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save the project.");
      setBusy(false);
    }
  }

  return (
    <section className="studio">
      <h1>Voice Studio</h1>
      <p className="muted">Speak or type a rough idea. We'll turn it into a structured STEM project.</p>

      <div className="card">
        <div className="mic-row">
          {speech.supported && (
            <button className={speech.listening ? "mic live" : "mic"} onClick={toggleMic} aria-pressed={speech.listening}>
              {speech.listening ? "Stop recording" : "🎙 Start speaking"}
            </button>
          )}
          {speech.error && <p role="alert" className="error">{speech.error}</p>}
        </div>

        <label>
          Your idea (edit freely before generating)
          <textarea
            rows={6}
            value={transcript}
            onChange={(e) => setTranscript(e.target.value)}
            placeholder="e.g. I want to make something that can detect when plants need water."
            maxLength={4000}
          />
        </label>
        {interim && <p className="muted small">Listening: {interim}</p>}

        <button onClick={generate} disabled={busy || transcript.trim().length < 3}>
          {busy ? "Thinking…" : "Generate project"}
        </button>
        {error && <p role="alert" className="error">{error}</p>}
      </div>

      {blueprint && (
        <div className="card blueprint">
          <h2>{blueprint.title}</h2>
          <p><strong>Problem:</strong> {blueprint.problem}</p>
          <p><strong>Solution:</strong> {blueprint.solution}</p>
          <p>
            <strong>STEM:</strong> {blueprint.stem_categories.join(", ")} · <strong>Difficulty:</strong>{" "}
            {blueprint.difficulty}
          </p>
          <h3>Materials</h3>
          <ul>{blueprint.materials.map((m) => <li key={m}>{m}</li>)}</ul>
          <h3>Timeline</h3>
          <ul>{blueprint.timeline.map((m) => <li key={m}>{m}</li>)}</ul>
          {blueprint.feasibility_notes.length > 0 && (
            <>
              <h3>Feasibility check</h3>
              <ul>{blueprint.feasibility_notes.map((m) => <li key={m}>{m}</li>)}</ul>
            </>
          )}
          {blueprint.safety_notes.length > 0 && (
            <>
              <h3>Safety</h3>
              <ul>{blueprint.safety_notes.map((m) => <li key={m}>{m}</li>)}</ul>
            </>
          )}
          <button onClick={save} disabled={busy}>Save to my projects</button>
        </div>
      )}
    </section>
  );
}
