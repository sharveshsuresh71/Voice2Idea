import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AppShell, RequireAuth } from "./components/Layout";
import { AuthProvider } from "./hooks/useAuth";
import AuthPage from "./pages/AuthPage";
import LabPage from "./pages/LabPage";
import MentorPage from "./pages/MentorPage";
import { ProjectDetailPage, ProjectsListPage } from "./pages/ProjectsPages";
import StudioPage from "./pages/StudioPage";

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<AuthPage mode="login" />} />
          <Route path="/register" element={<AuthPage mode="register" />} />
          <Route element={<RequireAuth />}>
            <Route element={<AppShell />}>
              <Route index element={<Navigate to="/studio" replace />} />
              <Route path="/studio" element={<StudioPage />} />
              <Route path="/projects" element={<ProjectsListPage />} />
              <Route path="/projects/:id" element={<ProjectDetailPage />} />
              <Route path="/lab" element={<LabPage />} />
              <Route path="/mentor" element={<MentorPage />} />
            </Route>
          </Route>
          <Route path="*" element={<Navigate to="/studio" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
