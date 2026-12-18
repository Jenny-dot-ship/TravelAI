from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
)


# =====================================================
# 1. 语义检索请求
# =====================================================

class RAGSearchRequest(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )

    query: str = Field(
        min_length=1,
        max_length=2000,
        description="需要检索的自然语言问题",
    )

    city: str | None = Field(
        default=None,
        min_length=1,
        max_length=50,
        description="城市名称",
    )

    category: str | None = Field(
        default=None,
        min_length=1,
        max_length=50,
        description="知识库分类",
    )

    top_k: int = Field(
        default=5,
        ge=1,
        le=20,
        description="返回文本块数量",
    )

    score_threshold: float | None = Field(
        default=None,
        ge=-1,
        le=1,
        description="最低相似度分数",
    )


# =====================================================
# 2. 单条检索结果
# =====================================================

class RAGSearchItem(BaseModel):

    chunk_id: int

    document_id: int

    score: float

    city: str

    category: str

    filename: str

    page_number: int | None = None

    chunk_index: int

    content: str

    source: str


# =====================================================
# 3. 语义检索响应
# =====================================================

class RAGSearchResponse(BaseModel):

    query: str

    count: int

    results: list[RAGSearchItem]


# =====================================================
# 4. RAG问答响应
# =====================================================

class RAGAnswerResponse(BaseModel):

    question: str

    answer: str

    retrieval_count: int

    sources: list[RAGSearchItem]