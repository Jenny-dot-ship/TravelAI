import asyncio
import uuid

from contextlib import asynccontextmanager

from pathlib import Path

from sqlalchemy import select

from langgraph.checkpoint.sqlite.aio import (
    AsyncSqliteSaver,
)

from app.db.database import SessionLocal

from app.models.travel import (
    TravelPlan,
    TravelRequirementRecord,
)

from app.models.travel_session import (
    TravelSession,
)

from app.schemas.session import (
    SessionResponse,
)

from app.workflows.session_graph import (
    build_session_graph,
)

from app.services.plan_storage import (
    save_travel_plan,
)


# =====================================================
# 1. Checkpoint文件位置
# =====================================================

PROJECT_ROOT = Path(
    __file__
).resolve().parents[2]


CHECKPOINT_DIR = (
    PROJECT_ROOT
    / "data"
    / "checkpoints"
)


CHECKPOINT_DIR.mkdir(
    parents=True,
    exist_ok=True,
)


CHECKPOINT_PATH = (
    CHECKPOINT_DIR
    / "travel_sessions.sqlite"
)


# =====================================================
# 2. 单进程会话并发控制
# =====================================================

SESSION_LOCKS = [
    asyncio.Lock()
    for _ in range(64)
]


def get_session_lock(
    thread_id: str,
) -> asyncio.Lock:

    index = hash(thread_id) % len(
        SESSION_LOCKS
    )

    return SESSION_LOCKS[index]


# =====================================================
# 3. 会话异常
# =====================================================

class SessionNotFoundError(Exception):
    pass


class SessionStateError(Exception):
    pass


# =====================================================
# 4. 创建Checkpointer与工作流
# =====================================================

@asynccontextmanager
async def open_session_graph():

    async with AsyncSqliteSaver.from_conn_string(

        str(CHECKPOINT_PATH)

    ) as checkpointer:

        graph = build_session_graph(
            checkpointer
        )

        yield graph


# =====================================================
# 5. 构造LangGraph配置
# =====================================================

def build_config(
    thread_id: str,
) -> dict:

    return {

        "configurable": {

            "thread_id": thread_id,
        },

        "recursion_limit": 20,
    }


# =====================================================
# 6. 加载用户已有旅行方案
# =====================================================

def load_original_plan(
    user_id: int,
    plan_id: int,
) -> dict:

    with SessionLocal() as db:

        statement = (

            select(
                TravelPlan,
                TravelRequirementRecord,
            )

            .join(

                TravelRequirementRecord,

                TravelPlan.requirement_id
                == TravelRequirementRecord.id,
            )

            .where(

                TravelPlan.id == plan_id,

                TravelRequirementRecord.user_id
                == user_id,
            )
        )

        row = db.execute(
            statement
        ).first()

        if row is None:

            raise SessionNotFoundError(
                "旅行方案不存在"
            )

        plan, requirement = row

        if "constraint_check" not in plan.plan_json:

            raise SessionStateError(
                "请选择Day 9生成并完成约束检查的旅行方案"
            )

        return {

            "title": plan.title,

            "requirements": (
                requirement.requirements_json[
                    "requirements"
                ]
            ),

            "plan": plan.plan_json,
        }


# =====================================================
# 7. 记录MySQL会话归属
# =====================================================

def register_session(
    thread_id: str,
    user_id: int,
    plan_id: int,
    title: str,
):

    with SessionLocal() as db:

        session = TravelSession(

            thread_id=thread_id,

            user_id=user_id,

            original_plan_id=plan_id,

            title=title,
        )

        db.add(session)

        db.commit()


# =====================================================
# 8. 校验会话归属
# =====================================================

def check_session_owner(
    thread_id: str,
    user_id: int,
):

    with SessionLocal() as db:

        session = db.scalar(

            select(TravelSession)

            .where(

                TravelSession.thread_id
                == thread_id,

                TravelSession.user_id
                == user_id,
            )
        )

        if session is None:

            raise SessionNotFoundError(
                "旅行会话不存在"
            )


# =====================================================
# 9. 响应格式转换
# =====================================================

def build_session_response(
    state: dict,
) -> SessionResponse:

    return SessionResponse(

        thread_id=state["thread_id"],

        user_id=state["user_id"],

        original_plan_id=state[
            "original_plan_id"
        ],

        turn_count=state.get(
            "turn_count",
            0,
        ),

        version=state.get(
            "version",
            1,
        ),

        status=state["status"],

        answer=state.get(
            "answer",
            "",
        ),

        requirements=state["requirements"],

        plan=state["plan"],

        changes=state.get(
            "changes",
            [],
        ),

        validation_result=state.get(
            "validation_result",
            {},
        ),

        messages=state.get(
            "messages",
            [],
        ),
    )


# =====================================================
# 10. 创建旅行会话
# =====================================================

async def create_travel_session(
    user_id: int,
    plan_id: int,
) -> SessionResponse:

    original = await asyncio.to_thread(

        load_original_plan,

        user_id,

        plan_id,
    )

    thread_id = uuid.uuid4().hex

    initial_state = {

        "thread_id": thread_id,

        "user_id": user_id,

        "original_plan_id": plan_id,

        "requirements": original[
            "requirements"
        ],

        "plan": original["plan"],

        "status": "initializing",

        "messages": [],

        "turn_count": 0,

        "version": 1,

        "validation_result": original[
            "plan"
        ].get(
            "constraint_check",
            {},
        ),
    }

    config = build_config(
        thread_id
    )

    async with open_session_graph() as graph:

        result = await graph.ainvoke(

            initial_state,

            config=config,
        )

    await asyncio.to_thread(

        register_session,

        thread_id,

        user_id,

        plan_id,

        original["title"],
    )

    return build_session_response(
        result
    )


# =====================================================
# 11. 检查Checkpoint内容
# =====================================================

def validate_snapshot(
    snapshot,
    user_id: int,
    thread_id: str,
) -> dict:

    state = snapshot.values

    if (
        not state
        or state.get("user_id") != user_id
        or state.get("thread_id") != thread_id
    ):

        raise SessionStateError(
            "会话状态缺失或不匹配"
        )

    if snapshot.next:

        raise SessionStateError(
            "上一轮会话执行未完成，请检查服务日志"
        )

    return state


# =====================================================
# 12. 多轮会话交互
# =====================================================

async def chat_with_session(
    thread_id: str,
    user_id: int,
    message: str,
) -> SessionResponse:

    await asyncio.to_thread(

        check_session_owner,

        thread_id,

        user_id,
    )

    config = build_config(
        thread_id
    )

    async with get_session_lock(thread_id):

        async with open_session_graph() as graph:

            snapshot = await graph.aget_state(
                config
            )

            validate_snapshot(

                snapshot,

                user_id,

                thread_id,
            )

            # 只提交本轮新增的信息
            result = await graph.ainvoke(

                {

                    "user_message": message,

                    "status": "processing",

                    "changes": [],

                    "actions": [],
                },

                config=config,
            )

    return build_session_response(
        result
    )


# =====================================================
# 13. 读取会话状态
# =====================================================

async def get_session_state(
    thread_id: str,
    user_id: int,
) -> SessionResponse:

    await asyncio.to_thread(

        check_session_owner,

        thread_id,

        user_id,
    )

    config = build_config(thread_id)

    async with get_session_lock(thread_id):

        async with open_session_graph() as graph:

            snapshot = await graph.aget_state(
                config
            )

            state = validate_snapshot(

                snapshot,

                user_id,

                thread_id,
            )

    return build_session_response(
        state
    )


# =====================================================
# 14. 保存当前方案为新的MySQL旅行方案
# =====================================================

async def save_session_plan(
    thread_id: str,
    user_id: int,
) -> dict:

    state = await get_session_state(

        thread_id=thread_id,

        user_id=user_id,
    )

    if not state.validation_result.get(
        "passed",
        False,
    ):

        raise SessionStateError(
            "当前方案仍存在未满足的约束，请先完成调整"
        )

    plan = state.plan

    plan["source_thread_id"] = thread_id

    plan["session_version"] = state.version

    requirement_id, plan_id = await asyncio.to_thread(

        save_travel_plan,

        user_id=user_id,

        original_message=(
            f"基于原方案{state.original_plan_id}"
            f"修改的第{state.version}版旅行方案"
        ),

        requirements=state.requirements,

        total_budget=plan[
            "budget_summary"
        ]["total_budget"],

        final_plan=plan,
    )

    return {

        "message": "当前旅行方案已保存为新版本",

        "thread_id": thread_id,

        "original_plan_id": state.original_plan_id,

        "new_requirement_id": requirement_id,

        "new_plan_id": plan_id,

        "version": state.version,
    }