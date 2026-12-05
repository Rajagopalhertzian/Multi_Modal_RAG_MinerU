"""
Embedding provider abstraction.
Supports local (sentence-transformers), Bedrock, Cohere, OpenAI.
"""
from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any
from dataclasses import dataclass

from app.config import get_settings
import structlog

logger = structlog.get_logger(__name__)
settings = get_settings()


@dataclass
class EmbeddingResult:
    """Result of embedding generation."""
    embeddings: List[List[float]]
    sparse_embeddings: Optional[List[Dict]] = None  # For BM25/hybrid
    model: str = ""
    tokens_used: Optional[int] = None
    error: Optional[str] = None


class EmbeddingProvider(ABC):
    """Abstract base class for embedding providers."""

    @abstractmethod
    async def embed_texts(self, texts: List[str]) -> EmbeddingResult:
        """Generate embeddings for a list of texts."""
        pass

    @abstractmethod
    async def embed_query(self, query: str) -> List[float]:
        """Generate embedding for a single query."""
        pass

    @property
    @abstractmethod
    def dimension(self) -> int:
        """Embedding dimension."""
        pass

    @property
    @abstractmethod
    def supports_sparse(self) -> bool:
        """Whether provider supports sparse vectors for hybrid search."""
        pass


class LocalEmbeddingProvider(EmbeddingProvider):
    """Local embeddings using sentence-transformers."""

    def __init__(self):
        self.model_name = settings.embed_model
        self._model = None
        self._dimension = None

    async def _load_model(self):
        if self._model is None:
            import asyncio
            from sentence_transformers import SentenceTransformer

            def _load():
                model = SentenceTransformer(self.model_name, trust_remote_code=True)
                return model

            loop = asyncio.get_event_loop()
            self._model = await loop.run_in_executor(None, _load)
            self._dimension = self._model.get_sentence_embedding_dimension()

    async def embed_texts(self, texts: List[str]) -> EmbeddingResult:
        await self._load_model()

        import asyncio

        def _encode():
            # Generate dense embeddings
            dense = self._model.encode(
                texts,
                batch_size=settings.embed_batch_size,
                show_progress_bar=False,
                convert_to_numpy=True,
                normalize_embeddings=True,
            )

            # Generate sparse embeddings for BGE-M3
            sparse = None
            if hasattr(self._model, "encode_sparse"):
                try:
                    sparse = self._model.encode_sparse(texts)
                except Exception:
                    pass

            return dense, sparse

        loop = asyncio.get_event_loop()
        dense, sparse = await loop.run_in_executor(None, _encode)

        # Format sparse embeddings for Qdrant
        sparse_embeddings = None
        if sparse is not None:
            sparse_embeddings = []
            for s in sparse:
                if hasattr(s, "indices") and hasattr(s, "values"):
                    sparse_embeddings.append({
                        "indices": s.indices.tolist(),
                        "values": s.values.tolist(),
                    })
                elif isinstance(s, dict):
                    sparse_embeddings.append(s)

        return EmbeddingResult(
            embeddings=dense.tolist(),
            sparse_embeddings=sparse_embeddings,
            model=self.model_name,
        )

    async def embed_query(self, query: str) -> List[float]:
        result = await self.embed_texts([query])
        return result.embeddings[0] if result.embeddings else []

    @property
    def dimension(self) -> int:
        if self._dimension is None:
            # Default for BGE-M3
            return 1024
        return self._dimension

    @property
    def supports_sparse(self) -> bool:
        return "bge-m3" in self.model_name.lower()


class BedrockEmbeddingProvider(EmbeddingProvider):
    """AWS Bedrock embeddings (Titan, Cohere)."""

    def __init__(self):
        self.region = settings.aws_region
        self.model_id = self._get_model_id()
        self._client = None
        self._dimension = self._get_dimension()

    def _get_model_id(self) -> str:
        model_map = {
            "amazon.titan-embed-text-v2:0": 1024,
            "cohere.embed-multilingual-v3": 1024,
            "cohere.embed-english-v3": 1024,
        }
        # Get from settings or use default
        return getattr(settings, "bedrock_embed_model_id", "amazon.titan-embed-text-v2:0")

    def _get_dimension(self) -> int:
        model_map = {
            "amazon.titan-embed-text-v2:0": 1024,
            "cohere.embed-multilingual-v3": 1024,
            "cohere.embed-english-v3": 1024,
        }
        return model_map.get(self.model_id, 1024)

    async def _get_client(self):
        if self._client is None:
            import boto3
            from aiobotocore.session import get_session
            session = get_session()
            self._client = session.create_client(
                "bedrock-runtime",
                region_name=self.region,
            )
        return self._client

    async def embed_texts(self, texts: List[str]) -> EmbeddingResult:
        client = await self._get_client()

        import json
        embeddings = []

        async with client as c:
            for text in texts:
                if "titan" in self.model_id:
                    body = {"inputText": text}
                elif "cohere" in self.model_id:
                    body = {"texts": [text], "input_type": "search_document"}
                else:
                    body = {"input": text}

                response = await c.invoke_model(
                    ModelId=self.model_id,
                    Body=json.dumps(body),
                    ContentType="application/json",
                )
                response_body = json.loads(await response["Body"].read())

                if "titan" in self.model_id:
                    embedding = response_body["embedding"]
                elif "cohere" in self.model_id:
                    embedding = response_body["embeddings"][0]
                else:
                    embedding = response_body.get("embedding", [])

                embeddings.append(embedding)

        return EmbeddingResult(
            embeddings=embeddings,
            model=self.model_id,
        )

    async def embed_query(self, query: str) -> List[float]:
        client = await self._get_client()

        import json
        if "titan" in self.model_id:
            body = {"inputText": query}
        elif "cohere" in self.model_id:
            body = {"texts": [query], "input_type": "search_query"}
        else:
            body = {"input": query}

        async with client as c:
            response = await c.invoke_model(
                ModelId=self.model_id,
                Body=json.dumps(body),
                ContentType="application/json",
            )
            response_body = json.loads(await response["Body"].read())

        if "titan" in self.model_id:
            return response_body["embedding"]
        elif "cohere" in self.model_id:
            return response_body["embeddings"][0]
        return response_body.get("embedding", [])

    @property
    def dimension(self) -> int:
        return self._dimension

    @property
    def supports_sparse(self) -> bool:
        return False


class CohereEmbeddingProvider(EmbeddingProvider):
    """Cohere embeddings via API."""

    def __init__(self):
        self.api_key = settings.cohere_api_key
        self.model = "embed-multilingual-v3.0"
        self._client = None
        self._dimension = 1024

    async def _get_client(self):
        if self._client is None:
            import cohere
            self._client = cohere.AsyncClient(api_key=self.api_key)
        return self._client

    async def embed_texts(self, texts: List[str]) -> EmbeddingResult:
        client = await self._get_client()

        response = await client.embed(
            texts=texts,
            model=self.model,
            input_type="search_document",
            embedding_types=["float", "ubinary"],  # Get both dense and sparse
        )

        embeddings = response.embeddings.float

        # Cohere v3 supports sparse via ubinary
        sparse_embeddings = None
        if hasattr(response.embeddings, "ubinary"):
            # Convert ubinary to sparse format
            sparse_embeddings = []
            for ub in response.embeddings.ubinary:
                # ubinary is list of ints (bit-packed)
                # Convert to indices/values format
                indices = [i for i, bit in enumerate(ub) if bit]
                values = [1.0] * len(indices)
                sparse_embeddings.append({"indices": indices, "values": values})

        return EmbeddingResult(
            embeddings=embeddings,
            sparse_embeddings=sparse_embeddings,
            model=self.model,
        )

    async def embed_query(self, query: str) -> List[float]:
        client = await self._get_client()

        response = await client.embed(
            texts=[query],
            model=self.model,
            input_type="search_query",
            embedding_types=["float"],
        )

        return response.embeddings.float[0]

    @property
    def dimension(self) -> int:
        return self._dimension

    @property
    def supports_sparse(self) -> bool:
        return True


class OpenAIEmbeddingProvider(EmbeddingProvider):
    """OpenAI embeddings (text-embedding-3-large/small)."""

    def __init__(self):
        self.api_key = settings.openai_api_key
        self.base_url = settings.openai_base_url
        self.model = "text-embedding-3-large"
        self._client = None
        self._dimension = 3072  # text-embedding-3-large

    async def _get_client(self):
        if self._client is None:
            from openai import AsyncOpenAI
            self._client = AsyncOpenAI(
                api_key=self.api_key,
                base_url=self.base_url,
            )
        return self._client

    async def embed_texts(self, texts: List[str]) -> EmbeddingResult:
        client = await self._get_client()

        response = await client.embeddings.create(
            model=self.model,
            input=texts,
            encoding_format="float",
        )

        embeddings = [e.embedding for e in response.data]

        return EmbeddingResult(
            embeddings=embeddings,
            model=self.model,
            tokens_used=response.usage.total_tokens if response.usage else None,
        )

    async def embed_query(self, query: str) -> List[float]:
        client = await self._get_client()

        response = await client.embeddings.create(
            model=self.model,
            input=[query],
            encoding_format="float",
        )

        return response.data[0].embedding

    @property
    def dimension(self) -> int:
        return self._dimension

    @property
    def supports_sparse(self) -> bool:
        return False


# Provider factory
_provider_instance = None


def get_embedding_provider() -> EmbeddingProvider:
    """Get embedding provider based on configuration."""
    global _provider_instance
    if _provider_instance is not None:
        return _provider_instance

    provider_map = {
        "local": LocalEmbeddingProvider,
        "bedrock": BedrockEmbeddingProvider,
        "cohere": CohereEmbeddingProvider,
        "openai": OpenAIEmbeddingProvider,
    }

    provider_class = provider_map.get(settings.embed_provider)
    if not provider_class:
        raise ValueError(f"Unknown embedding provider: {settings.embed_provider}")

    _provider_instance = provider_class()
    logger.info("embedding_provider_initialized", provider=settings.embed_provider, model=_provider_instance.model_name if hasattr(_provider_instance, 'model_name') else _provider_instance.model)

    return _provider_instance