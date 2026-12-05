"""
Streaming answer generation for RAG chat.
"""
import json
from typing import List, Dict, Any, Optional, AsyncGenerator
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession

from app.rag.retrieve import hybrid_search
from app.config import get_settings
from app.llm.provider import get_llm_provider
import structlog

logger = structlog.get_logger(__name__)
settings = get_settings()


# System prompt for RAG
RAG_SYSTEM_PROMPT = """You are a helpful AI assistant that answers questions based on provided document context.

Guidelines:
1. Use ONLY the provided context to answer. Do not use external knowledge.
2. Cite your sources inline using [doc_id:chunk_id] format after each claim.
3. If the context doesn't contain enough information, say so honestly.
4. For tables: reference specific rows/columns. For figures: describe what's shown.
5. Be concise but complete. Use markdown for formatting.
6. If multiple sources support a claim, cite all relevant ones.

Context will include text, tables, figures, and equations from documents.
Each piece of context has a citation ID in the format [doc_id:chunk_id]."""


async def generate_streaming_answer(
    db: AsyncSession,
    message: str,
    conversation_history: List[Dict[str, Any]],
    document_ids: Optional[List[UUID]] = None,
    temperature: float = 0.1,
    max_tokens: int = 4096,
    top_k: int = 10,
    use_mmr: bool = True,
) -> AsyncGenerator[Dict[str, Any], None]:
    """Generate streaming answer with citations."""

    # Step 1: Retrieve relevant context
    logger.info("retrieving_context", query=message[:100])
    search_results = await hybrid_search(
        db=db,
        query=message,
        top_k=top_k,
        filter_documents=document_ids,
        use_mmr=use_mmr,
    )

    if not search_results:
        yield {
            "type": "token",
            "data": "I couldn't find any relevant information in the documents to answer your question."
        }
        yield {"type": "done", "data": {"citations": []}}
        return

    # Step 2: Build context with citations
    context_parts = []
    citations = []

    for i, result in enumerate(search_results):
        chunk_id = result.get("chunk_id")
        doc_id = result.get("document_id")
        modality = result.get("modality", "text")
        content = result.get("content", "")
        caption = result.get("caption")
        page = result.get("page_number")

        # Build citation reference
        citation_id = f"[{doc_id}:{chunk_id}]"
        citations.append({
            "chunk_id": chunk_id,
            "document_id": doc_id,
            "modality": modality,
            "page_number": page,
            "preview": content[:200] + "..." if len(content) > 200 else content,
        })

        # Build context entry
        context_entry = f"{citation_id} "
        if modality in ("figure", "chart", "table"):
            context_entry += f"[{modality.upper()}"
            if caption:
                context_entry += f": {caption}"
            context_entry += "] "
        context_entry += content

        context_parts.append(context_entry)

    context = "\n\n---\n\n".join(context_parts)

    # Step 3: Build messages for LLM
    messages = [{"role": "system", "content": RAG_SYSTEM_PROMPT}]

    # Add conversation history (last N messages)
    for hist in conversation_history[-10:]:
        messages.append({
            "role": hist.get("role", "user"),
            "content": hist.get("content", ""),
        })

    # Add current query with context
    messages.append({
        "role": "user",
        "content": f"Context:\n{context}\n\nQuestion: {message}\n\nAnswer with citations:",
    })

    # Step 4: Stream response from LLM
    llm = get_llm_provider()
    full_response = ""
    citation_pattern = r"\[([a-f0-9-]+):([a-f0-9-]+)\]"

    async for token in llm.stream_chat(messages, temperature, max_tokens):
        full_response += token
        yield {
            "type": "token",
            "data": token,
        }

    # Step 5: Extract citations from response
    import re
    found_citations = re.findall(citation_pattern, full_response)
    used_citations = []
    for doc_id, chunk_id in found_citations:
        # Find matching citation from our retrieved results
        for c in citations:
            if str(c["document_id"]) == doc_id and str(c["chunk_id"]) == chunk_id:
                used_citations.append(c)
                break

    # Yield citations
    yield {
        "type": "citation",
        "data": used_citations,
    }

    # Yield done
    yield {
        "type": "done",
        "data": {"citations": used_citations, "full_response": full_response},
    }


async def generate_answer(
    db: AsyncSession,
    message: str,
    conversation_history: List[Dict[str, Any]],
    document_ids: Optional[List[UUID]] = None,
    temperature: float = 0.1,
    max_tokens: int = 4096,
    top_k: int = 10,
    use_mmr: bool = True,
) -> Dict[str, Any]:
    """Generate non-streaming answer."""
    full_response = ""
    citations = []

    async for event in generate_streaming_answer(
        db=db,
        message=message,
        conversation_history=conversation_history,
        document_ids=document_ids,
        temperature=temperature,
        max_tokens=max_tokens,
        top_k=top_k,
        use_mmr=use_mmr,
    ):
        if event["type"] == "token":
            full_response += event["data"]
        elif event["type"] == "citation":
            citations = event["data"]

    return {
        "answer": full_response,
        "citations": citations,
    }


def format_context_for_llm(results: List[Dict[str, Any]]) -> tuple[str, List[Dict]]:
    """Format search results into context string with citations."""
    context_parts = []
    citations = []

    for result in results:
        chunk_id = result.get("chunk_id")
        doc_id = result.get("document_id")
        modality = result.get("modality", "text")
        content = result.get("content", "")
        caption = result.get("caption")
        page = result.get("page_number")

        citation_id = f"[{doc_id}:{chunk_id}]"
        citations.append({
            "chunk_id": chunk_id,
            "document_id": doc_id,
            "modality": modality,
            "page_number": page,
            "preview": content[:200],
        })

        context_entry = f"{citation_id} "
        if modality in ("figure", "chart", "table"):
            context_entry += f"[{modality.upper()}"
            if caption:
                context_entry += f": {caption}"
            context_entry += "] "
        context_entry += content

        context_parts.append(context_entry)

    return "\n\n---\n\n".join(context_parts), citations