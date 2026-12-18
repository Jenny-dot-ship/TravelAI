import argparse
import getpass
import json
import time

from datetime import datetime
from pathlib import Path

import httpx

from evaluation.metrics import (
    evaluate_case,
    summarize
)

from evaluation.report import (
    save_reports,
    METRIC_NAMES
)


ROOT = Path(__file__).resolve().parent

DATASET_PATH = (
    ROOT / "datasets" / "travel_cases.json"
)

REPORT_ROOT = ROOT / "reports"


ENDPOINTS = {
    "parse": "/api/travel/parse",

    "agent": "/api/agent/chat",

    "planner": "/api/planner/generate"
}


def login(client: httpx.Client):
    username = input(
        "请输入用户名："
    ).strip()

    password = getpass.getpass(
        "请输入密码："
    )

    response = client.post(
        "/api/auth/login",

        data={
            "username": username,
            "password": password
        }
    )

    response.raise_for_status()

    token = response.json()["access_token"]

    client.headers.update({
        "Authorization": f"Bearer {token}"
    })

    print("\n登录成功！\n")


def load_cases(case_type, case_id):
    cases = json.loads(
        DATASET_PATH.read_text(
            encoding="utf-8"
        )
    )

    if case_type != "all":
        cases = [
            case
            for case in cases
            if case["type"] == case_type
        ]

    if case_id:
        ids = {
            item.strip()
            for item in case_id.split(",")
        }

        cases = [
            case
            for case in cases
            if case["id"] in ids
        ]

    if not cases:
        raise ValueError(
            "没有匹配的测试用例"
        )

    return cases


def run_case(client, case):
    endpoint = ENDPOINTS[case["type"]]

    result = {
        "id": case["id"],

        "type": case["type"],

        "category": case["category"],

        "message": case["message"],

        "expected": case["expected"],

        "http_success": False,

        "http_status": None,

        "response": None,

        "error": None,

        "metrics": {
            "passed": False
        }
    }

    start = time.perf_counter()

    try:
        response = client.post(
            endpoint,

            json={
                "message": case["message"]
            }
        )

        result["http_status"] = (
            response.status_code
        )

        result["http_success"] = (
            response.is_success
        )

        response.raise_for_status()

        data = response.json()

        result["response"] = data

        result["metrics"] = evaluate_case(
            case,
            data
        )

    except httpx.HTTPStatusError as exc:
        result["error"] = (
            f"HTTP {exc.response.status_code}："
            f"{exc.response.text[:500]}"
        )

    except httpx.TimeoutException:
        result["error"] = "请求超时"

    except httpx.RequestError as exc:
        result["error"] = (
            f"网络请求异常：{exc}"
        )

    except Exception as exc:
        result["error"] = (
            f"{type(exc).__name__}：{exc}"
        )

    finally:
        result["duration_ms"] = round(
            (time.perf_counter() - start) * 1000,
            2
        )

    return result


def main():
    parser = argparse.ArgumentParser(
        description="TravelAI Agent 自动化评测"
    )

    parser.add_argument(
        "--type",

        choices=[
            "all",
            "parse",
            "agent",
            "planner"
        ],

        default="all"
    )

    parser.add_argument(
        "--id",

        default=""
    )

    parser.add_argument(
        "--tag",

        default="baseline"
    )

    parser.add_argument(
        "--interval",

        type=float,

        default=2.0
    )

    args = parser.parse_args()

    if not args.tag.replace(
        "_", ""
    ).replace("-", "").isalnum():
        raise ValueError(
            "tag只能包含字母、数字、下划线和短横线"
        )

    if args.interval < 0:
        raise ValueError("interval不能为负数")

    cases = load_cases(
        args.type,

        args.id
    )

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S"
    )

    output_dir = (
        REPORT_ROOT /
        f"{args.tag}_{timestamp}"
    )

    output_dir.mkdir(
        parents=True,

        exist_ok=False
    )

    print("=" * 70)

    print("TravelAI 自动化评测系统")

    print("=" * 70)

    print(f"测试数量：{len(cases)}")

    print(f"评测标签：{args.tag}")

    print(f"报告目录：{output_dir}")

    results = []

    timeout = httpx.Timeout(
        600.0,

        connect=10.0
    )

    with httpx.Client(
        base_url="http://127.0.0.1:8001",

        timeout=timeout,

        trust_env=False
    ) as client:

        login(client)

        for index, case in enumerate(
            cases,
            start=1
        ):
            print("-" * 70)

            print(
                f"[{index}/{len(cases)}] "
                f"{case['id']} "
                f"{case['category']}"
            )

            print(
                f"请求接口："
                f"{ENDPOINTS[case['type']]}"
            )

            result = run_case(
                client,

                case
            )

            results.append(result)

            metrics = result["metrics"]

            status = (
                "通过"
                if metrics.get("passed")
                else "失败"
            )

            print(f"评测结果：{status}")

            print(
                f"执行耗时："
                f"{result['duration_ms'] / 1000:.2f}秒"
            )

            if result.get("error"):
                print(
                    f"错误：{result['error']}"
                )

            if case["type"] == "parse":
                print(
                    f"正确字段："
                    f"{metrics.get('correct_fields', 0)}"
                    f"/{len(case['expected'])}"
                )

            if case["type"] == "agent":
                print(
                    "实际工具：",
                    metrics.get("actual_tools", [])
                )

            if case["type"] == "planner":
                print(
                    "实际状态：",
                    metrics.get("actual_status")
                )

                print(
                    "重新规划次数：",
                    metrics.get("retry_count")
                )

                quality = metrics.get(
                    "quality", {}
                )

                for error in quality.get(
                    "errors", []
                ):
                    print(f"  [检查] {error}")

                for warning in quality.get(
                    "warnings", []
                ):
                    print(f"  [警告] {warning}")

            # 每完成一个用例保存一次
            # 防止程序中断后丢失全部结果
            summary = summarize(results)

            save_reports(
                results,

                summary,

                output_dir
            )

            if index < len(cases):
                time.sleep(args.interval)

    summary = summarize(results)

    paths = save_reports(
        results,

        summary,

        output_dir
    )

    print("\n" + "=" * 70)

    print("评测完成")

    print("=" * 70)

    for key, value in summary.items():
        label = METRIC_NAMES.get(key, key)

        display = (
            "暂无有效样本"
            if value is None
            else value
        )

        print(f"{label}：{display}")

    print("\n报告文件：")

    for path in paths.values():
        print(path)


if __name__ == "__main__":
    main()