import asyncio

from copy import deepcopy

from pathlib import Path

from tempfile import TemporaryDirectory

from typing_extensions import TypedDict

from langgraph.graph import (
    StateGraph,
    START,
    END,
)

from langgraph.checkpoint.sqlite.aio import (
    AsyncSqliteSaver,
)

from app.services.plan_editor import (
    adjust_budget,
    remove_attraction,
    change_start_time,
)


class DemoState(TypedDict, total=False):

    budget: int

    delta: int


def update_budget(
    state: DemoState,
) -> dict:

    return {

        "budget": (
            state.get("budget", 0)
            + state.get("delta", 0)
        )
    }


def build_graph(checkpointer):

    graph = StateGraph(DemoState)

    graph.add_node(
        "update_budget",
        update_budget,
    )

    graph.add_edge(
        START,
        "update_budget",
    )

    graph.add_edge(
        "update_budget",
        END,
    )

    return graph.compile(
        checkpointer=checkpointer
    )


def test_budget():

    plan = {

        "budget_summary": {
            "total_budget": 4000,
        }
    }

    requirements = {}

    action = {

        "budget_delta": 500,
    }

    result = adjust_budget(

        plan,

        requirements,

        action,
    )

    print(result)

    assert plan[
        "budget_summary"
    ]["total_budget"] == 4500

    assert requirements["budget"] == 4500

    print("测试1：预算修改通过")


def test_remove():

    plan = {

        "daily_plans": [

            {

                "day": 1,

                "activities": [
                    {"name": "景点A"},
                    {"name": "景点B"},
                ],
            },

            {

                "day": 2,

                "activities": [
                    {"name": "景点C"},
                    {"name": "景点D"},
                ],
            },
        ]
    }

    original_day1 = deepcopy(
        plan["daily_plans"][0]
    )

    remove_attraction(

        plan,

        {
            "day": 2,
            "remove_count": 1,
        },
    )

    assert len(
        plan["daily_plans"][1]["activities"]
    ) == 1

    assert plan["daily_plans"][0] == original_day1

    print("测试2：局部删除景点通过")


def test_time():

    plan = {

        "daily_plans": [

            {

                "day": 1,

                "activities": [

                    {
                        "name": "景点A",
                        "start_time": "09:00",
                    }
                ],
            }
        ]
    }

    change_start_time(

        plan,

        {
            "day": 1,
            "new_start_time": "10:00",
        },
    )

    assert plan[
        "daily_plans"
    ][0]["custom_start_time"] == "10:00"

    print("测试3：时间修改通过")


async def test_checkpoint():

    with TemporaryDirectory() as directory:

        path = str(
            Path(directory) / "test.sqlite"
        )

        config_a = {

            "configurable": {

                "thread_id": "session_A"
            }
        }

        config_b = {

            "configurable": {

                "thread_id": "session_B"
            }
        }

        # 第一次打开数据库
        async with AsyncSqliteSaver.from_conn_string(
            path
        ) as saver:

            graph = build_graph(saver)

            result = await graph.ainvoke(

                {
                    "budget": 4000,
                    "delta": 500,
                },

                config=config_a,
            )

            assert result["budget"] == 4500

            await graph.ainvoke(

                {
                    "budget": 2000,
                    "delta": 0,
                },

                config=config_b,
            )

        # 重新打开数据库，验证历史状态恢复
        async with AsyncSqliteSaver.from_conn_string(
            path
        ) as saver:

            graph = build_graph(saver)

            result = await graph.ainvoke(

                {
                    "delta": 300
                },

                config=config_a,
            )

            assert result["budget"] == 4800

            snapshot_b = await graph.aget_state(
                config_b
            )

            assert snapshot_b.values["budget"] == 2000

    print("测试4：Checkpoint持久化恢复通过")

    print("测试5：不同thread_id会话隔离通过")


def main():

    print("=" * 60)

    print("TravelAI Day 10 独立测试")

    print("=" * 60)

    test_budget()

    test_remove()

    test_time()

    asyncio.run(
        test_checkpoint()
    )

    print("=" * 60)

    print("Day 10 独立测试全部通过！")

    print("=" * 60)


if __name__ == "__main__":

    main()