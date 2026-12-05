"""
Pydantic schemas for API request/response validation.
"""
from typing import Optional, List, Literal, Any, Dict
from uuid import UUID
from datetime import datetime
from pydantic import BaseModel, Field, HttpUrl, field_validator


# ---------------------------------------------------------------------------
# Common Schemas
# ---------------------------------------------------------------------------

class ErrorResponse(BaseModel):
    """Standard error response."""
    detail: str
    error_code: Optional[str] = None
    request_id: Optional[str] = None


class SuccessResponse(BaseModel):
    """Standard success response."""
    success: bool = True
    message: str


# ---------------------------------------------------------------------------
# Upload Schemas
# ---------------------------------------------------------------------------

class UploadInitRequest(BaseModel):
    """Request to initialize multipart upload."""
    filename: str = Field(..., min_length=1, max_length=512)
    content_type: str = Field(..., pattern=r"^(application/pdf|application/vnd\.openxmlformats-officedocument\.wordprocessingml\.document|image/(jpeg|png|gif|webp|tiff))$")
    file_size: int = Field(..., gt=0, le=100 * 1024 * 1024)  # Max 100MB


class UploadInitResponse(BaseModel):
    """Response with presigned upload URLs."""
    document_id: UUID
    upload_id: str
    presigned_urls: List[str]
    expires_in: int = 3600


class UploadCompleteRequest(BaseModel):
    """Request to complete multipart upload."""
    upload_id: str
    parts: List[Dict[str, Any]]  # [{ETag, PartNumber}]


class DocumentResponse(BaseModel):
    """Document response model."""
    id: UUID
    filename: str
    original_filename: str
    content_type: str
    file_size: int
    status: str
    page_count: Optional[int] = None
    language: Optional[str] = None
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class DocumentListResponse(BaseModel):
    """Paginated document list response."""
    items: List[DocumentResponse]
    total: int
    skip: int
    limit: int


# ---------------------------------------------------------------------------
# Search Schemas
# ---------------------------------------------------------------------------

class SearchRequest(BaseModel):
    """Search request."""
    query: str = Field(..., min_length=1, max_length=2000)
    top_k: int = Field(default=10, ge=1, le=50)
    filter_documents: Optional[List[UUID]] = None
    filter_modalities: Optional[List[str]] = None
    score_threshold: float = Field(default=0.0, ge=0.0, le=1.0)
    use_mmr: bool = True
    mmr_lambda: float = Field(default=0.5, ge=0.0, le=1.0)


class SearchResult(BaseModel):
    """Individual search result."""
    chunk_id: UUID
    document_id: UUID
    document_filename: str
    modality: str
    content: str
    content_markdown: Optional[str] = None
    content_json: Optional[Dict] = None
    page_number: Optional[int] = None
    bbox: Optional[Dict] = None
    caption: Optional[str] = None
    score: float
    metadata: Dict = {}


class SearchResponse(BaseModel):
    """Search response."""
    query: str
    results: List[SearchResult]
    total_results: int
    search_time_ms: float


# ---------------------------------------------------------------------------
# Chat Schemas
# ---------------------------------------------------------------------------

class ChatMessage(BaseModel):
    """Chat message in conversation history."""
    role: Literal["user", "assistant"]
    content: str
    citations: Optional[List[Dict]] = None


class ChatRequest(BaseModel):
    """Chat request with streaming."""
    message: str = Field(..., min_length=1, max_length=4000)
    conversation_history: List[ChatMessage] = Field(default_factory=list)
    document_ids: Optional[List[UUID]] = None
    temperature: float = Field(default=0.1, ge=0.0, le=2.0)
    max_tokens: int = Field(default=4096, ge=100, le=8192)
    use_mmr: bool = True
    top_k: int = Field(default=10, ge=1, le=50)


class ChatEvent(BaseModel):
    """Server-sent event for chat streaming."""
    event: Literal["token", "citation", "done", "error"]
    data: Any


class ChatCitation(BaseModel):
    """Citation in chat response."""
    chunk_id: UUID
    document_id: UUID
    document_filename: str
    modality: str
    page_number: Optional[int] = None
    content_preview: str


# ---------------------------------------------------------------------------
# Health Schemas
# ---------------------------------------------------------------------------

class HealthCheckResponse(BaseModel):
    """Health check response."""
    status: Literal["healthy", "degraded", "unhealthy"]
    version: str
    timestamp: datetime
    checks: Dict[str, Dict[str, Any]]


class ReadinessResponse(BaseModel):
    """Readiness check response."""
    ready: bool
    checks: Dict[str, bool]