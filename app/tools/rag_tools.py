import asyncio

from langchain_core.tools import tool

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
)

from app.rag.retriever import (
    retrieve_knowledge,
)


# =====================================================
# 1. 知识库工具参数
# =====================================================

class TravelKnowledgeInput(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )

    query: str = Field(
        min_length=1,
        max_length=1000,
        description="需要检索的旅行问题或攻略内容",
    )

    city: str = Field(
        min_length=1,
        max_length=50,
        description="用户明确提供的目的地城市",
    )

    top_k: int = Field(
        default=3,
        ge=1,
        le=5,
        description="返回的知识文本块数量",
    )


# =====================================================
# 2. 旅游知识库检索工具
# =====================================================

@tool(
    "search_travel_knowledge",
    args_schema=TravelKnowledgeInput,
)
async def search_travel_knowledge(
    query: str,
    city: str,
    top_k: int = 3,
) -> dict:
    """
    检索TravelAI内部旅游攻略知识库。

    当用户询问以下内容时使用：

    1. 带父母或老人旅行的建议。
    2. 亲子旅行注意事项。
    3. 旅游行程安排经验。
    4. 城市特色美食攻略。
    5. 住宿区域选择建议。
    6. 景点游玩建议。
    7. 旅行强度和休息安排。

    返回相关的原始攻略文本和参考来源。

    实时天气、具体餐厅、真实酒店和交通距离，
    应使用对应的高德地图工具。
    """

    results = await asyncio.to_thread(

        retrieve_knowledge,

        query=query,

        city=city,

        top_k=top_k,
    )

    return {
        "city": city,

        "query": query,

        "count": len(results),

        "results": results,
    }