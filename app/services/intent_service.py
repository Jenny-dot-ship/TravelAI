import json

from langchain_core.messages import (
    SystemMessage,
    HumanMessage,
)

from langchain_core.output_parsers import (
    PydanticOutputParser,
)

from langchain_core.exceptions import (
    OutputParserException,
)

from pydantic import ValidationError

from app.services.llm_service import llm

from app.schemas.session import (
    EditIntentResult,
)


# =====================================================
# 1. 大模型输出解析器
# =====================================================

intent_parser = PydanticOutputParser(
    pydantic_object=EditIntentResult
)


# =====================================================
# 2. 意图识别提示词
# =====================================================

INTENT_SYSTEM_PROMPT = """
你是TravelAI旅行方案修改意图识别助手。

你需要根据用户最新输入、当前旅行方案以及最近的对话，
提取用户希望执行的修改操作。

严格输出指定JSON。

支持以下操作：

1. adjust_budget
修改旅行总预算。

例如：
预算增加500元
budget_delta为500。

预算减少300元
budget_delta为-300。

预算改为5000元
new_budget为5000。

必须区分预算增量和预算绝对值。
同一次预算调整中二者只能填写一个。

2. remove_attraction
减少指定日期的景点。

例如：
第二天减少一个景点
day为2，remove_count为1。

删除第二天的锦里古街
day为2，attraction_name为锦里古街。

3. change_start_time
修改指定日期的出发时间。

例如：
第三天上午10点出发
day为3，new_start_time为10:00。

4. show_plan
查看当前旅行方案、当前预算、当前行程。

5. clarify
用户要求不明确或当前系统暂不支持该操作时，
需要返回具体的追问内容。

规则：

1. 只提取最新一轮用户需要执行的操作。
2. 历史消息用于理解上下文，不能重复执行历史操作。
3. 不允许凭空增加用户没有要求的修改。
4. 一句话可以包含多个修改操作。
5. 未提供需要修改的日期时，不要自行猜测，
   可以根据明确的上下文补全。
6. 如果用户要求更换目的地、增加景点、
   修改出行人数等当前不支持的操作，
   返回clarify并说明支持范围。
7. 不要输出Markdown。
8. 只返回JSON。
"""


# =====================================================
# 3. 提取修改意图
# =====================================================

async def parse_edit_intent(
    message: str,
    plan: dict,
    history: list[dict],
) -> EditIntentResult:

    summary = {

        "destination": plan.get(
            "destination"
        ),

        "days": plan.get(
            "days"
        ),

        "budget": plan.get(
            "budget_summary",
            {},
        ).get("total_budget"),

        "daily_plans": [

            {

                "day": daily["day"],

                "attractions": [

                    activity.get("name")

                    for activity in daily[
                        "activities"
                    ]
                ],
            }

            for daily in plan["daily_plans"]
        ],
    }

    user_prompt = (

        "当前旅行方案摘要：\n"

        + json.dumps(
            summary,
            ensure_ascii=False,
        )

        + "\n\n最近对话：\n"

        + json.dumps(
            history[-6:],
            ensure_ascii=False,
        )

        + "\n\n最新用户输入：\n"

        + message

        + "\n\n输出结构：\n"

        + intent_parser.get_format_instructions()
    )

    messages = [

        SystemMessage(
            content=INTENT_SYSTEM_PROMPT
        ),

        HumanMessage(
            content=user_prompt
        ),
    ]

    intent_llm = llm.bind(
        temperature=0.1
    )

    for attempt in range(2):

        response = await intent_llm.ainvoke(
            messages
        )

        try:

            if not isinstance(
                response.content,
                str,
            ):

                raise ValueError(
                    "模型返回内容异常"
                )

            return intent_parser.parse(
                response.content
            )

        except (
            OutputParserException,
            ValidationError,
            ValueError,
        ):

            if attempt == 1:

                raise ValueError(
                    "无法解析修改需求，请明确日期和修改内容"
                )

            messages.append(
                HumanMessage(
                    content=(
                        "请重新提取最新用户需求，"
                        "严格按照指定JSON格式返回。"
                    )
                )
            )

    raise ValueError("意图解析失败")