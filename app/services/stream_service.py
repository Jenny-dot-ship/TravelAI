import asyncio
import json
import logging
import time
import uuid

from contextlib import aclosing

from collections.abc import AsyncIterator

from app.schemas.planner import (
    PlannerResponse,
)

from app.workflows.planner_graph import (
    planner_graph,
    MAX_RETRIES,
)


logger = logging.getLogger(__name__)


# =====================================================
# 1. 节点中文名称
# =====================================================

NODE_NAMES = {

    "parse_requirements": "旅行需求解析",

    "clarification": "补充旅行信息",

    "destination_research": "目的地研究与知识库检索",

    "select_attractions": "景点智能筛选",

    "generate_itinerary": "每日行程生成",

    "validate_itinerary": "费用统计与基础校验",

    "route_optimization": "交通路线优化",

    "constraint_check": "预算及时间约束检查",

    "reflection": "自动反思与重新规划",

    "save_plan": "旅行方案保存",

    "constraints_unmet": "约束检查未通过",

    "failure": "旅行规划失败",
}


# =====================================================
# 2. 生成SSE消息
# =====================================================

def format_sse(
    event: str,
    data: dict,
) -> str:

    payload = json.dumps(

        data,

        ensure_ascii=False,

        default=str,

        allow_nan=False,
    )

    return (
        f"event: {event}\n"
        f"data: {payload}\n\n"
    )


# =====================================================
# 3. 根据当前节点判断下一个阶段
# =====================================================

def get_next_stage(
    node: str,
    state: dict,
) -> str | None:

    if node == "parse_requirements":

        if state.get("status") == "failed":

            return None

        if not state.get("is_complete"):

            return "正在整理需要补充的旅行信息"

        return (
            "正在查询天气、景点、美食、酒店"
            "并检索旅游知识库"
        )

    if node == "destination_research":

        if state.get("status") == "failed":

            return None

        return "正在根据您的偏好筛选旅游景点"

    if node == "select_attractions":

        return "正在生成每日旅行行程"

    if node == "generate_itinerary":

        return "正在统计费用并检查行程结构"

    if node == "validate_itinerary":

        return "正在调用高德地图优化交通路线"

    if node == "route_optimization":

        if state.get("status") == "failed":

            return None

        return "正在检查时间安排和旅行预算"

    if node == "constraint_check":

        validation = state.get(
            "validation_result",
            {},
        )

        if validation.get("passed"):

            return "正在保存旅行方案"

        if (
            state.get("retry_count", 0)
            < state.get("max_retries", MAX_RETRIES)
        ):

            return "检测到未满足的约束，正在生成优化建议"

        return "已达到重新规划上限，正在整理结果"

    if node == "reflection":

        retry_count = state.get(
            "retry_count",
            0,
        )

        return (
            f"正在进行第{retry_count}次重新规划"
        )

    return None


# =====================================================
# 4. SSE流式旅行规划
# =====================================================

async def stream_travel_plan(

    message: str,

    user_id: int,

) -> AsyncIterator[str]:

    request_id = uuid.uuid4().hex

    start_time = time.perf_counter()

    emitted_trace_count = 0

    final_state = None

    # 初始化Day 9相同的工作流状态
    initial_state = {

        "user_id": user_id,

        "message": message,

        "status": "running",

        "trace": [],

        "warnings": [],

        "follow_up_questions": [],

        "retry_count": 0,

        "max_retries": MAX_RETRIES,

        "reflection_feedback": "",

        "optimization_history": [],

        "route_cache": {},
    }

    yield format_sse(

        "start",

        {
            "request_id": request_id,

            "message": "智能旅行规划工作流已启动",
        },
    )

    yield format_sse(

        "progress",

        {
            "request_id": request_id,

            "node": "parse_requirements",

            "message": "正在解析您的旅行需求",
        },
    )

    try:

        # =============================================
        # 执行一次完整的LangGraph工作流
        # =============================================

        stream = planner_graph.astream(

            initial_state,

            config={
                "recursion_limit": 40,
            },

            stream_mode="values",
        )

        async with aclosing(stream):

            async for state in stream:

                final_state = state

                traces = state.get(
                    "trace",
                    [],
                )

                # 只推送本次新增的节点记录
                new_traces = traces[
                    emitted_trace_count:
                ]

                for trace in new_traces:

                    node = trace["node"]

                    emitted_trace_count += 1

                    yield format_sse(

                        "node_completed",

                        {

                            "request_id": request_id,

                            "step": emitted_trace_count,

                            "node": node,

                            "node_name": (
                                NODE_NAMES.get(
                                    node,
                                    node,
                                )
                            ),

                            "status": trace["status"],

                            "detail": trace["detail"],

                            "duration_ms": (
                                trace["duration_ms"]
                            ),

                            "retry_count": state.get(
                                "retry_count",
                                0,
                            ),
                        },
                    )

                    next_stage = get_next_stage(

                        node,

                        state,
                    )

                    if next_stage:

                        yield format_sse(

                            "progress",

                            {

                                "request_id": request_id,

                                "message": next_stage,
                            },
                        )

        # =============================================
        # 整理最终结果
        # =============================================

        if final_state is None:

            raise RuntimeError(
                "工作流没有返回有效状态"
            )

        duration_ms = round(

            (
                time.perf_counter()
                - start_time
            ) * 1000,

            2,
        )

        result = PlannerResponse(

            status=final_state["status"],

            user_id=user_id,

            requirement_id=final_state.get(
                "requirement_id"
            ),

            plan_id=final_state.get(
                "plan_id"
            ),

            message=final_state.get(
                "response_message",
                "",
            ),

            requirements=final_state.get(
                "requirements"
            ),

            follow_up_questions=final_state.get(
                "follow_up_questions",
                [],
            ),

            plan=final_state.get(
                "final_plan"
            ),

            warnings=final_state.get(
                "warnings",
                [],
            ),

            retry_count=final_state.get(
                "retry_count",
                0,
            ),

            validation_result=final_state.get(
                "validation_result"
            ),

            optimization_history=final_state.get(
                "optimization_history",
                [],
            ),

            trace=final_state.get(
                "trace",
                [],
            ),

            total_duration_ms=duration_ms,
        )

        yield format_sse(

            "result",

            {

                "request_id": request_id,

                "data": result.model_dump(
                    mode="json"
                ),
            },
        )

        yield format_sse(

            "done",

            {

                "request_id": request_id,

                "success": (
                    result.status == "completed"
                ),

                "status": result.status,

                "total_duration_ms": duration_ms,
            },
        )

    except asyncio.CancelledError:

        logger.info(

            "客户端断开连接，request_id=%s",

            request_id,
        )

        raise

    except Exception as exc:

        logger.error(

            "流式规划失败，request_id=%s，"
            "异常类型=%s",

            request_id,

            type(exc).__name__,
        )

        yield format_sse(

            "error",

            {

                "request_id": request_id,

                "message": (
                    "旅行规划执行失败，请检查后端运行日志"
                ),

                "error_type": type(exc).__name__,
            },
        )

        yield format_sse(

            "done",

            {

                "request_id": request_id,

                "success": False,

                "status": "failed",
            },
        )