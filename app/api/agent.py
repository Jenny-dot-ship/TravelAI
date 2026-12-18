import asyncio
import logging

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
)

from openai import APIError

from sqlalchemy.orm import Session

from app.db.database import get_db

from app.api.deps import get_current_user

from app.models.user import User

from app.schemas.agent import (
    AgentRequest,
    AgentResponse,
)

from app.agents.travel_agent import (
    run_travel_agent,
    TravelAgentError,
)

from app.tools.registry import get_tool_list


logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/api/agent",
    tags=["智能旅行Agent"],
)


# =====================================================
# 1. 查询已注册工具
# =====================================================

@router.get(
    "/tools",
    summary="获取Agent可用工具列表",
)
def list_tools(
    current_user: User = Depends(get_current_user),
):

    tools = get_tool_list()

    return {
        "user_id": current_user.id,
        "tool_count": len(tools),
        "tools": tools,
    }


# =====================================================
# 2. Agent智能问答
# =====================================================

@router.post(
    "/chat",
    response_model=AgentResponse,
    summary="Agent自主工具调用与智能问答",
)
async def agent_chat(
    request: AgentRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):

    user_id = current_user.id

    # 释放身份验证时使用的数据库连接
    db.close()

    try:

        # 限制整个Agent任务的执行时间
        result = await asyncio.wait_for(
            run_travel_agent(
                message=request.message,
                user_id=user_id,
            ),
            timeout=180,
        )

        return result

    except TimeoutError as exc:

        raise HTTPException(
            status_code=504,
            detail="Agent执行超时，请稍后重试",
        ) from exc

    except TravelAgentError as exc:

        raise HTTPException(
            status_code=502,
            detail=str(exc),
        ) from exc

    except APIError as exc:

        logger.error(
            "智谱模型调用失败，异常类型=%s",
            type(exc).__name__,
        )

        raise HTTPException(
            status_code=502,
            detail=(
                "大模型调用失败，请检查模型是否支持"
                "Function Calling，以及API配置和调用额度"
            ),
        ) from exc