import hashlib
import json
import logging

from typing import Any

from redis.exceptions import RedisError

from app.core.redis_client import redis_client


logger = logging.getLogger(__name__)


class CacheService:

    def __init__(self):

        self.prefix = "travelai:v1"

        self.stats_key = (
            f"{self.prefix}:cache_stats"
        )

    # =================================================
    # 1. 生成统一缓存Key
    # =================================================

    def build_key(
        self,
        namespace: str,
        params: dict,
    ) -> str:

        serialized = json.dumps(

            params,

            sort_keys=True,

            ensure_ascii=False,

            separators=(",", ":"),
        )

        digest = hashlib.sha256(

            serialized.encode("utf-8")

        ).hexdigest()

        return (
            f"{self.prefix}:"
            f"{namespace}:"
            f"{digest}"
        )

    # =================================================
    # 2. 更新缓存统计
    # =================================================

    async def _increase(
        self,
        field: str,
    ):

        try:

            await redis_client.hincrby(

                self.stats_key,

                field,

                1,
            )

        except (RedisError, OSError):

            logger.warning(
                "缓存统计更新失败"
            )

    # =================================================
    # 3. 读取缓存
    # =================================================

    async def get(
        self,
        key: str,
    ) -> dict | None:

        try:

            value = await redis_client.get(
                key
            )

        except (RedisError, OSError):

            logger.warning(
                "Redis读取失败，降级为直接请求"
            )

            return None

        if value is None:

            await self._increase("misses")

            return None

        try:

            data = json.loads(value)

            if not isinstance(data, dict):

                raise ValueError(
                    "缓存数据格式异常"
                )

        except (ValueError, TypeError):

            await self._increase("misses")

            await self.delete(key)

            return None

        await self._increase("hits")

        return data

    # =================================================
    # 4. 写入缓存
    # =================================================

    async def set(
        self,
        key: str,
        value: dict[str, Any],
        ttl: int,
    ) -> bool:

        try:

            serialized = json.dumps(

                value,

                ensure_ascii=False,

                allow_nan=False,
            )

            await redis_client.set(

                key,

                serialized,

                ex=ttl,
            )

            await self._increase("writes")

            return True

        except (
            RedisError,
            OSError,
            ValueError,
            TypeError,
        ):

            logger.warning(
                "Redis写入失败"
            )

            return False

    # =================================================
    # 5. 删除单条缓存
    # =================================================

    async def delete(
        self,
        key: str,
    ) -> bool:

        try:

            await redis_client.delete(
                key
            )

            return True

        except (RedisError, OSError):

            return False

    # =================================================
    # 6. 获取缓存统计
    # =================================================

    async def get_stats(self) -> dict:

        try:

            stats = await redis_client.hgetall(
                self.stats_key
            )

            hits = int(
                stats.get("hits", 0)
            )

            misses = int(
                stats.get("misses", 0)
            )

            writes = int(
                stats.get("writes", 0)
            )

            total = hits + misses

            hit_rate = (

                round(hits / total * 100, 2)

                if total

                else 0.0
            )

            return {

                "available": True,

                "hits": hits,

                "misses": misses,

                "writes": writes,

                "total_requests": total,

                "hit_rate_percent": hit_rate,
            }

        except (RedisError, OSError):

            return {

                "available": False,

                "hits": None,

                "misses": None,

                "writes": None,

                "total_requests": None,

                "hit_rate_percent": None,
            }


cache_service = CacheService()