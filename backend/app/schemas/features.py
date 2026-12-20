
from pydantic import BaseModel, Field

from app.schemas.projects import ProjectBlueprint

# Languages offered in Voice Studio (BCP-47 codes for the browser speech engine).
SUPPORTED_LANGUAGES = {
    "en-US": "English",
    "ta-IN": "Tamil",
    "hi-IN": "Hindi",
    "te-IN": "Telugu",
    "kn-IN": "Kannada",
    "ml-IN": "Malayalam",
    "bn-IN": "Bengali",
    "mr-IN": "Marathi",
    "gu-IN": "Gujarati",
    "fr-FR": "French",
    "es-ES": "Spanish",
}


class TranslateIn(BaseModel):
    text: str = Field(min_length=2, max_length=4000)
    source: str = Field(default="auto", max_length=12, description="ISO code, or 'auto' to detect")


class TranslateOut(BaseModel):
    english_idea: str
    original_text: str
    detected_language: str | None
    engine: str  # "google-translate" or "ai-fallback"
    original_meaning: str = ""


class NormalizeIn(BaseModel):
    text: str = Field(min_length=2, max_length=4000)
    language: str = Field(default="en-US", max_length=10)


class NormalizeOut(BaseModel):
    english_idea: str
    original_meaning: str  # the student's words restated in their own language, unchanged in meaning
    language: str


class RefineIn(BaseModel):
    blueprint: ProjectBlueprint
    correction: str = Field(min_length=2, max_length=2000, description="Spoken or typed correction, any supported language")
    language: str = Field(default="en-US", max_length=10)


class RefineOut(BaseModel):
    blueprint: ProjectBlueprint
    changes_summary: str


class SimulateIn(BaseModel):
    experiment: str = Field(min_length=3, max_length=300)
    variables: dict[str, float] = Field(description="Independent variables and their chosen values", max_length=6)
    x_label: str = Field(default="time (s)", max_length=60)
    y_label: str = Field(default="measurement", max_length=60)


class Point(BaseModel):
    x: float
    y: float


class Series(BaseModel):
    name: str
    points: list[Point] = Field(min_length=2, max_length=200)


class SimulateOut(BaseModel):
    series: list[Series] = Field(min_length=1, max_length=4)
    summary: str
    assumptions: list[str]
    x_label: str
    y_label: str
    disclaimer: str = "Simulated estimate from an AI model, not a physical measurement."


class CompareIn(BaseModel):
    experiment: str = Field(min_length=3, max_length=300)
    expected: list[Point] = Field(min_length=2, max_length=200)
    actual: list[Point] = Field(min_length=2, max_length=200)
    notes: str = Field(default="", max_length=1000)


class CompareOut(BaseModel):
    match_score: int = Field(ge=0, le=100)
    differences: list[str]
    likely_causes: list[str]
    explanation: str
    next_experiment: str


class LanguagesOut(BaseModel):
    languages: dict[str, str]



