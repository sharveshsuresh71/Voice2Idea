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
  diagram?: string;
  construction_steps?: string[];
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

export interface Pt {
  x: number;
  y: number;
}

export interface SimulateResult {
  series: { name: string; points: Pt[] }[];
  summary: string;
  assumptions: string[];
  x_label: string;
  y_label: string;
  disclaimer: string;
}

export interface CompareResult {
  match_score: number;
  differences: string[];
  likely_causes: string[];
  explanation: string;
  next_experiment: string;
}

export interface RefineResult {
  blueprint: Blueprint;
  changes_summary: string;
}
