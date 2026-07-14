"""Document extraction for multiple file formats."""

import io
import re
from pathlib import Path

from core.logging import get_logger

logger = get_logger(__name__)

SUPPORTED_EXTENSIONS = {
    ".pdf", ".docx", ".csv", ".xlsx", ".xls", ".pptx", ".txt", ".md", ".markdown",
    ".png", ".jpg", ".jpeg", ".webp", ".gif",
}


class DocumentExtractor:
    @staticmethod
    async def extract(file_path: str, file_type: str) -> str:
        path = Path(file_path)
        ext = path.suffix.lower()

        extractors = {
            ".pdf": DocumentExtractor._extract_pdf,
            ".docx": DocumentExtractor._extract_docx,
            ".csv": DocumentExtractor._extract_csv,
            ".xlsx": DocumentExtractor._extract_excel,
            ".xls": DocumentExtractor._extract_excel,
            ".pptx": DocumentExtractor._extract_pptx,
            ".txt": DocumentExtractor._extract_text,
            ".md": DocumentExtractor._extract_text,
            ".markdown": DocumentExtractor._extract_text,
            ".png": DocumentExtractor._extract_image,
            ".jpg": DocumentExtractor._extract_image,
            ".jpeg": DocumentExtractor._extract_image,
            ".webp": DocumentExtractor._extract_image,
            ".gif": DocumentExtractor._extract_image,
        }

        extractor = extractors.get(ext)
        if not extractor:
            raise ValueError(f"Unsupported file type: {ext}")

        return await extractor(file_path)

    @staticmethod
    async def _extract_pdf(file_path: str) -> str:
        from pypdf import PdfReader

        reader = PdfReader(file_path)
        pages = []
        for page in reader.pages:
            text = page.extract_text()
            if text:
                pages.append(text)
        return "\n\n".join(pages)

    @staticmethod
    async def _extract_docx(file_path: str) -> str:
        from docx import Document

        doc = Document(file_path)
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if cells:
                    paragraphs.append(" | ".join(cells))
        return "\n\n".join(paragraphs)

    @staticmethod
    async def _extract_csv(file_path: str) -> str:
        import csv

        rows = []
        with open(file_path, encoding="utf-8", errors="replace") as f:
            reader = csv.reader(f)
            for row in reader:
                rows.append(" | ".join(row))
        return "\n".join(rows)

    @staticmethod
    async def _extract_excel(file_path: str) -> str:
        from openpyxl import load_workbook

        wb = load_workbook(file_path, read_only=True, data_only=True)
        content = []
        for sheet_name in wb.sheetnames:
            sheet = wb[sheet_name]
            content.append(f"## Sheet: {sheet_name}")
            for row in sheet.iter_rows(values_only=True):
                cells = [str(c) if c is not None else "" for c in row]
                if any(cells):
                    content.append(" | ".join(cells))
        wb.close()
        return "\n".join(content)

    @staticmethod
    async def _extract_pptx(file_path: str) -> str:
        from pptx import Presentation

        prs = Presentation(file_path)
        slides = []
        for i, slide in enumerate(prs.slides, 1):
            slide_text = [f"### Slide {i}"]
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text.strip():
                    slide_text.append(shape.text)
            slides.append("\n".join(slide_text))
        return "\n\n".join(slides)

    @staticmethod
    async def _extract_text(file_path: str) -> str:
        with open(file_path, encoding="utf-8", errors="replace") as f:
            return f.read()

    @staticmethod
    async def _extract_image(file_path: str) -> str:
        try:
            import pytesseract
            from PIL import Image

            image = Image.open(file_path)
            text = pytesseract.image_to_string(image)
            return text.strip() or f"[Image: {Path(file_path).name}]"
        except Exception as exc:
            logger.warning("ocr_failed", file=file_path, error=str(exc))
            return f"[Image: {Path(file_path).name} - OCR unavailable]"


class TextChunker:
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200) -> None:
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def chunk(self, text: str, metadata: dict | None = None) -> list[dict]:
        if not text.strip():
            return []

        paragraphs = re.split(r"\n\s*\n", text)
        chunks: list[dict] = []
        current_chunk = ""
        chunk_index = 0

        for paragraph in paragraphs:
            paragraph = paragraph.strip()
            if not paragraph:
                continue

            if len(current_chunk) + len(paragraph) + 2 <= self.chunk_size:
                current_chunk = f"{current_chunk}\n\n{paragraph}".strip()
            else:
                if current_chunk:
                    chunks.append(self._make_chunk(current_chunk, chunk_index, metadata))
                    chunk_index += 1

                if len(paragraph) > self.chunk_size:
                    sub_chunks = self._split_long_text(paragraph)
                    for sub in sub_chunks:
                        chunks.append(self._make_chunk(sub, chunk_index, metadata))
                        chunk_index += 1
                    current_chunk = ""
                else:
                    overlap = current_chunk[-self.chunk_overlap :] if current_chunk else ""
                    current_chunk = f"{overlap}\n\n{paragraph}".strip()

        if current_chunk:
            chunks.append(self._make_chunk(current_chunk, chunk_index, metadata))

        return chunks

    def _split_long_text(self, text: str) -> list[str]:
        sentences = re.split(r"(?<=[.!?])\s+", text)
        parts: list[str] = []
        current = ""

        for sentence in sentences:
            if len(current) + len(sentence) + 1 <= self.chunk_size:
                current = f"{current} {sentence}".strip()
            else:
                if current:
                    parts.append(current)
                current = sentence

        if current:
            parts.append(current)
        return parts

    def _make_chunk(self, content: str, index: int, metadata: dict | None) -> dict:
        return {
            "content": content,
            "chunk_index": index,
            "metadata": {**(metadata or {}), "chunk_index": index},
        }
