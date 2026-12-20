from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.architect import build_blueprint, mentor_reply
from app.ai.provider import AIUnavailableError
from app.auth.security import get_current_user
from app.database import get_db
from app.memory import service as memory
from app.models.entities import MemoryFact, Project, User
from app.schemas.projects import (
    GenerateIn,
    GenerateOut,
    MentorIn,
    MentorOut,
    ProjectCreate,
    ProjectOut,
    ProjectUpdate,
)

router = APIRouter(prefix="/api", tags=["app"])


def _owned_project(db: Session, user: User, project_id: str) -> Project:
    # Every lookup is scoped to the owner: someone else's ID returns 404, never their data.
    project = db.scalar(select(Project).where(Project.id == project_id, Project.owner_id == user.id))
    if project is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Project not found")
    return project


@router.post("/ideas/generate", response_model=GenerateOut)
def generate_idea(body: GenerateIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    context = memory.as_context(memory.search(db, user.id, body.idea, k=5))
    try:
        blueprint = build_blueprint(body.idea, memory_context=context)
    except AIUnavailableError as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "AI is temporarily unavailable. Please try again shortly.") from exc
    except ValueError as exc:  # covers invalid JSON and pydantic schema-validation errors
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, "AI returned an invalid project. Please try again.") from exc
    return GenerateOut(blueprint=blueprint)


@router.get("/projects", response_model=list[ProjectOut])
def list_projects(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.scalars(select(Project).where(Project.owner_id == user.id).order_by(Project.created_at.desc())).all()


@router.post("/projects", response_model=ProjectOut, status_code=201)
def create_project(body: ProjectCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    project = Project(
        owner_id=user.id,
        original_idea=body.original_idea,
        blueprint=body.blueprint.model_dump(),
        milestones=[{"title": t, "done": False} for t in body.blueprint.timeline],
    )
    db.add(project)
    db.flush()
    memory.remember(
        db,
        user.id,
        "discovery",
        f"Saved project '{body.blueprint.title}' ({', '.join(body.blueprint.stem_categories)}). Idea: {body.original_idea}",
        project_id=project.id,
    )
    db.commit()
    db.refresh(project)
    return project


@router.get("/projects/{project_id}", response_model=ProjectOut)
def get_project(project_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _owned_project(db, user, project_id)


@router.patch("/projects/{project_id}", response_model=ProjectOut)
def update_project(
    project_id: str,
    body: ProjectUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    project = _owned_project(db, user, project_id)
    changes = body.model_dump(exclude_unset=True)
    if changes.get("blueprint") is not None:
        project.blueprint = body.blueprint.model_dump()
    for field in ("status", "milestones", "observations"):
        if changes.get(field) is not None:
            setattr(project, field, changes[field])
    if changes.get("status"):
        memory.remember(
            db,
            user.id,
            "progress",
            f"'{project.blueprint['title']}' moved to status: {changes['status']}",
            project_id=project.id,
        )
    db.commit()
    db.refresh(project)
    return project


@router.delete("/projects/{project_id}", status_code=204)
def delete_project(project_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.delete(_owned_project(db, user, project_id))
    db.commit()


@router.post("/mentor/chat", response_model=MentorOut)
def mentor_chat(body: MentorIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    project_context = ""
    if body.project_id:
        project = _owned_project(db, user, body.project_id)
        project_context = f"{project.blueprint['title']}: {project.blueprint['solution']}"
    recalled = memory.as_context(memory.search(db, user.id, body.message, k=5))
    try:
        reply = mentor_reply(body.message, body.knowledge_level, "\n".join(filter(None, [project_context, recalled])))
    except AIUnavailableError as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "The mentor is temporarily unavailable. Please try again shortly.") from exc
    return MentorOut(reply=reply)


@router.get("/memory", response_model=list[dict])
def list_memory(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(
        select(MemoryFact).where(MemoryFact.owner_id == user.id).order_by(MemoryFact.created_at.desc()).limit(50)
    ).all()
    return [{"id": r.id, "kind": r.kind, "content": r.content, "created_at": r.created_at} for r in rows]
