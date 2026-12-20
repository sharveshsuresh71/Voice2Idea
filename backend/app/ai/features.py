"""Prompts for multilingual intake, conversational refinement and the STEM lab."""

import json

from app.ai.provider import generate_json
from app.schemas.features import (
    CompareIn,
    CompareOut,
    NormalizeOut,
    RefineOut,
    SimulateIn,
    SimulateOut,
)
from app.schemas.projects import ProjectBlueprint

NORMALIZE_SYSTEM = """You help students who speak in any language (English, Tamil, Hindi, etc.).
Convert their spoken or rough idea into one clear English project idea. Preserve the original meaning exactly;
do not add features the student did not mention. Also restate the student's idea in their own language
(original_meaning), keeping their wording and meaning.
Respond ONLY with JSON: {"english_idea": string, "original_meaning": string}."""


def normalize_idea(text: str, language: str) -> NormalizeOut:
    data = generate_json(NORMALIZE_SYSTEM, f"Language code: {language}\nStudent said:\n{text}")
    return NormalizeOut(english_idea=data["english_idea"], original_meaning=data.get("original_meaning", text), language=language)


REFINE_SYSTEM = """You update a STEM project blueprint based on a student's correction.
The correction may be in any language; interpret it faithfully. Change only what the correction asks for.
Keep the same JSON structure and keys as the input blueprint. Keep safety_notes, and add a new safety note if
the change introduces a hazard. Respond ONLY with JSON: {"blueprint": {...}, "changes_summary": string}."""


def refine_blueprint(blueprint: ProjectBlueprint, correction: str, language: str) -> RefineOut:
    user = (
        f"Correction language: {language}\nStudent correction: {correction}\n\n"
        f"Current blueprint JSON:\n{json.dumps(blueprint.model_dump(), ensure_ascii=False)}"
    )
    data = generate_json(REFINE_SYSTEM, user)
    return RefineOut(
        blueprint=ProjectBlueprint.model_validate(data["blueprint"]),
        changes_summary=data.get("changes_summary", ""),
    )


SIMULATE_SYSTEM = """You are a physics/biology/chemistry simulator for a high-school STEM lab.
Estimate what the experiment would produce for the chosen variables. Use simple, realistic models and state
assumptions. Provide 1 to 4 series, each with 5 to 30 points, x increasing. Keep values physically plausible.
Respond ONLY with JSON:
{"series":[{"name":str,"points":[{"x":number,"y":number}]}],"summary":str,"assumptions":[str]}."""


def simulate_experiment(data: SimulateIn) -> SimulateOut:
    user = (
        f"Experiment: {data.experiment}\nVariables: {json.dumps(data.variables)}\n"
        f"x-axis: {data.x_label}\ny-axis: {data.y_label}"
    )
    out = generate_json(SIMULATE_SYSTEM, user)
    return SimulateOut(
        series=out["series"],
        summary=out.get("summary", ""),
        assumptions=out.get("assumptions", []),
        x_label=data.x_label,
        y_label=data.y_label,
    )


COMPARE_SYSTEM = """You are a lab tutor. A student compared expected results with their actual measurements.
Score how well they match (0-100), list the differences, explain the most likely causes of any failure
(measurement error, uncontrolled variables, wrong model, calibration) without blaming the student, and suggest one
improved next experiment. Respond ONLY with JSON:
{"match_score":int,"differences":[str],"likely_causes":[str],"explanation":str,"next_experiment":str}."""


def compare_results(data: CompareIn) -> CompareOut:
    user = (
        f"Experiment: {data.experiment}\nExpected: {json.dumps([p.model_dump() for p in data.expected])}\n"
        f"Actual: {json.dumps([p.model_dump() for p in data.actual])}\nStudent notes: {data.notes}"
    )
    return CompareOut.model_validate(generate_json(COMPARE_SYSTEM, user))
