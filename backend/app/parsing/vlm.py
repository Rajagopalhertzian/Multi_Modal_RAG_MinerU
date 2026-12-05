"""
Vision Language Model (VLM) adapter for generating captions.
Supports multiple providers: Groq, AWS Bedrock, OpenAI, Anthropic, Local (Ollama/vLLM).
"""
import base64
import os
from typing import List, Dict, Any, Optional, Literal
from dataclasses import dataclass
from abc import ABC, abstractmethod

from app.config import get_settings
from app.parsing.chunking import DocumentChunk
import structlog

logger = structlog.get_logger(__name__)
settings = get_settings()


@dataclass
class CaptionResult:
    """Result of caption generation."""
    chunk_id: str
    caption: str
    model: str
    tokens_used: Optional[int] = None
    error: Optional[str] = None


class VLMProvider(ABC):
    """Abstract base class for VLM providers."""

    @abstractmethod
    async def generate_caption(
        self,
        image_path: str,
        prompt: str,
        modality: str,
    ) -> CaptionResult:
        """Generate caption for an image."""
        pass

    @abstractmethod
    async def generate_batch_captions(
        self,
        items: List[tuple[str, str, str]],  # (image_path, prompt, modality)
    ) -> List[CaptionResult]:
        """Generate captions for multiple images."""
        pass

    def _encode_image(self, image_path: str) -> str:
        """Encode image to base64."""
        with open(image_path, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8")

    def _get_prompt(self, modality: str) -> str:
        """Get prompt for modality."""
        prompts = {
            "figure": (
                "Describe this figure in detail. Include: "
                "1. Type of visualization (chart, diagram, photo, etc.) "
                "2. Key elements and their relationships "
                "3. Any text, labels, or annotations visible "
                "4. Overall purpose or message of the figure"
            ),
            "chart": (
                "Analyze this chart/plot. Include: "
                "1. Chart type (bar, line, scatter, pie, heatmap, etc.) "
                "2. Axes labels, units, and scales "
                "3. Data trends, patterns, and notable values "
                "4. Key insights or conclusions from the data"
            ),
            "table": (
                "Describe this table. Include: "
                "1. Table structure (rows, columns, headers) "
                "2. Key data categories and their values "
                "3. Notable patterns, outliers, or trends "
                "4. Summary statistics if apparent"
            ),
            "image": (
                "Describe this image in detail. Include: "
                "1. Main subject and composition "
                "2. Colors, textures, and visual elements "
                "3. Any text or symbols visible "
                "4. Context or setting"
            ),
        }
        return prompts.get(modality, prompts["figure"])


class GroqVLMProvider(VLMProvider):
    """Groq VLM provider (LLaVA, etc.)."""

    def __init__(self):
        self.api_key = settings.groq_api_key
        self.model = settings.llm_model or "llama-3.2-90b-vision-preview"
        self._client = None

    async def _get_client(self):
        if self._client is None:
            from groq import AsyncGroq
            self._client = AsyncGroq(api_key=self.api_key)
        return self._client

    async def generate_caption(
        self,
        image_path: str,
        prompt: str,
        modality: str,
    ) -> CaptionResult:
        client = await self._get_client()
        image_b64 = self._encode_image(image_path)

        try:
            response = await client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt or self._get_prompt(modality)},
                            {
                                "type": "image_url",
                                "image_url": {"url": f"data:image/jpeg;base64,{image_b64}"}
                            },
                        ],
                    }
                ],
                max_tokens=500,
                temperature=0.1,
            )

            caption = response.choices[0].message.content
            tokens = response.usage.total_tokens if response.usage else None

            return CaptionResult(
                chunk_id="",  # Set by caller
                caption=caption,
                model=self.model,
                tokens_used=tokens,
            )
        except Exception as e:
            logger.exception("groq_vlm_failed", error=str(e))
            return CaptionResult(chunk_id="", caption="", model=self.model, error=str(e))

    async def generate_batch_captions(
        self,
        items: List[tuple[str, str, str]],
    ) -> List[CaptionResult]:
        # Groq doesn't support batch, process sequentially
        results = []
        for image_path, prompt, modality in items:
            result = await self.generate_caption(image_path, prompt, modality)
            results.append(result)
        return results


class OpenAIVLMProvider(VLMProvider):
    """OpenAI VLM provider (GPT-4o, GPT-4o-mini)."""

    def __init__(self):
        self.api_key = settings.openai_api_key
        self.base_url = settings.openai_base_url
        self.model = settings.llm_model or "gpt-4o-2024-08-06"
        self._client = None

    async def _get_client(self):
        if self._client is None:
            from openai import AsyncOpenAI
            self._client = AsyncOpenAI(
                api_key=self.api_key,
                base_url=self.base_url,
            )
        return self._client

    async def generate_caption(
        self,
        image_path: str,
        prompt: str,
        modality: str,
    ) -> CaptionResult:
        client = await self._get_client()
        image_b64 = self._encode_image(image_path)

        try:
            response = await client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt or self._get_prompt(modality)},
                            {
                                "type": "image_url",
                                "image_url": {"url": f"data:image/jpeg;base64,{image_b64}", "detail": "high"}
                            },
                        ],
                    }
                ],
                max_tokens=500,
                temperature=0.1,
            )

            caption = response.choices[0].message.content
            tokens = response.usage.total_tokens if response.usage else None

            return CaptionResult(
                chunk_id="",
                caption=caption,
                model=self.model,
                tokens_used=tokens,
            )
        except Exception as e:
            logger.exception("openai_vlm_failed", error=str(e))
            return CaptionResult(chunk_id="", caption="", model=self.model, error=str(e))

    async def generate_batch_captions(
        self,
        items: List[tuple[str, str, str]],
    ) -> List[CaptionResult]:
        results = []
        for image_path, prompt, modality in items:
            result = await self.generate_caption(image_path, prompt, modality)
            results.append(result)
        return results


class AnthropicVLMProvider(VLMProvider):
    """Anthropic VLM provider (Claude 3.5 Sonnet)."""

    def __init__(self):
        self.api_key = settings.anthropic_api_key
        self.model = settings.llm_model or "claude-3-5-sonnet-20241022"
        self._client = None

    async def _get_client(self):
        if self._client is None:
            from anthropic import AsyncAnthropic
            self._client = AsyncAnthropic(api_key=self.api_key)
        return self._client

    async def generate_caption(
        self,
        image_path: str,
        prompt: str,
        modality: str,
    ) -> CaptionResult:
        client = await self._get_client()
        image_b64 = self._encode_image(image_path)

        try:
            response = await client.messages.create(
                model=self.model,
                max_tokens=500,
                temperature=0.1,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt or self._get_prompt(modality)},
                            {
                                "type": "image",
                                "source": {
                                    "type": "base64",
                                    "media_type": "image/jpeg",
                                    "data": image_b64,
                                },
                            },
                        ],
                    }
                ],
            )

            caption = response.content[0].text
            tokens = response.usage.input_tokens + response.usage.output_tokens if response.usage else None

            return CaptionResult(
                chunk_id="",
                caption=caption,
                model=self.model,
                tokens_used=tokens,
            )
        except Exception as e:
            logger.exception("anthropic_vlm_failed", error=str(e))
            return CaptionResult(chunk_id="", caption="", model=self.model, error=str(e))

    async def generate_batch_captions(
        self,
        items: List[tuple[str, str, str]],
    ) -> List[CaptionResult]:
        results = []
        for image_path, prompt, modality in items:
            result = await self.generate_caption(image_path, prompt, modality)
            results.append(result)
        return results


class BedrockVLMProvider(VLMProvider):
    """AWS Bedrock VLM provider."""

    def __init__(self):
        self.region = settings.aws_region
        self.model_id = settings.bedrock_model_id or "anthropic.claude-3-5-sonnet-20241022-v2:0"
        self._client = None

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

    async def generate_caption(
        self,
        image_path: str,
        prompt: str,
        modality: str,
    ) -> CaptionResult:
        client = await self._get_client()
        image_b64 = self._encode_image(image_path)

        # Format depends on model
        if "anthropic.claude" in self.model_id:
            body = {
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": 500,
                "temperature": 0.1,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt or self._get_prompt(modality)},
                            {
                                "type": "image",
                                "source": {
                                    "type": "base64",
                                    "media_type": "image/jpeg",
                                    "data": image_b64,
                                },
                            },
                        ],
                    }
                ],
            }
        else:
            # Generic format
            body = {
                "prompt": prompt or self._get_prompt(modality),
                "image": image_b64,
                "max_tokens": 500,
            }

        import json
        try:
            async with client as c:
                response = await c.invoke_model(
                    ModelId=self.model_id,
                    Body=json.dumps(body),
                    ContentType="application/json",
                )

            response_body = json.loads(await response["Body"].read())

            if "anthropic.claude" in self.model_id:
                caption = response_body["content"][0]["text"]
                tokens = response_body.get("usage", {}).get("input_tokens", 0) + \
                         response_body.get("usage", {}).get("output_tokens", 0)
            else:
                caption = response_body.get("completion", "") or response_body.get("text", "")
                tokens = None

            return CaptionResult(
                chunk_id="",
                caption=caption,
                model=self.model_id,
                tokens_used=tokens,
            )
        except Exception as e:
            logger.exception("bedrock_vlm_failed", error=str(e))
            return CaptionResult(chunk_id="", caption="", model=self.model_id, error=str(e))

    async def generate_batch_captions(
        self,
        items: List[tuple[str, str, str]],
    ) -> List[CaptionResult]:
        results = []
        for image_path, prompt, modality in items:
            result = await self.generate_caption(image_path, prompt, modality)
            results.append(result)
        return results


# Provider factory
_provider_instance = None


def get_vlm_provider() -> VLMProvider:
    """Get VLM provider based on configuration."""
    global _provider_instance
    if _provider_instance is not None:
        return _provider_instance

    provider_map = {
        "groq": GroqVLMProvider,
        "openai": OpenAIVLMProvider,
        "anthropic": AnthropicVLMProvider,
        "bedrock": BedrockVLMProvider,
        "local": OpenAIVLMProvider,  # Local uses OpenAI-compatible API
    }

    provider_class = provider_map.get(settings.llm_provider)
    if not provider_class:
        raise ValueError(f"Unknown VLM provider: {settings.llm_provider}")

    if settings.llm_provider == "none":
        # Return a dummy provider that returns empty captions
        class DummyProvider(VLMProvider):
            async def generate_caption(self, image_path, prompt, modality):
                return CaptionResult(chunk_id="", caption=f"[{modality} - no VLM configured]", model="none")
            async def generate_batch_captions(self, items):
                return [await self.generate_caption(*item) for item in items]

        _provider_instance = DummyProvider()
    else:
        _provider_instance = provider_class()

    return _provider_instance


async def generate_captions_for_chunks(
    chunks: List[DocumentChunk],
    document_id: str,
) -> List[DocumentChunk]:
    """Generate captions for figure/table/image chunks."""
    provider = get_vlm_provider()

    # Filter chunks that need captions
    caption_chunks = [
        c for c in chunks
        if c.modality in ("FIGURE", "CHART", "TABLE", "IMAGE") and c.content_json and c.content_json.get("image_path")
    ]

    if not caption_chunks:
        return chunks

    logger.info("generating_captions", count=len(caption_chunks), provider=settings.llm_provider)

    # Prepare items for batch processing
    items = []
    for chunk in caption_chunks:
        image_path = chunk.content_json["image_path"]
        prompt = provider._get_prompt(chunk.modality.lower())
        items.append((image_path, prompt, chunk.modality.lower()))

    # Generate captions
    results = await provider.generate_batch_captions(items)

    # Update chunks with captions
    for chunk, result in zip(caption_chunks, results):
        if result.error:
            logger.warning("caption_failed", chunk_id=chunk.chunk_id, error=result.error)
            chunk.caption = f"[Caption generation failed: {result.error}]"
        else:
            chunk.caption = result.caption
            chunk.metadata["caption_model"] = result.model
            chunk.metadata["caption_tokens"] = result.tokens_used

    return chunks