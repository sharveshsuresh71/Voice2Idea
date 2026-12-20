import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useSpeech } from "../hooks/useSpeech";
import { api, ApiError } from "../services/api";
import type { Blueprint } from "../types";

const FALLBACK_LANGUAGES: Record<string, string> = { "en-US": "English", "ta-IN": "Tamil", "hi-IN": "Hindi" };

export default function StudioPage() {
  const navigate = useNavigate();
  const speech = useSpeech();
  const [languages, setLanguages] = useState<Record<string, string>>(FALLBACK_LANGUAGES);
  const [language, setLanguage] = useState("en-US");
  const [lastInputWasSpoken, setLastInputWasSpoken] = useState(false);
  const [transcript, setTranscript] = useState("");
  const [interim, setInterim] = useState("");
  const [normalized, setNormalized] = useState<{ english: string; original: string; detected: string | null; engine: string } | null>(null);
  const [blueprint, setBlueprint] = useState<Blueprint | null>(null);
  const [correction, setCorrection] = useState("");
  const [changeNote, setChangeNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.languages().then((r) => setLanguages(r.languages)).catch(() => undefined);
  }, []);

  function toggleMic() {
    if (speech.listening) {
      speech.stop();
      setInterim("");
      return;
    }
    speech.start((text, isFinal) => {
      if (isFinal) {
        setLastInputWasSpoken(true);
        setTranscript((t) => (t ? `${t} ${text}` : text).trim());
        setInterim("");
      } else {
        setInterim(text);
      }
    }, language);
  }

  async function translateToEnglish() {
    setError(null);
    setBusy(true);
    try {
      // Typed text is auto-detected by the translation server; speech uses the selected language code.
      // Spoken text carries the selected speech language; typed text is auto-detected when the server is configured.
      const r = await api.translate(transcript.trim(), lastInputWasSpoken ? language : "auto");
      setNormalized({
        english: r.english_idea,
        original: r.engine === "ai-fallback" ? r.original_meaning : r.original_text,
        detected: r.detected_language,
        engine: r.engine,
      });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not translate the idea.");
    } finally {
      setBusy(false);
    }
  }

  async function generate() {
    setError(null);
    setBusy(true);
    try {
      const { blueprint } = await api.generateIdea(transcript.trim());
      setBlueprint(blueprint);
      setChangeNote("");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not generate a project.");
    } finally {
      setBusy(false);
    }
  }

  async function applyCorrection(spoken?: string) {
    const text = (spoken ?? correction).trim();
    if (!blueprint || text.length < 2) return;
    setError(null);
    setBusy(true);
    try {
      const r = await api.refineBlueprint(blueprint, text, language);
      setBlueprint(r.blueprint);
      setChangeNote(r.changes_summary);
      setCorrection("");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not apply the correction.");
    } finally {
      setBusy(false);
    }
  }

  function toggleCorrectionMic() {
    if (speech.listening) {
      speech.stop();
      return;
    }
    speech.start((text, isFinal) => {
      if (isFinal) {
        setCorrection((c) => (c ? `${c} ${text}` : text).trim());
        setInterim("");
      } else {
        setInterim(text);
      }
    }, language);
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
      <p className="muted">Speak or type a rough idea in any supported language. We'll turn it into a structured STEM project.</p>

      <div className="card">
        <div className="mic-row">
          <label style={{ minWidth: 180 }}>
            Speech language
            <select aria-label="Speech language" value={language} onChange={(e) => setLanguage(e.target.value)} disabled={speech.listening}>
              {Object.entries(languages).map(([code, name]) => (
                <option key={code} value={code}>{name}</option>
              ))}
            </select>
          </label>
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

        <div className="row" style={{ marginTop: "0.75rem" }}>
          <button className="ghost" onClick={translateToEnglish} disabled={busy || transcript.trim().length < 2}>
            Explain in English
          </button>
          <button onClick={generate} disabled={busy || transcript.trim().length < 3}>
            {busy ? "Thinking…" : "Generate project"}
          </button>
        </div>

        {normalized && (
          <div className="card" style={{ boxShadow: "none" }}>
            <p><strong>English idea:</strong> {normalized.english}</p>
            <p className="muted small">
              <strong>Original:</strong> {normalized.original}
              {normalized.detected && <> · detected language: <span className="mono">{normalized.detected}</span></>}
              {normalized.engine === "ai-fallback" && <> · translated by the AI model (no translation server configured)</>}
            </p>
            <button className="ghost" onClick={() => { setTranscript(normalized.english); setNormalized(null); }}>
              Use English idea
            </button>
          </div>
        )}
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
          {blueprint.diagram && (
            <>
              <h3>Circuit or system diagram</h3>
              <pre className="diagram">{blueprint.diagram}</pre>
            </>
          )}
          {blueprint.construction_steps && blueprint.construction_steps.length > 0 && (
            <>
              <h3>Step-by-step construction</h3>
              <ol>{blueprint.construction_steps.map((m) => <li key={m}>{m}</li>)}</ol>
            </>
          )}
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

          <h3>Change something?</h3>
          <label>
            Correction (type it, or speak it in {languages[language] ?? "your language"})
            <input
              aria-label="Correction"
              value={correction}
              onChange={(e) => setCorrection(e.target.value)}
              placeholder="e.g. use a buzzer instead of an LED"
              maxLength={2000}
            />
          </label>
          <div className="row" style={{ marginTop: "0.5rem" }}>
            {speech.supported && (
              <button className={speech.listening ? "mic live" : "mic"} onClick={toggleCorrectionMic}>
                {speech.listening ? "Stop" : "🎙 Speak correction"}
              </button>
            )}
            <button onClick={() => applyCorrection()} disabled={busy || correction.trim().length < 2}>Apply correction</button>
          </div>
          {changeNote && <p className="muted small">Updated: {changeNote}</p>}

          <button onClick={save} disabled={busy}>Save to my projects</button>
        </div>
      )}
    </section>
  );
}
