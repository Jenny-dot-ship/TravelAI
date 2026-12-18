import json
import time

from getpass import getpass

import httpx


BASE_URL = "http://127.0.0.1:8001"


# =====================================================
# 1. 用户登录
# =====================================================

def login(
    client: httpx.Client,
) -> str:

    username = input(
        "请输入用户名："
    ).strip()

    password = getpass(
        "请输入密码："
    )

    response = client.post(

        "/api/auth/login",

        data={

            "username": username,

            "password": password,
        },
    )

    if response.status_code != 200:

        raise RuntimeError(
            f"登录失败：{response.status_code}"
        )

    token = response.json()[
        "access_token"
    ]

    print("\n登录成功！")

    return token


# =====================================================
# 2. SSE流式请求
# =====================================================

def run_stream(
    client: httpx.Client,
    token: str,
    message: str,
):

    start_time = time.perf_counter()

    headers = {

        "Authorization": f"Bearer {token}",

        "Accept": "text/event-stream",
    }

    print("\n" + "=" * 70)

    print("开始进行SSE流式旅行规划")

    print("=" * 70)

    event_name = ""

    received_done = False

    final_result = None

    with client.stream(

        "POST",

        "/api/planner/stream",

        json={
            "message": message
        },

        headers=headers,

    ) as response:

        if response.status_code != 200:

            error_body = response.read().decode(
                "utf-8",
                errors="replace",
            )

            raise RuntimeError(

                f"请求失败：{response.status_code}\n"

                f"{error_body}"
            )

        for line in response.iter_lines():

            if line.startswith("event:"):

                event_name = line[
                    len("event:"):
                ].strip()

                continue

            if not line.startswith("data:"):

                continue

            data = json.loads(

                line[len("data:"):].strip()
            )

            elapsed = (
                time.perf_counter()
                - start_time
            )

            prefix = f"[{elapsed:7.2f}s]"

            if event_name == "start":

                print(
                    prefix,
                    data["message"],
                    flush=True,
                )

                print(
                    "请求编号：",
                    data["request_id"],
                    flush=True,
                )

            elif event_name == "progress":

                print(
                    prefix,
                    data["message"],
                    flush=True,
                )

            elif event_name == "node_completed":

                print(

                    prefix,

                    f"节点{data['step']}："
                    f"{data['node_name']}",

                    f"状态：{data['status']}",

                    f"耗时：{data['duration_ms']}ms",

                    flush=True,
                )

                print(

                    f"           {data['detail']}",

                    flush=True,
                )

            elif event_name == "result":

                final_result = data["data"]

                print("\n" + "=" * 70)

                print("旅行规划结果")

                print("=" * 70)

                print(
                    "状态：",
                    final_result["status"],
                )

                print(
                    "方案ID：",
                    final_result.get(
                        "plan_id"
                    ),
                )

                print(
                    "重新规划次数：",
                    final_result.get(
                        "retry_count"
                    ),
                )

                if final_result.get("plan"):

                    plan = final_result["plan"]

                    print(
                        "标题：",
                        plan.get("title"),
                    )

                    print(
                        "目的地：",
                        plan.get("destination"),
                    )

                    print(
                        "旅行天数：",
                        plan.get("days"),
                    )

                    print("\n预算统计：")

                    print(
                        json.dumps(

                            plan.get(
                                "budget_summary",
                                {},
                            ),

                            ensure_ascii=False,

                            indent=2,
                        )
                    )

                    print("\n每日行程：")

                    for daily in plan[
                        "daily_plans"
                    ]:

                        print(

                            f"\n第{daily['day']}天："

                            f"{daily['theme']}"
                        )

                        for activity in daily[
                            "activities"
                        ]:

                            print(

                                f"  {activity['start_time']}"

                                f" - {activity['end_time']}"

                                f"  {activity['name']}"
                            )

                if final_result.get(
                    "follow_up_questions"
                ):

                    print(
                        "需要补充的信息："
                    )

                    for question in final_result[
                        "follow_up_questions"
                    ]:

                        print(
                            "-",
                            question,
                        )

                if final_result.get("warnings"):

                    print("\n提示信息：")

                    for warning in final_result[
                        "warnings"
                    ]:

                        print(
                            "-",
                            warning,
                        )

            elif event_name == "error":

                print(
                    prefix,
                    "执行失败：",
                    data,
                    flush=True,
                )

            elif event_name == "done":

                received_done = True

                print("\n" + "=" * 70)

                print("SSE事件流结束")

                print(
                    "最终状态：",
                    data["status"],
                )

                print(
                    f"总耗时：{elapsed:.2f}秒"
                )

                print("=" * 70)

    if not received_done:

        raise RuntimeError(
            "事件流提前中断，未收到done事件"
        )

    if final_result is None:

        raise RuntimeError(
            "未收到旅行方案结果，请检查后端日志"
        )


# =====================================================
# 3. 主程序
# =====================================================

def main():

    with httpx.Client(

        base_url=BASE_URL,

        timeout=httpx.Timeout(
            600,
            connect=10,
        ),

        trust_env=False,

    ) as client:

        token = login(client)

        message = input(
            "\n请输入旅行需求："
        ).strip()

        if not message:

            raise ValueError(
                "旅行需求不能为空"
            )

        run_stream(

            client=client,

            token=token,

            message=message,
        )


if __name__ == "__main__":

    main()