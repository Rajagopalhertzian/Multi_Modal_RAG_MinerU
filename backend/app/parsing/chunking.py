"""
Modality-aware chunking for parsed document blocks.
"""
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from uuid import uuid4
import re

from app.parsing.mineru import ParsedBlock, BlockType
from app.config import get_settings
import structlog

logger = structlog.get_logger(__name__)
settings = get_settings()


@dataclass
class DocumentChunk:
    """Chunk ready for embedding and indexing."""
    chunk_id: str
    document_id: str
    chunk_index: int
    modality: str
    content: str
    content_markdown: Optional[str] = None
    content_json: Optional[Dict] = None
    page_number: Optional[int] = None
    bbox: Optional[Dict] = None
    caption: Optional[str] = None
    metadata: Dict = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


class ModalityChunker:
    """Chunk parsed blocks by modality."""

    def __init__(
        self,
        max_text_chunk_size: int = 1000,
        text_overlap: int = 200,
        max_table_rows: int = 50,
    ):
        self.max_text_chunk_size = max_text_chunk_size
        self.text_overlap = text_overlap
        self.max_table_rows = max_table_rows

    def chunk_blocks(
        self,
        blocks: List[ParsedBlock],
        document_id: str,
    ) -> List[DocumentChunk]:
        """Chunk all blocks by modality."""
        chunks = []
        chunk_index = 0

        for block in blocks:
            block_chunks = self._chunk_block(block, document_id, chunk_index)
            chunks.extend(block_chunks)
            chunk_index += len(block_chunks)

        return chunks

    def _chunk_block(
        self,
        block: ParsedBlock,
        document_id: str,
        start_index: int,
    ) -> List[DocumentChunk]:
        """Chunk a single block based on its modality."""
        if block.type == BlockType.TEXT.value:
            return self._chunk_text(block, document_id, start_index)
        elif block.type == BlockType.TABLE.value:
            return self._chunk_table(block, document_id, start_index)
        elif block.type in (BlockType.IMAGE.value, BlockType.FIGURE.value, BlockType.CHART.value):
            return self._chunk_figure(block, document_id, start_index)
        elif block.type in (BlockType.EQUATION.value, BlockType.FORMULA.value):
            return self._chunk_equation(block, document_id, start_index)
        else:
            # Default: treat as text
            return self._chunk_text(block, document_id, start_index)

    def _chunk_text(
        self,
        block: ParsedBlock,
        document_id: str,
        start_index: int,
    ) -> List[DocumentChunk]:
        """Chunk text block using semantic boundaries."""
        text = block.content.strip()
        if not text:
            return []

        # Split by paragraphs first
        paragraphs = re.split(r"\n\s*\n", text)
        chunks = []
        current_chunk = ""
        chunk_idx = start_index

        for para in paragraphs:
            para = para.strip()
            if not para:
                continue

            # If adding this paragraph exceeds max size, finalize current chunk
            if len(current_chunk) + len(para) > self.max_text_chunk_size and current_chunk:
                chunks.append(DocumentChunk(
                    chunk_id=str(uuid4()),
                    document_id=document_id,
                    chunk_index=chunk_idx,
                    modality=BlockType.TEXT.value,
                    content=current_chunk.strip(),
                    page_number=block.page_number,
                    bbox=block.bbox,
                    metadata={"source_block_type": "text"},
                ))
                chunk_idx += 1
                current_chunk = para
            else:
                if current_chunk:
                    current_chunk += "\n\n" + para
                else:
                    current_chunk = para

        # Add remaining
        if current_chunk:
            chunks.append(DocumentChunk(
                chunk_id=str(uuid4()),
                document_id=document_id,
                chunk_index=chunk_idx,
                modality=BlockType.TEXT.value,
                content=current_chunk.strip(),
                page_number=block.page_number,
                bbox=block.bbox,
                metadata={"source_block_type": "text"},
            ))

        return chunks

    def _chunk_table(
        self,
        block: ParsedBlock,
        document_id: str,
        start_index: int,
    ) -> List[DocumentChunk]:
        """Chunk table block - keep as single chunk with structured data."""
        # Tables are kept as single chunks with markdown + JSON representation
        content = block.content
        content_markdown = block.content_json.get("markdown") if block.content_json else None
        content_json = block.content_json

        # If table is very large, we might split by rows
        # For now, keep as single chunk
        return [DocumentChunk(
            chunk_id=str(uuid4()),
            document_id=document_id,
            chunk_index=start_index,
            modality=BlockType.TABLE.value,
            content=content,
            content_markdown=content_markdown,
            content_json=content_json,
            page_number=block.page_number,
            bbox=block.bbox,
            metadata={
                "source_block_type": "table",
                "row_count": content_json.get("row_count") if content_json else None,
                "col_count": content_json.get("col_count") if content_json else None,
            },
        )]

    def _chunk_figure(
        self,
        block: ParsedBlock,
        document_id: str,
        start_index: int,
    ) -> List[DocumentChunk]:
        """Chunk figure/image block - single chunk with image path."""
        # Figures are single chunks; caption added later by VLM
        return [DocumentChunk(
            chunk_id=str(uuid4()),
            document_id=document_id,
            chunk_index=start_index,
            modality=block.type.upper(),
            content=block.content or f"[{block.type.title()} on page {block.page_number}]",
            content_markdown=None,
            content_json={"image_path": block.image_path} if block.image_path else None,
            page_number=block.page_number,
            bbox=block.bbox,
            metadata={
                "source_block_type": block.type,
                "image_path": block.image_path,
            },
        )]

    def _chunk_equation(
        self,
        block: ParsedBlock,
        document_id: str,
        start_index: int,
    ) -> List[DocumentChunk]:
        """Chunk equation/formula block."""
        # Equations are single chunks with LaTeX content
        return [DocumentChunk(
            chunk_id=str(uuid4()),
            document_id=document_id,
            chunk_index=start_index,
            modality=BlockType.EQUATION.value,
            content=block.content,
            content_markdown=block.content,  # LaTeX renders as markdown
            content_json={"latex": block.content} if block.content else None,
            page_number=block.page_number,
            bbox=block.bbox,
            metadata={
                "source_block_type": "equation",
            },
        )]


def chunk_document(
    blocks: List[ParsedBlock],
    document_id: str,
    max_text_chunk_size: int = 1000,
    text_overlap: int = 200,
) -> List[DocumentChunk]:
    """Convenience function to chunk a document."""
    chunker = ModalityChunker(
        max_text_chunk_size=max_text_chunk_size,
        text_overlap=text_overlap,
    )
    return chunker.chunk_blocks(blocks, document_id)