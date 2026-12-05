"""
Configuration management for the multimodal RAG backend.
Uses Pydantic Settings for type-safe environment variable handling.
"""
from functools import lru_cache
from typing import Literal, Optional
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # -------------------------------------------------------------------------
    # Application
    # -------------------------------------------------------------------------
    app_name: str = "Folio Multimodal RAG"
    app_version: str = "0.1.0"
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    log_level: str = "INFO"
    allowed_cidrs: str = "10.0.0.0/8,192.168.0.0/16"

    # -------------------------------------------------------------------------
    # LLM Provider Configuration
    # -------------------------------------------------------------------------
    llm_provider: Literal["groq", "bedrock", "openai", "anthropic", "local", "none"] = "groq"
    groq_api_key: Optional[str] = None
    anthropic_api_key: Optional[str] = None
    openai_api_key: Optional[str] = None
    openai_base_url: Optional[str] = None
    llm_model: str = "llama-3.3-70b-versatile"

    # Bedrock settings
    aws_region: str = "us-east-1"
    bedrock_model_id: Optional[str] = None

    # -------------------------------------------------------------------------
    # Embedding Configuration
    # -------------------------------------------------------------------------
    embed_model: str = "BAAI/bge-m3"
    embed_provider: Literal["local", "bedrock", "cohere", "openai"] = "local"
    cohere_api_key: Optional[str] = None
    embed_batch_size: int = 32

    # -------------------------------------------------------------------------
    # MinerU Configuration
    # -------------------------------------------------------------------------
    mineru_tier: Literal["flash", "basic", "standard", "advanced"] = "flash"
    mineru_home: str = "/models"
    mineru_device: str = "auto"  # auto, cpu, cuda

    # -------------------------------------------------------------------------
    # Storage (S3/MinIO)
    # -------------------------------------------------------------------------
    s3_endpoint: str = "http://minio:9000"
    s3_access_key: str = "minioadmin"
    s3_secret_key: str = "minioadmin"
    s3_region: str = "us-east-1"
    s3_bucket_raw: str = "mmrag-raw"
    s3_bucket_parsed: str = "mmrag-parsed"
    s3_use_ssl: bool = False

    # -------------------------------------------------------------------------
    # Queue (SQS/ElasticMQ)
    # -------------------------------------------------------------------------
    sqs_endpoint: str = "http://elasticmq:9324"
    sqs_queue_url: str = "http://elasticmq:9324/000000000000/ingest"
    sqs_dlq_url: str = "http://elasticmq:9324/000000000000/ingest-dlq"
    sqs_visibility_timeout: int = 300  # 5 minutes
    sqs_max_receive_count: int = 3

    # -------------------------------------------------------------------------
    # Database (PostgreSQL)
    # -------------------------------------------------------------------------
    database_url: str = "postgresql+asyncpg://postgres:postgres@postgres:5432/mmrag"
    db_pool_size: int = 10
    db_max_overflow: int = 20
    db_pool_timeout: int = 30

    # -------------------------------------------------------------------------
    # Vector Store (Qdrant)
    # -------------------------------------------------------------------------
    qdrant_url: str = "http://qdrant:6333"
    qdrant_api_key: Optional[str] = None
    qdrant_collection: str = "mmrag_bge_m3"
    qdrant_vector_size: int = 1024
    qdrant_distance: str = "Cosine"
    qdrant_hnsw_m: int = 16
    qdrant_ef_construct: int = 100

    # -------------------------------------------------------------------------
    # Worker Settings
    # -------------------------------------------------------------------------
    worker_heartbeat_interval: int = 30
    max_ingest_retries: int = 3
    worker_batch_size: int = 8

    # -------------------------------------------------------------------------
    # Retrieval Settings
    # -------------------------------------------------------------------------
    retrieval_top_k: int = 10
    retrieval_rerank_top_k: int = 5
    retrieval_score_threshold: float = 0.0
    retrieval_use_mmr: bool = True
    retrieval_mmr_lambda: float = 0.5

    # -------------------------------------------------------------------------
    # Chat Settings
    # -------------------------------------------------------------------------
    chat_max_history: int = 10
    chat_temperature: float = 0.1
    chat_max_tokens: int = 4096
    chat_stream_chunk_size: int = 10

    @field_validator("allowed_cidrs", mode="before")
    @classmethod
    def parse_allowed_cidrs(cls, v: str | list[str]) -> list[str]:
        if isinstance(v, str):
            return [cidr.strip() for cidr in v.split(",") if cidr.strip()]
        return v

    @field_validator("llm_provider", mode="before")
    @classmethod
    def validate_llm_provider(cls, v: str) -> str:
        valid = ["groq", "bedrock", "openai", "anthropic", "local", "none"]
        if v.lower() not in valid:
            raise ValueError(f"llm_provider must be one of {valid}")
        return v.lower()

    @field_validator("embed_provider", mode="before")
    @classmethod
    def validate_embed_provider(cls, v: str) -> str:
        valid = ["local", "bedrock", "cohere", "openai"]
        if v.lower() not in valid:
            raise ValueError(f"embed_provider must be one of {valid}")
        return v.lower()

    @property
    def is_local_llm(self) -> bool:
        return self.llm_provider in ("local", "none")

    @property
    def is_bedrock_llm(self) -> bool:
        return self.llm_provider == "bedrock"

    @property
    def requires_api_key(self) -> bool:
        return self.llm_provider in ("groq", "anthropic", "openai")

    @property
    def effective_llm_model(self) -> str:
        if self.is_bedrock_llm and self.bedrock_model_id:
            return self.bedrock_model_id
        return self.llm_model


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


# Export commonly used settings
settings = get_settings()