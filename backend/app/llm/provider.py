"""
LLM provider abstraction for chat completion.
Supports Groq, OpenAI, Anthropic, Bedrock, Local.
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Any, AsyncGenerator
from dataclasses import dataclass

from app.config import get_settings
import structlog

logger = structlog.get_logger(__name__)
settings = get_settings()


@dataclass
class ChatMessage:
    """Chat message."""
    role: str
    content: str


class LLMProvider(ABC):
    """Abstract base class for LLM providers."""

    @abstractmethod
    async def chat(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.1,
        max_tokens: int = 4096,
    ) -> str:
        """Non-streaming chat completion."""
        pass

    @abstractmethod
    async def stream_chat(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.1,
        max_tokens: int = 4096,
    ) -> AsyncGenerator[str, None]:
        """Streaming chat completion."""
        pass

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Model name."""
        pass


class GroqLLMProvider(LLMProvider):
    """Groq LLM provider."""

    def __init__(self):
        self.api_key = settings.groq_api_key
        self.model = settings.llm_model or "llama-3.3-70b-versatile"
        self._client = None

    async def _get_client(self):
        if self._client is None:
            from groq import AsyncGroq
            self._client = AsyncGroq(api_key=self.api_key)
        return self._client

    async def chat(self, messages, temperature, max_tokens):
        client = await self._get_client()
        response = await client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return response.choices[0].message.content

    async def stream_chat(self, messages, temperature, max_tokens):
        client = await self._get_client()
        stream = await client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=True,
        )
        async for chunk in stream:
            if chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content

    @property
    def model_name(self) -> str:
        return self.model


class OpenAILLMProvider(LLMProvider):
    """OpenAI LLM provider."""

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

    async def chat(self, messages, temperature, max_tokens):
        client = await self._get_client()
        response = await client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return response.choices[0].message.content

    async def stream_chat(self, messages, temperature, max_tokens):
        client = await self._get_client()
        stream = await client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=True,
        )
        async for chunk in stream:
            if chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content

    @property
    def model_name(self) -> str:
        return self.model


class AnthropicLLMProvider(LLMProvider):
    """Anthropic LLM provider."""

    def __init__(self):
        self.api_key = settings.anthropic_api_key
        self.model = settings.llm_model or "claude-3-5-sonnet-20241022"
        self._client = None

    async def _get_client(self):
        if self._client is None:
            from anthropic import AsyncAnthropic
            self._client = AsyncAnthropic(api_key=self.api_key)
        return self._client

    async def chat(self, messages, temperature, max_tokens):
        client = await self._get_client()

        # Convert to Anthropic format
        system = ""
        anthropic_messages = []
        for msg in messages:
            if msg["role"] == "system":
                system = msg["content"]
            else:
                anthropic_messages.append({
                    "role": msg["role"],
                    "content": msg["content"],
                })

        response = await client.messages.create(
            model=self.model,
            system=system,
            messages=anthropic_messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return response.content[0].text

    async def stream_chat(self, messages, temperature, max_tokens):
        client = await self._get_client()

        system = ""
        anthropic_messages = []
        for msg in messages:
            if msg["role"] == "system":
                system = msg["content"]
            else:
                anthropic_messages.append({
                    "role": msg["role"],
                    "content": msg["content"],
                })

        stream = await client.messages.stream(
            model=self.model,
            system=system,
            messages=anthropic_messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        async with stream as s:
            async for text in s.text_stream:
                yield text

    @property
    def model_name(self) -> str:
        return self.model


class BedrockLLMProvider(LLMProvider):
    """AWS Bedrock LLM provider."""

    def __init__(self):
        self.region = settings.aws_region
        self.model_id = settings.bedrock_model_id or "anthropic.claude-3-5-sonnet-20241022-v2:0"
        self._client = None

    async def _get_client(self):
        if self._client is None:
            from aiobotocore.session import get_session
            session = get_session()
            self._client = session.create_client(
                "bedrock-runtime",
                region_name=self.region,
            )
        return self._client

    async def chat(self, messages, temperature, max_tokens):
        client = await self._get_client()

        # Format for Anthropic on Bedrock
        system = ""
        anthropic_messages = []
        for msg in messages:
            if msg["role"] == "system":
                system = msg["content"]
            else:
                anthropic_messages.append({
                    "role": msg["role"],
                    "content": msg["content"],
                })

        import json
        body = {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": max_tokens,
            "temperature": temperature,
            "system": system,
            "messages": anthropic_messages,
        }

        async with client as c:
            response = await c.invoke_model(
                ModelId=self.model_id,
                Body=json.dumps(body),
                ContentType="application/json",
            )
            response_body = json.loads(await response["Body"].read())

        return response_body["content"][0]["text"]

    async def stream_chat(self, messages, temperature, max_tokens):
        # Bedrock streaming is more complex - use non-streaming for now
        # TODO: Implement streaming with invoke_model_with_response_stream
        response = await self.chat(messages, temperature, max_tokens)
        # Simulate streaming by yielding chunks
        for chunk in response.split(" "):
            yield chunk + " "

    @property
    def model_name(self) -> str:
        return self.model_id


# Provider factory
_provider_instance = None


def get_llm_provider() -> LLMProvider:
    """Get LLM provider based on configuration."""
    global _provider_instance
    if _provider_instance is not None:
        return _provider_instance

    provider_map = {
        "groq": GroqLLMProvider,
        "openai": OpenAILLMProvider,
        "anthropic": AnthropicLLMProvider,
        "bedrock": BedrockLLMProvider,
        "local": OpenAILLMProvider,  # Local uses OpenAI-compatible API
    }

    provider_class = provider_map.get(settings.llm_provider)
    if not provider_class:
        raise ValueError(f"Unknown LLM provider: {settings.llm_provider}")

    if settings.llm_provider == "none":
        # Return dummy provider
        class DummyProvider(LLMProvider):
            async def chat(self, messages, temperature, max_tokens):
                return "LLM not configured. Please set LLM_PROVIDER and API key."
            async def stream_chat(self, messages, temperature, max_tokens):
                yield "LLM not configured. Please set LLM_PROVIDER and API key."
            @property
            def model_name(self) -> str:
                return "none"

        _provider_instance = DummyProvider()
    else:
        _provider_instance = provider_class()

    logger.info("llm_provider_initialized", provider=settings.llm_provider, model=_provider_instance.model_name)
    return _provider_instance