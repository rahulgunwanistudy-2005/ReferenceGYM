"""What the product remembers. Papers and flaws are not here: they are versioned data in git."""

from datetime import datetime
from typing import Any, ClassVar
from uuid import UUID, uuid4

from sqlalchemy import ForeignKey, Identity, Index, MetaData, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.types import DateTime


class Base(DeclarativeBase):
    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(column_0_label)s",
            "uq": "uq_%(table_name)s_%(column_0_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s",
            "pk": "pk_%(table_name)s",
        }
    )
    type_annotation_map: ClassVar[dict[Any, Any]] = {
        datetime: DateTime(timezone=True), dict[str, Any]: JSONB, list[Any]: JSONB,
    }  # fmt: skip


class Visitor(Base):
    """An anonymous browser session. No name, email, or IP address."""

    __tablename__ = "sessions"
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Review(Base):
    __tablename__ = "reviews"
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    session_id: Mapped[UUID] = mapped_column(
        ForeignKey("sessions.id", ondelete="CASCADE"), index=True
    )
    item_id: Mapped[str] = mapped_column(index=True)
    content_sha: Mapped[str]
    status: Mapped[str] = mapped_column(default="queued")
    seconds_spent: Mapped[int | None]
    extras: Mapped[list[Any]] = mapped_column(default=list)
    stats: Mapped[dict[str, Any]] = mapped_column(default=dict)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    comments: Mapped[list["ReviewComment"]] = relationship(order_by="ReviewComment.position")
    grades: Mapped[list["Grade"]] = relationship(order_by="Grade.flaw_id")


class ReviewComment(Base):
    __tablename__ = "review_comments"
    review_id: Mapped[UUID] = mapped_column(
        ForeignKey("reviews.id", ondelete="CASCADE"), primary_key=True
    )
    position: Mapped[int] = mapped_column(primary_key=True)
    text: Mapped[str]
    quote: Mapped[str]
    leaf_ids: Mapped[list[Any]]


class ReviewEvent(Base):
    __tablename__ = "review_events"
    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    review_id: Mapped[UUID] = mapped_column(
        ForeignKey("reviews.id", ondelete="CASCADE"), index=True
    )
    stage: Mapped[str]
    detail: Mapped[dict[str, Any]]


class Grade(Base):
    __tablename__ = "grades"
    review_id: Mapped[UUID] = mapped_column(
        ForeignKey("reviews.id", ondelete="CASCADE"), primary_key=True
    )
    flaw_id: Mapped[str] = mapped_column(primary_key=True)
    verdict: Mapped[str]
    quote: Mapped[str]
    comment_id: Mapped[str]
    explanation: Mapped[int]
    reasoning: Mapped[str]
    method: Mapped[str]
    confidence: Mapped[float]
    abstained: Mapped[bool]
    overridden: Mapped[bool] = mapped_column(default=False)


class SkillState(Base):
    __tablename__ = "skill_states"
    session_id: Mapped[UUID] = mapped_column(
        ForeignKey("sessions.id", ondelete="CASCADE"), primary_key=True
    )
    flaw_class: Mapped[str] = mapped_column(primary_key=True)
    rating: Mapped[float]
    attempts: Mapped[int]


class HumanLabel(Base):
    __tablename__ = "human_labels"
    __table_args__ = (UniqueConstraint("review_id", "flaw_id", "labeller"),)
    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    review_id: Mapped[UUID] = mapped_column(ForeignKey("reviews.id", ondelete="CASCADE"))
    flaw_id: Mapped[str]
    labeller: Mapped[str]
    verdict: Mapped[str]


class CachedResponse(Base):
    __tablename__ = "llm_cache"
    key: Mapped[str] = mapped_column(primary_key=True)
    model: Mapped[str]
    text: Mapped[str]
    input_tokens: Mapped[int]
    output_tokens: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now(), index=True)


class Job(Base):
    __tablename__ = "jobs"
    __table_args__ = (Index("ix_jobs_status_id", "status", "id"),)
    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    review_id: Mapped[UUID] = mapped_column(ForeignKey("reviews.id", ondelete="CASCADE"))
    status: Mapped[str] = mapped_column(default="queued")
    attempts: Mapped[int] = mapped_column(default=0)
    started_at: Mapped[datetime | None]
    error: Mapped[str] = mapped_column(default="")
