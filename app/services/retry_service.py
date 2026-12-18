import asyncio
import logging
import random

from collections.abc import Awaitable, Callable

from typing import TypeVar

import httpx

from app.core.config import settings


logger = logging.getLogger(__name__)


T = TypeVar("T")


RETRYABLE_STATUS_CODES = {

    429,

    500,

    502,

    503,

    504,
}


class RetryableAPIError(Exception):
    pass


def is_retryable_error(
    exc: Exception,
) -> bool:

    if isinstance(

        exc,

        (
            httpx.TimeoutException,
            httpx.NetworkError,
            httpx.RemoteProtocolError,
            RetryableAPIError,
        ),
    ):

        return True

    if isinstance(
        exc,
        httpx.HTTPStatusError,
    ):

        return (
            exc.response.status_code
            in RETRYABLE_STATUS_CODES
        )

    return False


async def retry_async(

    operation: Callable[[], Awaitable[T]],

    operation_name: str = "external_api",

    max_attempts: int | None = None,

    base_delay: float | None = None,

) -> T:

    if max_attempts is None:

        max_attempts = (
            settings.API_MAX_ATTEMPTS
        )

    if base_delay is None:

        base_delay = (
            settings.API_RETRY_BASE_DELAY
        )

    if max_attempts < 1:

        raise ValueError(
            "max_attempts必须大于0"
        )

    for attempt in range(
        1,
        max_attempts + 1,
    ):

        try:

            return await operation()

        except Exception as exc:

            if not is_retryable_error(exc):

                raise

            if attempt >= max_attempts:

                raise

            delay = (
                base_delay
                * 2 ** (attempt - 1)
            )

            delay += random.uniform(
                0,
                0.2,
            )

            if isinstance(
                exc,
                httpx.HTTPStatusError,
            ):

                retry_after = (
                    exc.response.headers.get(
                        "Retry-After"
                    )
                )

                if (
                    retry_after
                    and retry_after.isdigit()
                ):

                    seconds = int(retry_after)

                    if seconds > 30:

                        raise

                    delay = max(
                        delay,
                        seconds,
                    )

            logger.warning(

                "%s 第%d次请求失败，"
                "将在%.2f秒后重试，异常类型：%s",

                operation_name,

                attempt,

                delay,

                type(exc).__name__,
            )

            await asyncio.sleep(delay)

    raise RuntimeError(
        "重试流程异常结束"
    )