
import type {
  Blueprint,
  CompareResult,
  Pt,
  Project,
  RefineResult,
  SimulateResult,
  User,
} from "../types";

// Production: VITE_API_URL from Vercel.
// Local development: falls back to localhost.
const BASE = (
  import.meta.env.VITE_API_URL || "http://localhost:8000"
).replace(/\/+$/, "");

const TOKEN_KEY = "via_token";

export const tokenStore = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (t: string) => localStorage.setItem(TOKEN_KEY, t),
  clear: () => localStorage.removeItem(TOKEN_KEY),
};

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function request<T>(
  path: string,
  init: RequestInit = {},
): Promise<T> {
  const headers = new Headers(init.headers);

  headers.set("Content-Type", "application/json");

  const token = tokenStore.get();

  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  let res: Response;

  try {
    res = await fetch(`${BASE}${path}`, {
      ...init,
      headers,
    });
  } catch {
    throw new ApiError(
      0,
      "Cannot reach the server. Check your connection and try again.",
    );
  }

  if (res.status === 204) {
    return undefined as T;
  }

  const data = await res.json().catch(() => ({}));

  if (!res.ok) {
    const detail =
      typeof data.detail === "string"
        ? data.detail
        : "Something went wrong";

    throw new ApiError(res.status, detail);
  }

  return data as T;
}

export const api = {
  register: (
    email: string,
    password: string,
    display_name: string,
  ) =>
    request<{ access_token: string; user: User }>(
      "/api/auth/register",
      {
        method: "POST",
        body: JSON.stringify({
          email,
          password,
          display_name,
        }),
      },
    ),

  login: (email: string, password: string) =>
    request<{ access_token: string; user: User }>(
      "/api/auth/login",
      {
        method: "POST",
        body: JSON.stringify({
          email,
          password,
        }),
      },
    ),

  me: () => request<User>("/api/auth/me"),

  generateIdea: (idea: string) =>
    request<{ blueprint: Blueprint }>("/api/ideas/generate", {
      method: "POST",
      body: JSON.stringify({ idea }),
    }),

  listProjects: () => request<Project[]>("/api/projects"),

  getProject: (id: string) =>
    request<Project>(`/api/projects/${id}`),

  saveProject: (
    original_idea: string,
    blueprint: Blueprint,
  ) =>
    request<Project>("/api/projects", {
      method: "POST",
      body: JSON.stringify({
        original_idea,
        blueprint,
      }),
    }),

  updateProject: (
    id: string,
    patch: Partial<
      Pick<Project, "status" | "milestones" | "observations">
    >,
  ) =>
    request<Project>(`/api/projects/${id}`, {
      method: "PATCH",
      body: JSON.stringify(patch),
    }),

  deleteProject: (id: string) =>
    request<void>(`/api/projects/${id}`, {
      method: "DELETE",
    }),

  languages: () =>
    request<{ languages: Record<string, string> }>("/api/languages"),

  translate: (text: string, source: string) =>
    request<{
      english_idea: string;
      original_text: string;
      detected_language: string | null;
      engine: "libretranslate" | "ai-fallback";
      original_meaning: string;
    }>("/api/voice/translate", {
      method: "POST",
      body: JSON.stringify({
        text,
        source,
      }),
    }),

  normalizeIdea: (text: string, language: string) =>
    request<{
      english_idea: string;
      original_meaning: string;
      language: string;
    }>("/api/voice/normalize", {
      method: "POST",
      body: JSON.stringify({
        text,
        language,
      }),
    }),

  refineBlueprint: (
    blueprint: Blueprint,
    correction: string,
    language: string,
  ) =>
    request<RefineResult>("/api/ideas/refine", {
      method: "POST",
      body: JSON.stringify({
        blueprint,
        correction,
        language,
      }),
    }),

  simulate: (body: {
    experiment: string;
    variables: Record<string, number>;
    x_label: string;
    y_label: string;
  }) =>
    request<SimulateResult>("/api/lab/simulate", {
      method: "POST",
      body: JSON.stringify(body),
    }),

  compare: (body: {
    experiment: string;
    expected: Pt[];
    actual: Pt[];
    notes: string;
  }) =>
    request<CompareResult>("/api/lab/compare", {
      method: "POST",
      body: JSON.stringify(body),
    }),

  mentor: (message: string, project_id?: string) =>
    request<{ reply: string }>("/api/mentor/chat", {
      method: "POST",
      body: JSON.stringify({
        message,
        project_id,
      }),
    }),
};
