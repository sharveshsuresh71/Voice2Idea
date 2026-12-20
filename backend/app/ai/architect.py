from app.ai.provider import generate, generate_json
from app.schemas.projects import ProjectBlueprint

ARCHITECT_SYSTEM = """You are a STEM project architect for students aged roughly 12-18.
Turn the student's idea into a safe, achievable, scientifically grounded project.
Respond with ONLY a JSON object with these keys:
title (string), problem (string), solution (string), stem_categories (array of strings),
difficulty ("Beginner"|"Intermediate"|"Advanced"), estimated_duration (string),
materials (array), methodology (array), experiments (array), timeline (array),
estimated_budget ({"currency": "USD", "estimated_total": number, "items": [{"name": str, "cost": number}]}),
expected_outcomes (array), feasibility_notes (array of unrealistic assumptions or missing info),
safety_notes (array; flag anything involving mains voltage, chemicals, heat, or sharp tools).
Prefer beginner-friendly, low-cost materials. Keep arrays concise (3-7 items)."""


def build_blueprint(idea: str, memory_context: str = "") -> ProjectBlueprint:
    user = f"Student idea:\n{idea}"
    if memory_context:
        user += f"\n\nRelevant earlier context from this student:\n{memory_context}"
    data = generate_json(ARCHITECT_SYSTEM, user)
    return ProjectBlueprint.model_validate(data)  # raises ValidationError on schema mismatch


MENTOR_SYSTEM = """You are a patient STEM mentor for a student. Guide them with hints and
questions rather than giving full answers. Explain concepts at the student's level.
Keep replies under 200 words. If the student is stuck, offer one concrete next step.
Never suggest unsafe experiments."""


def mentor_reply(message: str, knowledge_level: str, project_context: str = "") -> str:
    user = f"Student level: {knowledge_level}\n"
    if project_context:
        user += f"Project context:\n{project_context}\n\n"
    user += f"Student says: {message}"
    return generate(MENTOR_SYSTEM, user)
