import { useState, type FormEvent } from "react";
import { useLocation } from "react-router-dom";
import { api, ApiError } from "../services/api";

interface Turn {
  role: "student" | "mentor";
  text: string;
}

export default function MentorPage() {
  const location = useLocation();
  const projectId = (location.state as { projectId?: string } | null)?.projectId;
  const [turns, setTurns] = useState<Turn[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function send(e: FormEvent) {
    e.preventDefault();
    const message = input.trim();
    if (!message) return;
    setInput("");
    setError(null);
    setTurns((t) => [...t, { role: "student", text: message }]);
    setBusy(true);
    try {
      const { reply } = await api.mentor(message, projectId);
      setTurns((t) => [...t, { role: "mentor", text: reply }]);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "The mentor is unavailable right now.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="mentor">
      <h1>AI STEM Mentor</h1>
      <p className="muted">I'll give hints and questions to help you think it through.</p>
      <div className="chat">
        {turns.map((t, i) => (
          <div key={i} className={`bubble ${t.role}`}>{t.text}</div>
        ))}
        {busy && <p className="muted small">Mentor is thinking…</p>}
      </div>
      {error && <p role="alert" className="error">{error}</p>}
      <form className="row" onSubmit={send}>
        <input
          aria-label="Message the mentor"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about your experiment…"
          maxLength={2000}
        />
        <button disabled={busy || !input.trim()}>Send</button>
      </form>
    </section>
  );
}
