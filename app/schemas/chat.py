from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(
        min_length=1,
        max_length=3000,
        description="用户的旅行需求",
    )


class ChatResponse(BaseModel):
    answer: str