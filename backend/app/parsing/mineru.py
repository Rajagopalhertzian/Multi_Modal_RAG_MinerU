"""
MinerU adapter for document parsing.
Wraps MinerU 4.x parser.parse API.
"""
import os
import tempfile
import shutil
from pathlib import Path
from typing import List, Dict, Any, Optional, BinaryIO
from dataclasses import dataclass, asdict
from enum import Enum

from app.config import get_settings
import structlog

logger = structlog.get_logger(__name__)
settings = get_settings()


class BlockType(str, Enum):
    """MinerU block types."""
    TEXT = "text"
    TABLE = "table"
    IMAGE = "image"
    CHART = "chart"
    EQUATION = "equation"
    FORMULA = "formula"  # alias for equation


@dataclass
class ParsedBlock:
    """Standardized parsed block from MinerU."""
    type: str  # BlockType
    content: str  # Text content or markdown
    content_json: Optional[Dict] = None  # Structured data (for tables)
    page_number: int = 1
    bbox: Optional[Dict[str, float]] = None  # {x, y, width, height} normalized 0-1
    image_path: Optional[str] = None  # Path to extracted image
    metadata: Dict = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


class MinerUParser:
    """MinerU parser wrapper."""

    def __init__(self):
        self.tier = settings.mineru_tier
        self.model_dir = settings.mineru_home
        self.device = settings.mineru_device
        self._parser = None

    def _get_parser(self):
        """Lazy load MinerU parser."""
        if self._parser is None:
            try:
                from mineru.parser import parse as mineru_parse
                self._parser = mineru_parse
            except ImportError as e:
                logger.error("mineru_not_installed", error=str(e))
                raise RuntimeError("MinerU not installed. Install with: pip install mineru")
        return self._parser

    async def parse_document(
        self,
        file_bytes: bytes,
        filename: str,
        content_type: str,
    ) -> List[ParsedBlock]:
        """
        Parse document using MinerU.
        Returns list of standardized blocks.
        """
        # Create temporary directory for processing
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            input_path = tmp_path / filename

            # Write file
            with open(input_path, "wb") as f:
                f.write(file_bytes)

            # Prepare output directory
            output_dir = tmp_path / "output"
            output_dir.mkdir()

            # Call MinerU parser
            parser = self._get_parser()

            # MinerU 4.x parse function signature:
            # parse(input_path, output_dir, model_dir, device, tier)
            try:
                result = await self._run_mineru(
                    input_path=str(input_path),
                    output_dir=str(output_dir),
                    model_dir=self.model_dir,
                    device=self.device,
                    tier=self.tier,
                )
            except Exception as e:
                logger.exception("mineru_parse_failed", filename=filename, error=str(e))
                raise

            # Convert MinerU result to standardized blocks
            blocks = self._convert_result(result, output_dir)

            return blocks

    async def _run_mineru(
        self,
        input_path: str,
        output_dir: str,
        model_dir: str,
        device: str,
        tier: str,
    ) -> Dict[str, Any]:
        """Run MinerU parser in thread pool."""
        import asyncio
        from concurrent.futures import ThreadPoolExecutor

        loop = asyncio.get_event_loop()

        def _parse():
            # Set environment variables for MinerU
            os.environ["MINERU_HOME"] = model_dir

            parser = self._get_parser()
            return parser(
                input_path=input_path,
                output_dir=output_dir,
                model_dir=model_dir,
                device=device,
                tier=tier,
            )

        with ThreadPoolExecutor(max_workers=1) as executor:
            result = await loop.run_in_executor(executor, _parse)

        return result

    def _convert_result(self, result: Dict[str, Any], output_dir: Path) -> List[ParsedBlock]:
        """Convert MinerU result to standardized blocks."""
        blocks = []

        # MinerU returns a dict with parsed content
        # Structure depends on MinerU version, but typically:
        # {
        #   "pages": [
        #     {
        #       "page_number": 1,
        #       "blocks": [
        #         {"type": "text", "content": "...", "bbox": {...}},
        #         {"type": "table", "content": "...", "html": "...", "bbox": {...}},
        #         {"type": "image", "path": "...", "bbox": {...}},
        #       ]
        #     }
        #   ]
        # }

        if isinstance(result, dict) and "pages" in result:
            for page in result["pages"]:
                page_num = page.get("page_number", 1)
                for block in page.get("blocks", []):
                    parsed_block = self._convert_block(block, page_num, output_dir)
                    if parsed_block:
                        blocks.append(parsed_block)
        elif isinstance(result, list):
            # Some versions return list of blocks directly
            for i, block in enumerate(result):
                parsed_block = self._convert_block(block, i + 1, output_dir)
                if parsed_block:
                    blocks.append(parsed_block)

        return blocks

    def _convert_block(
        self,
        block: Dict[str, Any],
        page_num: int,
        output_dir: Path,
    ) -> Optional[ParsedBlock]:
        """Convert single MinerU block to ParsedBlock."""
        block_type = block.get("type", "").lower()

        # Map MinerU types to our types
        type_mapping = {
            "text": BlockType.TEXT,
            "paragraph": BlockType.TEXT,
            "title": BlockType.TEXT,
            "header": BlockType.TEXT,
            "footer": BlockType.TEXT,
            "table": BlockType.TABLE,
            "image": BlockType.IMAGE,
            "figure": BlockType.FIGURE,
            "chart": BlockType.CHART,
            "equation": BlockType.EQUATION,
            "formula": BlockType.FORMULA,
            "math": BlockType.EQUATION,
        }

        mapped_type = type_mapping.get(block_type, BlockType.TEXT)

        # Extract content
        content = block.get("content", "") or block.get("text", "")
        content_json = block.get("json") or block.get("html") or block.get("markdown")

        # Extract bbox (normalize if needed)
        bbox = block.get("bbox")
        if bbox and isinstance(bbox, dict):
            # Ensure normalized 0-1
            if any(v > 1 for v in bbox.values()):
                # Assume pixel coordinates, would need page size to normalize
                pass

        # Handle image path
        image_path = block.get("path") or block.get("image_path")
        if image_path:
            # Make absolute path
            image_path = str(output_dir / image_path) if not Path(image_path).is_absolute() else image_path

        return ParsedBlock(
            type=mapped_type.value,
            content=content,
            content_json=content_json,
            page_number=page_num,
            bbox=bbox,
            image_path=image_path,
            metadata={
                "original_type": block_type,
                "mineru_tier": self.tier,
            },
        )


# Global parser instance
_parser_instance = None


def get_mineru_parser() -> MinerUParser:
    """Get singleton MinerU parser instance."""
    global _parser_instance
    if _parser_instance is None:
        _parser_instance = MinerUParser()
    return _parser_instance