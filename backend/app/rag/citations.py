"""
Citation formatting and evidence panel data preparation.
"""
from typing import List, Dict, Any, Optional
from uuid import UUID
from dataclasses import dataclass

from app.config import get_settings
from app.storage.s3 import get_s3_client, get_file_bytes
import structlog

logger = structlog.get_logger(__name__)
settings = get_settings()


@dataclass
class EvidenceItem:
    """Evidence item for the evidence panel."""
    chunk_id: str
    document_id: str
    document_filename: str
    modality: str
    page_number: Optional[int]
    bbox: Optional[Dict]
    content: str
    content_markdown: Optional[str]
    content_json: Optional[Dict]
    caption: Optional[str]
    score: float


def format_citations(citations: List[Dict]) -> str:
    """Format citations for display in chat."""
    if not citations:
        return ""

    formatted = []
    for c in citations:
        chunk_id = c.get("chunk_id", "")[:8]
        doc_name = c.get("document_filename", "Unknown")
        modality = c.get("modality", "text")
        page = c.get("page_number")

        ref = f"[{chunk_id}] {doc_name}"
        if modality != "text":
            ref += f" ({modality}"
            if page:
                ref += f", p.{page}"
            ref += ")"

        formatted.append(ref)

    return "\n".join(formatted)


def prepare_evidence_panel_data(citations: List[Dict]) -> List[Dict[str, Any]]:
    """Prepare citation data for evidence panel UI."""
    evidence = []

    for c in citations:
        item = {
            "chunk_id": c.get("chunk_id"),
            "document_id": c.get("document_id"),
            "document_filename": c.get("document_filename"),
            "modality": c.get("modality"),
            "page_number": c.get("page_number"),
            "bbox": c.get("bbox"),
            "content_preview": c.get("preview", "")[:500],
            "content_full": c.get("content", ""),
            "content_markdown": c.get("content_markdown"),
            "content_json": c.get("content_json"),
            "caption": c.get("caption"),
            "score": c.get("score", 0),
        }
        evidence.append(item)

    return evidence


def get_modality_display_name(modality: str) -> str:
    """Get human-readable modality name."""
    names = {
        "text": "Text",
        "table": "Table",
        "figure": "Figure",
        "chart": "Chart",
        "equation": "Equation",
        "image": "Image",
    }
    return names.get(modality.lower(), modality.title())


def extract_citation_ids(text: str) -> List[tuple]:
    """Extract citation IDs from text in [doc_id:chunk_id] format."""
    import re
    pattern = r"\[([a-f0-9-]{36}):([a-f0-9-]{36})\]"
    return re.findall(pattern, text)


def replace_citations_with_links(text: str, base_url: str = "/documents") -> str:
    """Replace citation markers with clickable links (for HTML rendering)."""
    import re

    def replace(match):
        doc_id = match.group(1)
        chunk_id = match.group(2)
        return f'<a href="{base_url}/{doc_id}#chunk-{chunk_id}" class="citation-link">[{doc_id[:8]}:{chunk_id[:8]}]</a>'

    pattern = r"\[([a-f0-9-]{36}):([a-f0-9-]{36})\]"
    return re.sub(pattern, replace, text)


async def fetch_evidence_content(
    document_id: UUID,
    chunk_id: UUID,
) -> Optional[Dict[str, Any]]:
    """Fetch full evidence content for a citation."""
    # This would fetch from database + S3
    # For now, return basic structure
    return {
        "chunk_id": str(chunk_id),
        "document_id": str(document_id),
        "content": "",
        "content_markdown": None,
        "content_json": None,
        "image_url": None,
    }


async def get_document_parsed_content(document_id: UUID) -> Optional[Dict]:
    """Get parsed document content from S3."""
    s3_client = get_s3_client()
    s3_key = f"parsed/{document_id}/output.json"

    try:
        content = await get_file_bytes(s3_client, settings.s3_bucket_parsed, s3_key)
        import json
        return json.loads(content)
    except Exception as e:
        logger.warning("fetch_parsed_content_failed", document_id=str(document_id), error=str(e))
        return None