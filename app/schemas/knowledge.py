from datetime import datetime

from pydantic import BaseModel, ConfigDict


class KnowledgeDocumentResponse(BaseModel):

    id: int

    filename: str

    city: str

    category: str

    source: str

    chunks_count: int

    created_at: datetime

    model_config = ConfigDict(
        from_attributes=True
    )


class KnowledgeChunkResponse(BaseModel):

    id: int

    document_id: int

    chunk_index: int

    page_number: int | None

    content: str

    content_length: int

    metadata_json: dict

    model_config = ConfigDict(
        from_attributes=True
    )


class KnowledgeStatsResponse(BaseModel):

    document_count: int

    chunk_count: int

    city_count: int

    total_characters: int