from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Integer,
    String,
    Text,
    Boolean,
    DateTime,
    ForeignKey,
    JSON,
    Numeric,
    func,
)

from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


# =====================================================
# 1. 旅行需求表
# =====================================================

class TravelRequirementRecord(Base):

    __tablename__ = "travel_requirements"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )

    original_message: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    destination: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    days: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    travelers: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    total_budget: Mapped[Decimal | None] = mapped_column(
        Numeric(16, 2),
        nullable=True,
    )

    requirements_json: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
    )

    is_complete: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        nullable=False,
    )


# =====================================================
# 2. 旅行方案表
# =====================================================

class TravelPlan(Base):

    __tablename__ = "travel_plans"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )

    requirement_id: Mapped[int] = mapped_column(
        ForeignKey("travel_requirements.id"),
        nullable=False,
        index=True,
    )

    title: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    plan_json: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        nullable=False,
    )