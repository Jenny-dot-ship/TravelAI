from pathlib import Path

import pymupdf

from docx import Document


# =====================================================
# 1. 数据目录
# =====================================================

BASE_DIR = (
    Path(__file__).resolve().parent
    / "data"
    / "travel_knowledge"
)


# =====================================================
# 2. 城市测试资料
# =====================================================

CITY_DATA = {

    "成都": {

        "attractions": [
            "成都大熊猫繁育研究基地",
            "武侯祠博物馆",
            "锦里古街",
            "宽窄巷子",
            "杜甫草堂",
            "人民公园",
        ],

        "food": [
            "四川火锅",
            "担担面",
            "钟水饺",
            "龙抄手",
            "串串香",
        ],

        "areas": [
            "春熙路",
            "天府广场",
            "宽窄巷子周边",
        ],

        "feature": "川蜀文化、休闲生活和特色美食",
    },

    "北京": {

        "attractions": [
            "故宫博物院",
            "颐和园",
            "天坛公园",
            "北海公园",
            "中国国家博物馆",
            "八达岭长城",
        ],

        "food": [
            "北京烤鸭",
            "炸酱面",
            "涮羊肉",
            "豌豆黄",
            "驴打滚",
        ],

        "areas": [
            "王府井",
            "前门",
            "东直门",
        ],

        "feature": "历史建筑、皇家园林和传统文化",
    },

    "杭州": {

        "attractions": [
            "西湖",
            "灵隐寺",
            "西溪国家湿地公园",
            "雷峰塔",
            "苏堤",
            "花港观鱼",
        ],

        "food": [
            "东坡肉",
            "龙井虾仁",
            "片儿川",
            "西湖醋鱼",
            "定胜糕",
        ],

        "areas": [
            "湖滨",
            "武林广场",
            "西湖周边",
        ],

        "feature": "湖泊风景、江南园林和休闲旅行",
    },
}


# =====================================================
# 3. 生成景点攻略TXT
# =====================================================

def create_attractions(
    city: str,
    data: dict,
    city_dir: Path,
):

    file_path = city_dir / f"{city}景点攻略.txt"

    if file_path.exists():
        return

    paragraphs = [

        f"{city}旅游景点攻略",

        f"{city}的旅行特色包括{data['feature']}。",

        "本文件为TravelAI知识库测试资料，"
        "用于验证文档解析、文本切分及语义检索。",
    ]

    for index, attraction in enumerate(
        data["attractions"],
        start=1,
    ):

        paragraphs.append(
            f"景点{index}：{attraction}\n"
            f"{attraction}是{city}旅行时可以考虑的候选地点。"
            "安排该景点时应结合游客兴趣、住宿位置、"
            "实际交通距离以及当天的天气情况。"
            "喜欢摄影的游客可以根据光照和人流安排游览时间。"
            "携带老人或儿童时，应提前确认步行距离、"
            "休息条件以及无障碍设施。"
            "开放时间、预约条件和门票价格应以出行前"
            "官方公布的信息为准。"
        )

    paragraphs.append(
        "行程安排建议\n"
        "可以优先选择地理位置接近的景点组合，"
        "减少跨区域往返。对于轻松型旅行，"
        "建议每天安排两到三个主要游览项目，"
        "并在午餐之后留出适当的休息时间。"
    )

    file_path.write_text(
        "\n\n".join(paragraphs),
        encoding="utf-8",
    )


# =====================================================
# 4. 生成美食攻略Markdown
# =====================================================

def create_food(
    city: str,
    data: dict,
    city_dir: Path,
):

    file_path = city_dir / f"{city}美食攻略.md"

    if file_path.exists():
        return

    paragraphs = [
        f"# {city}美食攻略",
        "本文件为TravelAI知识库测试资料。",
    ]

    for food in data["food"]:

        paragraphs.append(
            f"## {food}\n"
            f"{food}可以作为{city}旅行中的特色美食候选。"
            "选择餐厅时，可以结合当天的游览区域、"
            "预算、排队情况以及个人饮食偏好。"
            "具体餐厅地址、营业状态和消费水平，"
            "需要结合地图搜索结果进一步确认。"
        )

    paragraphs.append(
        "## 饮食注意事项\n"
        "对于不能吃辣的游客，应提前向餐厅说明口味要求。"
        "携带老年人或儿童时，可以优先选择口味清淡、"
        "就餐环境舒适且交通便利的餐厅。"
        "有食物过敏情况时，应提前向商家确认食材。"
    )

    file_path.write_text(
        "\n\n".join(paragraphs),
        encoding="utf-8",
    )


# =====================================================
# 5. 生成住宿攻略Word
# =====================================================

def create_hotels(
    city: str,
    data: dict,
    city_dir: Path,
):

    file_path = city_dir / f"{city}住宿攻略.docx"

    if file_path.exists():
        return

    document = Document()

    document.add_heading(
        f"{city}住宿攻略",
        level=1,
    )

    document.add_paragraph(
        "本文件为TravelAI知识库测试资料。"
    )

    for area in data["areas"]:

        document.add_heading(
            area,
            level=2,
        )

        document.add_paragraph(
            f"前往{city}旅行时，可以将{area}"
            "作为住宿区域的候选之一。"
            "筛选酒店时应综合考虑到计划游览景点的距离、"
            "公共交通便利程度、房间条件和住宿预算。"
            "具体酒店价格需要根据入住日期及实际房态查询。"
        )

    document.add_heading(
        "住宿选择建议",
        level=2,
    )

    document.add_paragraph(
        "亲子旅行可以重点考虑家庭房和儿童设施。"
        "携带老年人时，可以重点考虑电梯、"
        "房间隔音、交通便利程度以及周边餐饮条件。"
        "预算有限时，可以适当扩大住宿搜索范围，"
        "同时核算每天额外产生的交通时间和费用。"
    )

    document.save(file_path)


# =====================================================
# 6. 生成老人旅行攻略PDF
# =====================================================

def create_elderly(
    city: str,
    data: dict,
    city_dir: Path,
):

    file_path = city_dir / f"{city}老人旅行攻略.pdf"

    if file_path.exists():
        return

    paragraphs = [

        f"{city}老人旅行攻略",

        "本文件为TravelAI知识库测试资料。",

        "第一部分：行程强度",

        "携带老人旅行时，建议采用轻松的旅行节奏。"
        "每天安排一至两个主要景点，并预留休息时间。"
        "避免连续安排大量步行和需要频繁上下台阶的项目。",

        "第二部分：交通安排",

        "当景点之间距离较远时，可以考虑出租车、"
        "网约车或其他适合同行人员的交通方式。"
        "选择路线时，需要同时考虑步行距离、"
        "换乘次数和实际交通时间。",

        "第三部分：景点筛选",

        f"{city}的候选景点包括"
        f"{'、'.join(data['attractions'][:4])}。"
        "具体选择需要结合老人实际活动能力、"
        "景区地形和休息设施进行判断。",

        "第四部分：住宿与饮食",

        "住宿可以优先考虑交通便利、配备电梯、"
        "周边有餐饮设施的酒店。"
        "餐饮安排应充分尊重老人日常饮食习惯。",

        "第五部分：天气与行程调整",

        "出行前应查询近期天气。"
        "遇到降雨或其他不适宜户外游览的天气时，"
        "可以考虑博物馆等室内活动，"
        "并根据实际情况缩短户外游览时间。",
    ]

    pdf = pymupdf.open()

    try:

        page = pdf.new_page(
            width=595,
            height=842,
        )

        text = "\n\n".join(paragraphs)

        remaining = page.insert_textbox(
            pymupdf.Rect(45, 45, 550, 800),
            text,
            fontname="china-s",
            fontsize=12,
            lineheight=1.4,
        )

        if remaining < 0:

            raise ValueError(
                f"{city}测试PDF文字超出页面"
            )

        pdf.save(file_path)

    finally:
        pdf.close()


# =====================================================
# 7. 主程序
# =====================================================

def main():

    BASE_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    for city, data in CITY_DATA.items():

        city_dir = BASE_DIR / city

        city_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        create_attractions(
            city,
            data,
            city_dir,
        )

        create_food(
            city,
            data,
            city_dir,
        )

        create_hotels(
            city,
            data,
            city_dir,
        )

        create_elderly(
            city,
            data,
            city_dir,
        )

        print(f"{city}测试资料准备完成")

    files = [
        path
        for path in BASE_DIR.rglob("*")
        if path.is_file()
    ]

    print("\n知识库资料准备完成")

    print(f"当前文件数量：{len(files)}")

    print(f"存储位置：{BASE_DIR}")


if __name__ == "__main__":

    main()