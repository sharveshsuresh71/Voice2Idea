import type { Blueprint, Project } from "../types";

export const blueprint: Blueprint = {
  title: "Smart Plant Monitoring System",
  problem: "Plants are over- or under-watered.",
  solution: "Soil moisture sensing with alerts.",
  stem_categories: ["Biology", "Electronics"],
  difficulty: "Beginner",
  estimated_duration: "3-5 days",
  materials: ["Soil moisture sensor"],
  methodology: [],
  experiments: [],
  timeline: ["Week 1: build sensor"],
  estimated_budget: { currency: "USD", estimated_total: 25, items: [] },
  expected_outcomes: [],
  feasibility_notes: [],
  safety_notes: [],
};

export const project: Project = {
  id: "p1",
  original_idea: "detect when plants need water",
  blueprint,
  status: "planning",
  milestones: [{ title: "Week 1: build sensor", done: false }],
  observations: [],
  created_at: "2026-12-20T00:00:00Z",
  updated_at: "2026-12-20T00:00:00Z",
};
