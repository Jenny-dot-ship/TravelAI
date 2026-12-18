import re


# =====================================================
# 1. 依赖城市信息的工具
# =====================================================

CITY_REQUIRED_TOOLS = {
    "get_weather",
    "search_attractions",
    "search_restaurants",
    "search_hotels",
    "search_travel_knowledge",
}


# =====================================================
# 2. 位置相关关键词
# =====================================================

LOCATION_KEYWORDS = [
    "天气",
    "气温",
    "温度",
    "湿度",
    "景点",
    "附近",
    "周边",
    "酒店",
    "餐厅",
    "美食",
    "火锅店",
    "住宿",
]


# =====================================================
# 3. 文本标准化
# =====================================================

def normalize_text(text: str) -> str:

    return re.sub(
        r"[\s，。！？、,.!?]",
        "",
        text,
    ).lower()


# =====================================================
# 4. 检查城市是否来自原始用户输入
# =====================================================

def city_is_supported(
    message: str,
    city: str,
) -> bool:

    if not isinstance(city, str):
        return False

    normalized_message = normalize_text(message)

    normalized_city = normalize_text(city)

    # 将成都市统一处理为成都
    normalized_city = normalized_city.removesuffix("市")

    if len(normalized_city) < 2:
        return False

    invalid_cities = {
        "附近",
        "本地",
        "当地",
        "这里",
        "当前城市",
        "所在城市",
        "当前位置",
        "未知",
        "默认城市",
        "null",
        "none",
    }

    if normalized_city in invalid_cities:
        return False

    return normalized_city in normalized_message


# =====================================================
# 5. 检查明显缺少位置的用户输入
# =====================================================

def needs_location_clarification(
    message: str,
) -> bool:

    text = normalize_text(message)

    if not any(
        keyword in text
        for keyword in LOCATION_KEYWORDS
    ):
        return False

    # 检查常见无地点查询句式
    phrases = [
        "帮我",
        "请你",
        "麻烦",
        "请",
        "给我",
        "我想",
        "知道",
        "查询",
        "查一下",
        "查查",
        "看看",
        "搜索",
        "推荐",
        "介绍",
        "几个",
        "一些",
        "几家",
        "一下",
        "一个",
        "今天",
        "明天",
        "后天",
        "现在",
        "近期",
        "未来",
        "附近",
        "周边",
        "这里",
        "本地",
        "当前",
        "所在城市",
        "当前位置",
        "天气",
        "气温",
        "温度",
        "湿度",
        "旅游",
        "景点",
        "酒店",
        "餐厅",
        "美食",
        "火锅店",
        "住宿",
        "怎么样",
        "如何",
        "有什么",
        "适合",
        "游玩",
        "顺便",
        "然后",
        "还有",
        "以及",
        "再",
        "并",
        "和",
        "的",
        "吗",
        "呢",
        "吧",
    ]

    remaining = text

    for phrase in sorted(
        phrases,
        key=len,
        reverse=True,
    ):
        remaining = remaining.replace(phrase, "")

    remaining = re.sub(
        r"\d+[个家天]?",
        "",
        remaining,
    )

    return not remaining


# =====================================================
# 6. 工具调用参数检查
# =====================================================

def validate_tool_location(
    message: str,
    tool_name: str,
    tool_args: dict,
) -> str | None:

    if tool_name in CITY_REQUIRED_TOOLS:

        city = tool_args.get("city")

        if not city_is_supported(message, city):

            return (
                "请问您想查询哪个城市？"
                "如果需要推荐附近的景点、餐厅或酒店，"
                "也请提供您所在的区域或附近的地标。"
            )

    if tool_name == "get_coordinates":

        address = tool_args.get("address")

        city = tool_args.get("city")

        if city and not city_is_supported(
            message,
            city,
        ):

            return "请提供您要查询的地点所在城市。"

        if not isinstance(address, str) or not address.strip():

            return "请提供具体的地点名称或地址。"

        normalized_address = normalize_text(address)

        if city:
            normalized_address = normalized_address.removeprefix(
                normalize_text(city)
            )

        normalized_address = normalized_address.removeprefix("市")

        if (
            not normalized_address
            or normalized_address not in normalize_text(message)
        ):

            return "请提供准确的地点名称及所在城市。"

    return None