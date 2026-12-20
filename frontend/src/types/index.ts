export interface User {
  id: string;
  email: string;
  display_name: string;
}

export interface Blueprint {
  title: string;
  problem: string;
  solution: string;
  stem_categories: string[];
  difficulty: "Beginner" | "Intermediate" | "Advanced";
  estimated_duration: string;
  materials: string[];
  methodology: string[];
  experiments: string[];
  timeline: string[];
  estimated_budget: { currency: string; estimated_total: number; items: Record<string, unknown>[] };
  expected_outcomes: string[];
  feasibility_notes: string[];
  safety_notes: string[];
}

export interface Project {
  id: string;
  original_idea: string;
  blueprint: Blueprint;
  status: "planning" | "building" | "testing" | "done";
  milestones: { title: string; done: boolean }[];
  observations: Record<string, unknown>[];
  created_at: string;
  updated_at: string;
}
