from app.tools.amap_tools import (
    get_weather,
    search_attractions,
    search_restaurants,
    search_hotels,
    get_coordinates,
    plan_route,
)

from app.tools.rag_tools import (
    search_travel_knowledge,
)


# =====================================================
# 注册所有旅行工具
# =====================================================

TRAVEL_TOOLS = [

    # 高德地图工具
    get_weather,

    search_attractions,

    search_restaurants,

    search_hotels,

    get_coordinates,

    plan_route,

    # Day 7 RAG知识库工具
    search_travel_knowledge,
]


# =====================================================
# 工具名称映射
# =====================================================

TOOL_MAP = {
    tool.name: tool
    for tool in TRAVEL_TOOLS
}


# =====================================================
# 获取工具列表
# =====================================================

def get_tool_list() -> list[dict]:

    return [
        {
            "name": tool.name,
            "description": tool.description,
            "parameters": (
                tool.args_schema.model_json_schema()
            ),
        }

        for tool in TRAVEL_TOOLS
    ]