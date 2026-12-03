from collections.abc import Mapping, Sequence
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import SkillState
from engine.builder import Flaw
from engine.grader.types import FlawGrade
from engine.skill import Skill, update


def load(db: Session, session_id: UUID | None) -> dict[str, Skill]:
    if session_id is None:
        return {}
    rows = db.scalars(select(SkillState).where(SkillState.session_id == session_id))
    return {r.flaw_class: Skill(r.rating, r.attempts) for r in rows}


def learn(
    db: Session,
    session_id: UUID,
    flaws: Sequence[Flaw],
    grades: Sequence[FlawGrade],
    found: Mapping[str, float],
) -> None:
    for name, skill in update(load(db, session_id), flaws, grades, found).items():
        db.merge(
            SkillState(
                session_id=session_id, flaw_class=name, rating=skill.rating, attempts=skill.attempts
            )
        )
