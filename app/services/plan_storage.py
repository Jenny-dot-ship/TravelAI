from app.db.database import SessionLocal

from app.models.user import User

from app.models.travel import (
    TravelRequirementRecord,
    TravelPlan,
)


def save_travel_plan(
    user_id: int,
    original_message: str,
    requirements: dict,
    total_budget: float | None,
    final_plan: dict,
) -> tuple[int, int]:

    with SessionLocal() as db:

        try:

            # =========================================
            # 1. 检查当前用户
            # =========================================

            user = db.get(
                User,
                user_id,
            )

            if user is None or not user.is_active:

                raise ValueError(
                    "用户不存在或已被禁用"
                )

            # =========================================
            # 2. 保存旅行需求
            # =========================================

            requirement_record = TravelRequirementRecord(

                user_id=user_id,

                original_message=original_message,

                destination=requirements.get(
                    "destination"
                ),

                days=requirements.get(
                    "days"
                ),

                travelers=requirements.get(
                    "travelers"
                ),

                total_budget=total_budget,

                requirements_json={

                    "is_complete": True,

                    "requirements": requirements,

                    "missing_fields": [],

                    "follow_up_questions": [],

                    "total_budget": total_budget,
                },

                is_complete=True,
            )

            db.add(requirement_record)

            # 提交到当前事务，获取自增主键
            db.flush()

            # =========================================
            # 3. 保存旅行方案
            # =========================================

            plan_record = TravelPlan(

                requirement_id=requirement_record.id,

                title=final_plan["title"][:255],

                plan_json=final_plan,
            )

            db.add(plan_record)

            db.flush()

            requirement_id = requirement_record.id

            plan_id = plan_record.id

            # 一次性提交整个事务
            db.commit()

            return requirement_id, plan_id

        except Exception:

            db.rollback()

            raise