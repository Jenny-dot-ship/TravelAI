import logging

from fastapi import APIRouter, HTTPException
from openai import APIError

from app.schemas.chat import ChatRequest, ChatResponse
from app.services.llm_service import generate_travel_answer


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/chat",
    tags=["智能旅行助手"],
)


@router.post("", response_model=ChatResponse)
async def chat(request: ChatRequest):
    try:
        answer = await generate_travel_answer(
            request.message
        )

        return ChatResponse(answer=answer)

    except APIError as exc:
        logger.exception("大模型调用失败")

        raise HTTPException(
            status_code=502,
            detail="大模型服务调用失败，请检查模型配置及网络连接",
        ) from exc