import asyncio
import logging
import time

from datetime import date
from app.quality.plan_checker import build_quality_feedback
from decimal import Decimal

from app.workflows.planner_state import (
    PlannerState,
)

from app.services.travel_parser import (
    parse_travel_requirement,
)

from app.services.itinerary_service import (
    select_attractions,
    generate_itinerary,
)

from app.services.plan_storage import (
    save_travel_plan,
)

from app.tools.amap_tools import (
    get_weather,
    search_attractions,
    search_restaurants,
    search_hotels,
)

from app.tools.rag_tools import (
    search_travel_knowledge,
)


logger = logging.getLogger(__name__)


# =====================================================
# 1. 工作流节点执行记录
# =====================================================

def make_trace(
    state: PlannerState,
    node: str,
    start_time: float,
    detail: str,
    status: str = "success",
) -> list[dict]:

    traces = list(
        state.get("trace", [])
    )

    traces.append({

        "node": node,

        "status": status,

        "duration_ms": round(
            (
                time.perf_counter()
                - start_time
            ) * 1000,
            2,
        ),

        "detail": detail,
    })

    return traces


# =====================================================
# 2. 需求解析节点
# =====================================================

async def parse_node(
    state: PlannerState,
) -> dict:

    start_time = time.perf_counter()

    result = await parse_travel_requirement(
        state["message"]
    )

    requirements = (
        result.requirements.model_dump(
            mode="json"
        )
    )

    missing_fields = list(
        result.missing_fields
    )

    questions = list(
        result.follow_up_questions
    )

    destination = requirements.get(
        "destination"
    )

    # 检查模型提取的目的地是否有原始输入依据
    if destination:

        normalized_city = (
            destination.strip()
            .removesuffix("市")
        )

        if (
            not normalized_city
            or normalized_city not in state["message"]
        ):

            requirements["destination"] = None

            if "destination" not in missing_fields:

                missing_fields.append(
                    "destination"
                )

                questions.append(
                    "请明确您希望前往的目的地城市。"
                )

    days = requirements.get("days")

    status = "running"

    response_message = "旅行需求解析完成"

    # 当前Day 8支持单城市1至7天规划
    if days and days > 7:

        status = "failed"

        response_message = (
            "当前规划模块支持1至7天的单城市旅行，"
            "请缩短本次规划天数。"
        )

    if (
        result.total_budget is not None
        and result.total_budget >= 100_000_000_000_000
    ):

        status = "failed"

        response_message = "旅行预算超出数据库支持范围"

    if (
        requirements.get("destination")
        and len(requirements["destination"]) > 255
    ):

        status = "failed"

        response_message = "目的地名称过长"

    return {

        "requirements": requirements,

        "is_complete": not missing_fields,

        "total_budget": result.total_budget,

        "missing_fields": missing_fields,

        "follow_up_questions": questions,

        "status": status,

        "response_message": response_message,

        "trace": make_trace(

            state,

            "parse_requirements",

            start_time,

            f"目的地：{requirements.get('destination')}，"
            f"天数：{days}，"
            f"人数：{requirements.get('travelers')}",

            status=(
                "failed"
                if status == "failed"
                else "success"
            ),
        ),
    }


# =====================================================
# 3. 缺失信息追问节点
# =====================================================

def clarification_node(
    state: PlannerState,
) -> dict:

    start_time = time.perf_counter()

    questions = state.get(
        "follow_up_questions",
        [],
    )

    return {

        "status": "need_clarification",

        "response_message": (
            "为了生成旅行方案，请补充以下信息："
        ),

        "trace": make_trace(

            state,

            "clarification",

            start_time,

            f"需要补充{len(questions)}项信息",
        ),
    }


# =====================================================
# 4. 筛选可用POI
# =====================================================

def valid_pois(
    result: dict,
) -> list[dict]:

    valid = []

    seen = set()

    for poi in result.get("pois", []):

        poi_id = poi.get("poi_id")

        if not isinstance(poi_id, str):
            continue

        if not poi.get("name"):
            continue

        if not poi.get("location"):
            continue

        if poi_id in seen:
            continue

        seen.add(poi_id)

        valid.append(poi)

    return valid


# =====================================================
# 5. 根据旅行日期过滤天气
# =====================================================

def filter_weather(
    weather_result: dict,
    requirements: dict,
) -> dict:

    start_date = date.fromisoformat(
        requirements["start_date"]
    )

    end_date = date.fromisoformat(
        requirements["end_date"]
    )

    matched = []

    for item in weather_result.get(
        "forecasts",
        [],
    ):

        try:

            forecast_date = date.fromisoformat(
                item["date"]
            )

        except (ValueError, TypeError, KeyError):

            continue

        if start_date <= forecast_date <= end_date:

            matched.append(item)

    return {

        "city": requirements["destination"],

        "available": bool(matched),

        "report_time": weather_result.get(
            "report_time"
        ),

        "forecast_count": len(matched),

        "forecasts": matched,
    }


# =====================================================
# 6. 目的地研究节点
# =====================================================

async def research_node(
    state: PlannerState,
) -> dict:

    start_time = time.perf_counter()

    requirements = state["requirements"]

    city = requirements["destination"]

    warnings = list(
        state.get("warnings", [])
    )

    # 定义需要执行的独立任务
    tasks = {

        "weather": get_weather.ainvoke({

            "city": city,

            "weather_type": "all",
        }),

        "attractions": search_attractions.ainvoke({

            "city": city,

            "keywords": "旅游景点",

            "limit": 10,
        }),

        "restaurants": search_restaurants.ainvoke({

            "city": city,

            "keywords": "当地特色美食",

            "limit": 5,
        }),

        "hotels": search_hotels.ainvoke({

            "city": city,

            "keywords": "酒店",

            "limit": 5,
        }),

        "knowledge": search_travel_knowledge.ainvoke({

            "city": city,

            "query": (
                state["message"]
                + " 旅行攻略 景点安排 住宿 注意事项"
            )[:1000],

            "top_k": 5,
        }),
    }

    # 并发执行查询
    values = await asyncio.gather(

        *tasks.values(),

        return_exceptions=True,
    )

    results = {}

    labels = {
        "weather": "天气",
        "attractions": "景点",
        "restaurants": "餐厅",
        "hotels": "酒店",
        "knowledge": "旅游知识库",
    }

    for name, value in zip(
        tasks.keys(),
        values,
        strict=True,
    ):

        if isinstance(value, BaseException):

            if isinstance(
                value,
                asyncio.CancelledError,
            ):

                raise value

            logger.warning(
                "研究任务失败：%s，异常类型：%s",
                name,
                type(value).__name__,
            )

            warnings.append(
                f"{labels[name]}查询失败"
            )

            results[name] = {}

        elif isinstance(value, dict):

            results[name] = value

        else:

            warnings.append(
                f"{labels[name]}返回格式异常"
            )

            results[name] = {}

    attractions = valid_pois(
        results["attractions"]
    )

    restaurants = valid_pois(
        results["restaurants"]
    )

    hotels = valid_pois(
        results["hotels"]
    )

    knowledge = results["knowledge"].get(
        "results",
        [],
    )

    weather = filter_weather(
        results["weather"],
        requirements,
    )

    if not weather["available"]:

        warnings.append(
            "出行日期暂无可用天气预报，"
            "建议临近出发时重新查询。"
        )

    elif weather["forecast_count"] < requirements["days"]:

        warnings.append(
            "目前仅能查询到部分出行日期的天气。"
        )

    if not knowledge:

        warnings.append(
            "当前城市暂无可用的旅游知识库资料。"
        )

    if not restaurants:

        warnings.append(
            "未获取到有效餐厅候选。"
        )

    if not hotels:

        warnings.append(
            "未获取到有效酒店候选。"
        )

    status = "running"

    response_message = "目的地研究完成"

    if len(attractions) < requirements["days"]:

        status = "failed"

        response_message = (
            "可用景点数量不足，"
            "无法为每天安排不同景点，"
            "请检查目的地或高德地图接口。"
        )

    detail = (
        f"获取{len(attractions)}个景点，"
        f"{len(restaurants)}家餐厅，"
        f"{len(hotels)}家酒店，"
        f"{len(knowledge)}条知识库资料"
    )

    trace_status = "success"

    if status == "failed":

        trace_status = "failed"

    elif warnings:

        trace_status = "partial"

    return {

        "weather": weather,

        "attractions": attractions,

        "restaurants": restaurants,

        "hotels": hotels,

        "knowledge": knowledge,

        "warnings": warnings,

        "status": status,

        "response_message": response_message,

        "trace": make_trace(
            state,
            "destination_research",
            start_time,
            detail,
            status=trace_status,
        ),
    }


# =====================================================
# 7. 景点筛选节点
# =====================================================

async def selection_node(
    state: PlannerState,
) -> dict:

    start_time = time.perf_counter()

    selected, reason = await select_attractions(

        requirements=state["requirements"],

        attractions=state["attractions"],
    )

    return {

        "selected_attractions": selected,

        "selection_reason": reason,

        "trace": make_trace(

            state,

            "select_attractions",

            start_time,

            f"从{len(state['attractions'])}个候选景点中"
            f"筛选出{len(selected)}个景点",
        ),
    }


# =====================================================
# 8. 行程生成节点
# =====================================================

# =====================================================
# Day 9 支持Reflection的行程生成节点
# =====================================================

async def itinerary_node(
    state: PlannerState,
) -> dict:

    start_time = time.perf_counter()

    retry_count = state.get(
        "retry_count",
        0,
    )

    feedback = state.get(
        "reflection_feedback",
        "",
    )

    print("\n" + "=" * 60)

    print(
        f"当前为第{retry_count + 1}轮旅行规划"
    )

    print("=" * 60)

    plan = await generate_itinerary(

        requirements=state["requirements"],

        selected_attractions=state[
            "selected_attractions"
        ],

        weather=state["weather"],

        restaurants=state["restaurants"],

        hotels=state["hotels"],

        knowledge=state["knowledge"],

        total_budget=state["total_budget"],

        reflection_feedback=feedback,
    )

    research_warnings = state.get(

        "research_warnings",

        state.get("warnings", []),
    )

    return {

        "generated_plan": plan,

        "research_warnings": list(
            research_warnings
        ),

        "warnings": list(
            research_warnings
        ),

        "trace": make_trace(

            state,

            "generate_itinerary",

            start_time,

            f"第{retry_count + 1}轮规划，"
            f"生成{len(plan['daily_plans'])}天行程",
        ),
    }

# =====================================================
# 9. 金额计算辅助函数
# =====================================================

def money(value) -> Decimal:

    return Decimal(
        str(value)
    ).quantize(
        Decimal("0.01")
    )


# =====================================================
# 10. 行程整理及预算统计节点
# =====================================================

def validation_node(
    state: PlannerState,
) -> dict:

    start_time = time.perf_counter()

    plan = state["generated_plan"]

    requirements = state["requirements"]

    warnings = list(
        state.get("warnings", [])
    )

    poi_map = {

        item["poi_id"]: item

        for item in state["selected_attractions"]
    }

    activity_total = Decimal("0")

    meal_total = Decimal("0")

    hotel_total = Decimal("0")

    local_transport_total = Decimal("0")

    enriched_days = []

    for daily in plan["daily_plans"]:

        activities = []

        daily_activity_cost = Decimal("0")

        for activity in daily["activities"]:

            poi = poi_map[
                activity["poi_id"]
            ]

            enriched_activity = {

                **activity,

                "name": poi.get("name"),

                "address": poi.get("address"),

                "location": poi.get("location"),

                "longitude": poi.get("longitude"),

                "latitude": poi.get("latitude"),

                "district": poi.get("district"),

                "rating": poi.get("rating"),
            }

            activities.append(
                enriched_activity
            )

            daily_activity_cost += money(
                activity["estimated_cost"]
            )

        meal_cost = money(
            daily["meal_cost"]
        )

        hotel_cost = money(
            daily["hotel_cost"]
        )

        transport_cost = money(
            daily["local_transport_cost"]
        )

        daily_total = (

            daily_activity_cost
            + meal_cost
            + hotel_cost
            + transport_cost
        )

        activity_total += daily_activity_cost

        meal_total += meal_cost

        hotel_total += hotel_cost

        local_transport_total += transport_cost

        enriched_days.append({

            **daily,

            "activities": activities,

            "daily_estimated_cost": float(
                daily_total
            ),
        })

    intercity_total = money(
        plan["intercity_transport_cost"]
    )

    estimated_total = (

        activity_total
        + meal_total
        + hotel_total
        + local_transport_total
        + intercity_total
    )

    budget = money(
        state["total_budget"]
    )

    remaining_budget = budget - estimated_total

    within_budget = remaining_budget >= 0

    if not within_budget:

        warnings.append(
            f"当前方案预计超出预算"
            f"{abs(remaining_budget):.2f}元，"
            "需要进一步优化。"
        )

    budget_summary = {

        "currency": "CNY",

        "total_budget": float(budget),

        "activity_cost": float(activity_total),

        "meal_cost": float(meal_total),

        "hotel_cost": float(hotel_total),

        "local_transport_cost": float(
            local_transport_total
        ),

        "intercity_transport_cost": float(
            intercity_total
        ),

        "estimated_total": float(
            estimated_total
        ),

        "remaining_budget": float(
            remaining_budget
        ),

        "within_budget": within_budget,

        "price_type": "模型估算",
    }

    # 旅游知识库来源
    sources = [

        {

            "chunk_id": item.get("chunk_id"),

            "filename": item.get("filename"),

            "category": item.get("category"),

            "page_number": item.get("page_number"),

            "score": item.get("score"),

            "source": item.get("source"),
        }

        for item in state["knowledge"]
    ]

    final_plan = {

        "title": plan["title"],

        "destination": requirements["destination"],

        "start_date": requirements["start_date"],

        "end_date": requirements["end_date"],

        "days": requirements["days"],

        "travelers": requirements["travelers"],

        "overview": plan["overview"],

        "selection_reason": state["selection_reason"],

        "daily_plans": enriched_days,

        "weather": state["weather"],

        "recommended_restaurants": state[
            "restaurants"
        ],

        "recommended_hotels": state["hotels"],

        "budget_summary": budget_summary,

        "knowledge_sources": sources,

        "tips": plan["tips"],

        "warnings": warnings,

        "route_verified": False,
    }

    return {

        "final_plan": final_plan,

        "warnings": warnings,

        "trace": make_trace(

            state,

            "validate_itinerary",

            start_time,

            f"预计费用{estimated_total:.2f}元，"
            f"预算{budget:.2f}元",

            status=(
                "success"
                if within_budget
                else "partial"
            ),
        ),
    }


# =====================================================
# 11. 保存旅行方案节点
# =====================================================

async def save_node(
    state: PlannerState,
) -> dict:

    start_time = time.perf_counter()

    requirement_id, plan_id = await asyncio.to_thread(

        save_travel_plan,

        user_id=state["user_id"],

        original_message=state["message"],

        requirements=state["requirements"],

        total_budget=state["total_budget"],

        final_plan=state["final_plan"],
    )

    return {

        "requirement_id": requirement_id,

        "plan_id": plan_id,

        "status": "completed",

        "response_message": (
            "旅行方案草案生成并保存成功"
        ),

        "trace": make_trace(

            state,

            "save_plan",

            start_time,

            f"旅行需求ID：{requirement_id}，"
            f"旅行方案ID：{plan_id}",
        ),
    }


# =====================================================
# 12. 失败节点
# =====================================================

def failure_node(
    state: PlannerState,
) -> dict:

    start_time = time.perf_counter()

    message = state.get(
        "response_message",
        "旅行规划失败",
    )

    return {

        "status": "failed",

        "response_message": message,

        "trace": make_trace(
            state,
            "failure",
            start_time,
            message,
            status="failed",
        ),
    }