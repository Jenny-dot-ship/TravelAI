from datetime import datetime, timezone

from langgraph.graph import (
    StateGraph,
    START,
    END,
)

from app.workflows.session_state import (
    SessionState,
)

from app.services.intent_service import (
    parse_edit_intent,
)

from app.services.plan_editor import (
    edit_travel_plan,
)


# =====================================================
# 1. 当前时间
# =====================================================

def current_time() -> str:

    return datetime.now(
        timezone.utc
    ).isoformat()


# =====================================================
# 2. 识别用户修改意图
# =====================================================

async def intent_node(
    state: SessionState,
) -> dict:

    try:

        result = await parse_edit_intent(

            message=state["user_message"],

            plan=state["plan"],

            history=state.get(
                "messages",
                [],
            ),
        )

    except ValueError as exc:

        return {

            "status": "need_clarification",

            "answer": str(exc),

            "actions": [],

            "changes": [],
        }

    actions = [

        item.model_dump(
            mode="json"
        )

        for item in result.actions
    ]

    for action in actions:

        if action["action"] == "clarify":

            return {

                "status": "need_clarification",

                "answer": (
                    action.get("clarification")
                    or "请进一步说明您的修改要求。"
                ),

                "actions": actions,

                "changes": [],
            }

    if all(

        item["action"] == "show_plan"

        for item in actions
    ):

        return {

            "status": "show_plan",

            "actions": actions,

            "changes": [],
        }

    return {

        "status": "editing",

        "actions": actions,

        "changes": [],
    }


# =====================================================
# 3. 意图路由
# =====================================================

def route_after_intent(
    state: SessionState,
) -> str:

    status = state["status"]

    if status == "need_clarification":

        return "clarify"

    if status == "show_plan":

        return "show"

    return "edit"


# =====================================================
# 4. 局部修改旅行方案
# =====================================================

async def edit_node(
    state: SessionState,
) -> dict:

    try:

        result = await edit_travel_plan(

            original_plan=state["plan"],

            original_requirements=state[
                "requirements"
            ],

            actions=state["actions"],
        )

    except ValueError as exc:

        return {

            "status": "need_clarification",

            "answer": str(exc),

            "changes": [],
        }

    validation = result["validation_result"]

    changes = result["changes"]

    answer = "\n".join(changes)

    if validation["passed"]:

        status = "completed"

        answer += "\n旅行方案已更新，约束检查通过。"

    else:

        status = "constraints_unmet"

        issue_messages = [

            item["message"]

            for item in validation["issues"]
        ]

        answer += (

            "\n旅行草案已更新，但仍存在以下问题：\n"

            + "\n".join(issue_messages)
        )

    return {

        "plan": result["plan"],

        "requirements": result["requirements"],

        "validation_result": validation,

        "changes": changes,

        "version": state.get(
            "version",
            1,
        ) + 1,

        "status": status,

        "answer": answer,
    }


# =====================================================
# 5. 查询当前旅行方案
# =====================================================

def show_node(
    state: SessionState,
) -> dict:

    plan = state["plan"]

    budget = plan["budget_summary"]

    answer = (

        f"当前旅行方案：{plan['title']}\n"

        f"旅行目的地：{plan['destination']}\n"

        f"旅行天数：{plan['days']}天\n"

        f"旅行人数：{plan['travelers']}人\n"

        f"当前总预算：{budget['total_budget']}元\n"

        f"预计费用：{budget['estimated_total']}元\n"

        f"剩余预算：{budget['remaining_budget']}元\n"

        f"当前版本：{state.get('version', 1)}"
    )

    validation = state.get(
        "validation_result",
        {},
    )

    status = (
        "completed"
        if validation.get("passed", True)
        else "constraints_unmet"
    )

    return {

        "status": status,

        "answer": answer,

        "changes": [],
    }


# =====================================================
# 6. 保存对话记录
# =====================================================

def record_message_node(
    state: SessionState,
) -> dict:

    history = list(
        state.get("messages", [])
    )

    history.append({

        "role": "user",

        "content": state["user_message"],

        "created_at": current_time(),
    })

    history.append({

        "role": "assistant",

        "content": state["answer"],

        "created_at": current_time(),
    })

    # 当前State保留最近20轮对话
    history = history[-40:]

    return {

        "messages": history,

        "turn_count": state.get(
            "turn_count",
            0,
        ) + 1,
    }


# =====================================================
# 7. 会话初始化节点
# =====================================================

def initialize_node(
    state: SessionState,
) -> dict:

    return {

        "status": "ready",

        "answer": "旅行会话创建成功，可以开始修改行程。",

        "turn_count": 0,

        "version": 1,

        "messages": [],

        "changes": [],

        "actions": [],
    }


# =====================================================
# 8. 工作流入口路由
# =====================================================

def route_start(
    state: SessionState,
) -> str:

    if state.get("status") == "initializing":

        return "initialize"

    return "intent"


# =====================================================
# 9. 创建会话LangGraph
# =====================================================

def build_session_graph(
    checkpointer,
):

    graph = StateGraph(
        SessionState
    )

    graph.add_node(
        "initialize",
        initialize_node,
    )

    graph.add_node(
        "parse_intent",
        intent_node,
    )

    graph.add_node(
        "edit_plan",
        edit_node,
    )

    graph.add_node(
        "show_current_plan",
        show_node,
    )

    graph.add_node(
        "record_message",
        record_message_node,
    )

    graph.add_conditional_edges(

        START,

        route_start,

        {
            "initialize": "initialize",

            "intent": "parse_intent",
        },
    )

    graph.add_edge(
        "initialize",
        END,
    )

    graph.add_conditional_edges(

        "parse_intent",

        route_after_intent,

        {
            "edit": "edit_plan",

            "show": "show_current_plan",

            "clarify": "record_message",
        },
    )

    graph.add_edge(
        "edit_plan",
        "record_message",
    )

    graph.add_edge(
        "show_current_plan",
        "record_message",
    )

    graph.add_edge(
        "record_message",
        END,
    )

    # 启用持久化Checkpoint
    return graph.compile(
        checkpointer=checkpointer
    )