from fastapi import APIRouter, Depends, HTTPException, status

from app.ai.features import compare_results, normalize_idea, refine_blueprint, simulate_experiment
from app.ai.provider import AIProviderError
from app.services import translate as gtranslate
from app.ai.provider import AIUnavailableError
from app.auth.security import get_current_user
from app.models.entities import User
from app.schemas.features import (
    SUPPORTED_LANGUAGES,
    CompareIn,
    CompareOut,
    LanguagesOut,
    NormalizeIn,
    NormalizeOut,
    RefineIn,
    RefineOut,
    SimulateIn,
    SimulateOut,
    TranslateIn,
    TranslateOut,
)

router = APIRouter(prefix="/api", tags=["features"])

UNAVAILABLE = "AI is temporarily unavailable. Please try again shortly."
INVALID = "AI returned an unexpected result. Please try again."


def _call(fn, *args):
    """Map provider and output failures to clear HTTP errors for every AI-backed feature."""
    try:
        return fn(*args)
    except AIUnavailableError as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, UNAVAILABLE) from exc
    except ValueError as exc:  # invalid JSON or schema mismatch (pydantic errors subclass ValueError)
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, INVALID) from exc


@router.get("/languages", response_model=LanguagesOut)
def languages():
    # Speech input uses browser codes (SUPPORTED_LANGUAGES). Typed text can use any code the translation server lists.
    return LanguagesOut(languages=gtranslate.list_languages() if gtranslate.is_configured() else SUPPORTED_LANGUAGES)


@router.post("/voice/translate", response_model=TranslateOut)
def translate(body: TranslateIn, _user: User = Depends(get_current_user)):
    if not gtranslate.valid_code(body.source):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Unrecognised language code")
    if gtranslate.is_configured():
        try:
            t = gtranslate.translate_to_english(body.text, body.source)
        except AIProviderError as exc:
            raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Translation is temporarily unavailable. Please try again shortly.") from exc
        return TranslateOut(
            english_idea=t.english_text,
            original_text=body.text,
            detected_language=t.detected_language,
            engine="libretranslate",
        )
    # No translation server configured: the AI model keeps the feature working (language must be given).
    if body.source == "auto":
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            "Automatic language detection needs a translation server. Choose the language first.",
        )
    out = _call(normalize_idea, body.text, body.source)
    return TranslateOut(
        english_idea=out.english_idea,
        original_text=body.text,
        detected_language=None,
        engine="ai-fallback",
        original_meaning=out.original_meaning,
    )


@router.post("/voice/normalize", response_model=NormalizeOut)
def normalize(body: NormalizeIn, _user: User = Depends(get_current_user)):
    if body.language not in SUPPORTED_LANGUAGES:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Unsupported language")
    return _call(normalize_idea, body.text, body.language)


@router.post("/ideas/refine", response_model=RefineOut)
def refine(body: RefineIn, _user: User = Depends(get_current_user)):
    return _call(refine_blueprint, body.blueprint, body.correction, body.language)


@router.post("/lab/simulate", response_model=SimulateOut)
def simulate(body: SimulateIn, _user: User = Depends(get_current_user)):
    return _call(simulate_experiment, body)


@router.post("/lab/compare", response_model=CompareOut)
def compare(body: CompareIn, _user: User = Depends(get_current_user)):
    return _call(compare_results, body)
