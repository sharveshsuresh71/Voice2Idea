import { describe, expect, it, vi, afterEach } from "vitest";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { ProjectsListPage } from "../pages/ProjectsPages";
import { api, ApiError } from "../services/api";
import { project } from "./fixtures";

afterEach(() => vi.restoreAllMocks());

describe("My Projects", () => {
  it("lists the student's saved projects", async () => {
    vi.spyOn(api, "listProjects").mockResolvedValue([project]);
    render(<MemoryRouter><ProjectsListPage /></MemoryRouter>);
    expect(await screen.findByRole("link", { name: project.blueprint.title })).toHaveAttribute("href", "/projects/p1");
  });

  it("shows an empty state with a way to start", async () => {
    vi.spyOn(api, "listProjects").mockResolvedValue([]);
    render(<MemoryRouter><ProjectsListPage /></MemoryRouter>);
    expect(await screen.findByRole("link", { name: /start with a voice idea/i })).toBeInTheDocument();
  });

  it("reports load failures", async () => {
    vi.spyOn(api, "listProjects").mockRejectedValue(new ApiError(0, "Cannot reach the server."));
    render(<MemoryRouter><ProjectsListPage /></MemoryRouter>);
    expect(await screen.findByRole("alert")).toHaveTextContent("Cannot reach the server.");
  });
});
