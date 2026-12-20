import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api, ApiError } from "../services/api";
import type { Project } from "../types";

export function ProjectsListPage() {
  const [projects, setProjects] = useState<Project[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.listProjects().then(setProjects).catch((e) => setError(e instanceof ApiError ? e.message : "Failed to load"));
  }, []);

  if (error) return <p role="alert" className="error">{error}</p>;
  if (!projects) return <p className="muted">Loading projects…</p>;
  if (projects.length === 0)
    return (
      <div className="card">
        <p>No projects yet. <Link to="/studio">Start with a voice idea</Link>.</p>
      </div>
    );

  return (
    <section>
      <h1>My Projects</h1>
      <ul className="project-list">
        {projects.map((p) => (
          <li key={p.id} className="card">
            <Link to={`/projects/${p.id}`}>
              <strong>{p.blueprint.title}</strong>
            </Link>
            <span className="muted small"> · {p.status} · {p.blueprint.difficulty}</span>
          </li>
        ))}
      </ul>
    </section>
  );
}

export function ProjectDetailPage() {
  const { id = "" } = useParams();
  const navigate = useNavigate();
  const [project, setProject] = useState<Project | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.getProject(id).then(setProject).catch((e) => setError(e instanceof ApiError ? e.message : "Not found"));
  }, [id]);

  async function toggleMilestone(index: number) {
    if (!project) return;
    const milestones = project.milestones.map((m, i) => (i === index ? { ...m, done: !m.done } : m));
    setProject(await api.updateProject(project.id, { milestones }));
  }

  async function setStatus(status: Project["status"]) {
    if (!project) return;
    setProject(await api.updateProject(project.id, { status }));
  }

  async function remove() {
    if (!project || !confirm("Delete this project?")) return;
    await api.deleteProject(project.id);
    navigate("/projects");
  }

  if (error) return <p role="alert" className="error">{error}</p>;
  if (!project) return <p className="muted">Loading…</p>;

  const b = project.blueprint;
  return (
    <section className="card blueprint">
      <h1>{b.title}</h1>
      <p className="muted small">Original idea: “{project.original_idea}”</p>
      <p><strong>Problem:</strong> {b.problem}</p>
      <p><strong>Solution:</strong> {b.solution}</p>
      <label>
        Status
        <select value={project.status} onChange={(e) => setStatus(e.target.value as Project["status"])}>
          <option value="planning">Planning</option>
          <option value="building">Building</option>
          <option value="testing">Testing</option>
          <option value="done">Done</option>
        </select>
      </label>
      <h3>Milestones</h3>
      <ul className="checklist">
        {project.milestones.map((m, i) => (
          <li key={i}>
            <label>
              <input type="checkbox" checked={m.done} onChange={() => toggleMilestone(i)} /> {m.title}
            </label>
          </li>
        ))}
      </ul>
      <h3>Materials</h3>
      <ul>{b.materials.map((m) => <li key={m}>{m}</li>)}</ul>
      <div className="row">
        <Link to="/mentor" state={{ projectId: project.id }}>Ask the mentor about this project</Link>
        <button className="ghost danger" onClick={remove}>Delete</button>
      </div>
    </section>
  );
}
