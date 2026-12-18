from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage

from app.core.config import settings


llm = ChatOpenAI(
    model=settings.ZHIPU_MODEL,
    api_key=settings.ZHIPU_API_KEY,
    base_url=settings.ZHIPU_BASE_URL,
    temperature=0.5,
    timeout=60,
    max_retries=2,
)


SYSTEM_PROMPT = """
你是TravelAI，一名专业的智能旅行规划助手。

你需要根据用户提供的信息制定旅行计划。

重点考虑以下因素：
1. 旅行目的地
2. 旅行天数
3. 旅行人数
4. 旅行预算
5. 用户兴趣偏好
6. 每日行程强度
7. 景点之间的交通安排

如果关键旅行信息缺失，请主动询问用户。

生成旅行计划时，请包含：
- 每日行程
- 景点推荐
- 美食推荐
- 交通建议
- 住宿区域建议
- 预算估算

当前没有接入实时查询工具。
不得虚构实时天气、实际票价、酒店库存或营业状态。
费用需要明确标注为估算。
请使用中文回答。
"""


async def generate_travel_answer(message: str) -> str:
    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=message),
    ]

    response = await llm.ainvoke(messages)

    return response.content