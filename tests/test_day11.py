import asyncio
import json
import uuid

import httpx

from fastapi import HTTPException

from app.core.redis_client import (
    check_redis,
    close_redis,
    redis_client,
)

from app.services.cache_service import (
    cache_service,
)

from app.services.retry_service import (
    retry_async,
)

from app.services.rate_limit_service import (
    check_rate_limit,
)

from app.services.stream_service import (
    format_sse,
)


# =====================================================
# 1. Redis连接测试
# =====================================================

async def test_redis():

    result = await check_redis()

    assert result is True

    print("测试1：Redis连接通过")


# =====================================================
# 2. 缓存Key一致性测试
# =====================================================

def test_cache_key():

    key1 = cache_service.build_key(

        "test",

        {
            "city": "成都",
            "limit": 5,
        },
    )

    key2 = cache_service.build_key(

        "test",

        {
            "limit": 5,
            "city": "成都",
        },
    )

    assert key1 == key2

    print("测试2：缓存Key一致性通过")


# =====================================================
# 3. 缓存读写及TTL测试
# =====================================================

async def test_cache():

    key = cache_service.build_key(

        "test",

        {
            "id": uuid.uuid4().hex
        },
    )

    value = {

        "city": "成都",

        "weather": "测试天气",
    }

    success = await cache_service.set(

        key=key,

        value=value,

        ttl=2,
    )

    assert success is True

    print("测试3：缓存写入通过")

    result = await cache_service.get(
        key
    )

    assert result == value

    print("测试4：缓存读取通过")

    await asyncio.sleep(2.2)

    expired = await cache_service.get(
        key
    )

    assert expired is None

    print("测试5：缓存过期通过")


# =====================================================
# 4. 自动重试测试
# =====================================================

async def test_retry():

    attempts = 0

    async def mock_api():

        nonlocal attempts

        attempts += 1

        if attempts < 3:

            raise httpx.ConnectError(
                "模拟网络请求失败"
            )

        return {
            "success": True
        }

    result = await retry_async(

        operation=mock_api,

        operation_name="mock_api",

        max_attempts=3,

        base_delay=0.01,
    )

    assert result["success"] is True

    assert attempts == 3

    print("测试6：自动重试通过")


# =====================================================
# 5. 非临时错误不重试
# =====================================================

async def test_non_retry():

    attempts = 0

    async def mock_api():

        nonlocal attempts

        attempts += 1

        raise ValueError(
            "模拟非法参数"
        )

    try:

        await retry_async(

            operation=mock_api,

            max_attempts=3,

            base_delay=0.01,
        )

    except ValueError:

        pass

    else:

        raise AssertionError(
            "非法参数应直接抛出异常"
        )

    assert attempts == 1

    print("测试7：非临时错误处理通过")


# =====================================================
# 6. 用户限流测试
# =====================================================

async def test_rate_limit():

    namespace = (
        "test_" + uuid.uuid4().hex
    )

    try:

        for index in range(3):

            result = await check_rate_limit(

                user_id=999999,

                namespace=namespace,

                limit=3,

                window=60,
            )

            assert result["available"]

            assert result["remaining"] == (
                2 - index
            )

        try:

            await check_rate_limit(

                user_id=999999,

                namespace=namespace,

                limit=3,

                window=60,
            )

        except HTTPException as exc:

            assert exc.status_code == 429

            print("测试8：Redis接口限流通过")

        else:

            raise AssertionError(
                "第四次请求应被限流"
            )

    finally:

        await redis_client.delete(
            f"travelai:v1:rate_limit:"
            f"{namespace}:999999"
        )


# =====================================================
# 7. SSE格式测试
# =====================================================

def test_sse():

    event = format_sse(

        "progress",

        {
            "message": "正在生成旅行计划"
        },
    )

    assert event.startswith(
        "event: progress\n"
    )

    assert event.endswith("\n\n")

    data_line = event.splitlines()[1]

    payload = json.loads(
        data_line.removeprefix("data: ")
    )

    assert payload["message"] == (
        "正在生成旅行计划"
    )

    print("测试9：SSE格式通过")


# =====================================================
# 8. 主程序
# =====================================================

async def main():

    print("=" * 60)

    print("TravelAI Day 11 独立测试")

    print("=" * 60)

    try:

        await test_redis()

        test_cache_key()

        await test_cache()

        await test_retry()

        await test_non_retry()

        await test_rate_limit()

        test_sse()

        print("\n缓存统计信息：")

        print(
            await cache_service.get_stats()
        )

        print("\n" + "=" * 60)

        print("Day 11 独立测试全部通过！")

        print("=" * 60)

    finally:

        await close_redis()


if __name__ == "__main__":

    asyncio.run(main())