import csv
import json

from pathlib import Path


METRIC_NAMES = {
    "total_cases": "测试用例总数",

    "passed_cases": "通过用例数量",

    "failed_cases": "失败用例数量",

    "overall_pass_rate": "整体通过率（%）",

    "http_success_rate": "HTTP请求成功率（%）",

    "parse_field_accuracy": "需求解析字段准确率（%）",

    "parse_field_count": "需求解析字段总数",

    "tool_selection_rate": "工具选择满足率（%）",

    "tool_execution_rate": "工具执行成功率（%）",

    "tool_call_count": "工具调用总次数",

    "planner_status_match_rate": "规划状态匹配率（%）",

    "normal_plan_completion_rate": "正常规划完成率（%）",

    "budget_pass_rate": "预算约束通过率（%）",

    "time_pass_rate": "时间约束通过率（%）",

    "daily_count_pass_rate": "每日景点数量满足率（%）",

    "cost_calculation_pass_rate": "费用计算通过率（%）",

    "average_retry_count": "平均重新规划次数",

    "average_duration_ms": "平均耗时（ms）",

    "p95_duration_ms": "P95耗时（ms）",

    "planner_average_duration_ms": "规划平均耗时（ms）",

    "planner_p95_duration_ms": "规划P95耗时（ms）"
}


def save_reports(
    results: list,
    summary: dict,
    output_dir: Path
):
    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    result_path = output_dir / "results.json"

    result_path.write_text(
        json.dumps(
            results,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

    summary_path = output_dir / "summary.json"

    summary_path.write_text(
        json.dumps(
            summary,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

    csv_path = output_dir / "results.csv"

    with csv_path.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:
        writer = csv.writer(file)

        writer.writerow([
            "测试编号",
            "测试类型",
            "测试类别",
            "是否通过",
            "HTTP状态码",
            "耗时ms",
            "实际状态",
            "重新规划次数",
            "错误信息",
            "质量检查错误",
            "质量检查警告"
        ])

        for item in results:
            metrics = item["metrics"]

            quality = metrics.get("quality", {})

            writer.writerow([
                item["id"],

                item["type"],

                item["category"],

                metrics.get("passed", False),

                item.get("http_status"),

                item["duration_ms"],

                metrics.get("actual_status", ""),

                metrics.get("retry_count", ""),

                item.get("error", ""),

                "；".join(
                    quality.get("errors", [])
                ),

                "；".join(
                    quality.get("warnings", [])
                )
            ])

    lines = [
        "# TravelAI Agent 自动化评测报告",
        "",
        "## 一、整体指标",
        "",
        "| 评测指标 | 实际结果 |",
        "|---|---:|"
    ]

    for key, value in summary.items():
        label = METRIC_NAMES.get(key, key)

        display = (
            "暂无有效样本"
            if value is None
            else str(value)
        )

        lines.append(
            f"| {label} | {display} |"
        )

    lines.extend([
        "",
        "## 二、测试用例执行情况",
        "",
        "| 编号 | 类别 | 结果 | 耗时（秒） |",
        "|---|---|---|---:|"
    ])

    for item in results:
        passed = item["metrics"].get(
            "passed", False
        )

        status = "通过" if passed else "失败"

        duration = item["duration_ms"] / 1000

        lines.append(
            f"| {item['id']} "
            f"| {item['category']} "
            f"| {status} "
            f"| {duration:.2f} |"
        )

    lines.extend([
        "",
        "## 三、失败用例分析",
        ""
    ])

    failed_results = [
        item
        for item in results
        if not item["metrics"].get("passed")
    ]

    if not failed_results:
        lines.append("全部测试用例通过。")

    for item in failed_results:
        metrics = item["metrics"]

        lines.append(
            f"### {item['id']} {item['category']}"
        )

        lines.append("")

        if item.get("error"):
            lines.append(
                f"- 请求错误：{item['error']}"
            )

        for field in metrics.get(
            "field_results", []
        ):
            if not field["correct"]:
                lines.append(
                    f"- 字段 {field['field']} "
                    f"预期为 {field['expected']}，"
                    f"实际为 {field['actual']}"
                )

        for tool in metrics.get(
            "missing_tools", []
        ):
            lines.append(
                f"- 缺少工具调用：{tool}"
            )

        if "actual_status" in metrics:
            lines.append(
                f"- 预期状态："
                f"{metrics['expected_status']}"
            )

            lines.append(
                f"- 实际状态："
                f"{metrics['actual_status']}"
            )

        quality = metrics.get("quality", {})

        for error in quality.get("errors", []):
            lines.append(f"- {error}")

        for warning in quality.get(
            "warnings", []
        ):
            lines.append(
                f"- 警告：{warning}"
            )

        lines.append("")

    markdown_path = output_dir / "report.md"

    markdown_path.write_text(
        "\n".join(lines),

        encoding="utf-8"
    )

    return {
        "results": str(result_path),
        "summary": str(summary_path),
        "csv": str(csv_path),
        "markdown": str(markdown_path)
    }