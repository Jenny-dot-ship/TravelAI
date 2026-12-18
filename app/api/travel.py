import logging

from fastapi import APIRouter, HTTPException
from openai import APIError

from app.schemas.travel import (
    TravelParseRequest,
    TravelParseResponse,
)

from app.services.travel_parser import (
    TravelParseError,
    parse_travel_requirement,
)


logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/api/travel",
    tags=["旅行规划"],
)


@router.post(
    "/parse",
    response_model=TravelParseResponse,
    summary="解析自然语言旅行需求",
)
async def parse_travel(request: TravelParseRequest):

    try:
        result = await parse_travel_requirement(
            request.message
        )

        return result

    except TravelParseError as exc:

        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    except APIError as exc:

        logger.exception("旅行需求解析模型调用失败")

        raise HTTPException(
            status_code=502,
            detail="大模型调用失败，请检查网络及模型配置",
        ) from exc