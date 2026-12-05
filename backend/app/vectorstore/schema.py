"""
Vector store payload schema definitions.
"""
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field
from uuid import UUID


class ChunkPayload(BaseModel):
    """Payload schema for document chunks in Qdrant."""
    # Identifiers
    chunk_id: str = Field(..., description="Unique chunk identifier")
    document_id: str = Field(..., description="Parent document identifier")

    # Content
    content: str = Field(..., description="Text content of chunk")
    content_markdown: Optional[str] = Field(None, description="Markdown representation")
    content_json: Optional[Dict[str, Any]] = Field(None, description="Structured data (tables, etc.)")

    # Modality
    modality: str = Field(..., description="Content modality: text, table, figure, chart, equation, image")

    # Location
    page_number: Optional[int] = Field(None, description="Page number in document")
    bbox: Optional[Dict[str, float]] = Field(None, description="Bounding box {x, y, width, height} normalized")

    # Caption (from VLM)
    caption: Optional[str] = Field(None, description="Generated caption for figures/tables")
    caption_model: Optional[str] = Field(None, description="Model used for caption generation")

    # Embedding info
    embedding_model: str = Field(..., description="Embedding model used")

    # Metadata
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")

    # Timestamps
    created_at: Optional[str] = Field(None, description="ISO format creation timestamp")


class SearchResult(BaseModel):
    """Search result with payload."""
    id: str
    score: float
    payload: ChunkPayload
    vector: Optional[List[float]] = None


# Modality constants
class Modality:
    TEXT = "text"
    TABLE = "table"
    FIGURE = "figure"
    CHART = "chart"
    EQUATION = "equation"
    IMAGE = "image"

    @classmethod
    def all(cls) -> List[str]:
        return [cls.TEXT, cls.TABLE, cls.FIGURE, cls.CHART, cls.EQUATION, cls.IMAGE]

    @classmethod
    def visual(cls) -> List[str]:
        return [cls.FIGURE, cls.CHART, cls.IMAGE]

    @classmethod
    def structured(cls) -> List[str]:
        return [cls.TABLE, cls.EQUATION]


# Payload field names for filtering
class PayloadField:
    CHUNK_ID = "chunk_id"
    DOCUMENT_ID = "document_id"
    MODALITY = "modality"
    PAGE_NUMBER = "page_number"
    EMBEDDING_MODEL = "embedding_model"
    CAPTION_MODEL = "caption_model"