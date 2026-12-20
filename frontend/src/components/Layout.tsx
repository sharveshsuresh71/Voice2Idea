import { Link, NavLink, Navigate, Outlet } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";
import InkField from "./InkField";
import Logo from "./Logo";

export function RequireAuth() {
  const { user, loading } = useAuth();
  if (loading) return <p className="center muted">Loading…</p>;
  if (!user) return <Navigate to="/login" replace />;
  return <Outlet />;
}

export function AppShell() {
  const { user, logout } = useAuth();
  return (
    <div className="shell">
      <InkField />
      <header className="topbar">
        <Link to="/studio" className="brand">
          <Logo />
          <span>VOICE INTO IDEA</span>
        </Link>
        <nav aria-label="Main">
          <NavLink to="/studio">Studio</NavLink>
          <NavLink to="/projects">Projects</NavLink>
          <NavLink to="/lab">STEM Lab</NavLink>
          <NavLink to="/mentor">Mentor</NavLink>
        </nav>
        <div className="who">
          <span className="muted small">{user?.display_name || user?.email}</span>
          <button className="ghost" onClick={logout}>Sign out</button>
        </div>
      </header>
      <main className="content">
        <Outlet />
      </main>
    </div>
  );
}
