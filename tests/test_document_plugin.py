"""Tests for plugin/document/ — Document Plugin Foundation"""

import asyncio
import pytest

from plugin.document.models import (
    DocumentType, DocumentCapability, DocumentCapabilitySet,
    DocumentRequest, DocumentResponse, DocumentResult,
    DocumentMetadata,
)
from plugin.document.base import BaseDocumentPlugin
from plugin.document.registry import DocumentRegistry, create_default_registry
from plugin.document.validator import DocumentValidator


class TestDocumentType:
    def test_all(self) -> None:
        expected = {"pdf", "doc", "docx", "xls", "xlsx", "ppt", "pptx",
                     "txt", "markdown", "csv", "json", "xml", "html"}
        assert {t.value for t in DocumentType} == expected
        assert len(DocumentType) == 13

    def test_from_extension(self) -> None:
        assert DocumentType.from_extension(".pdf") == DocumentType.PDF
        assert DocumentType.from_extension(".docx") == DocumentType.DOCX
        assert DocumentType.from_extension(".MD") == DocumentType.MARKDOWN

    def test_has_value(self) -> None:
        assert DocumentType.has_value("pdf") is True
        assert DocumentType.has_value("unknown") is False


class TestDocumentCapability:
    def test_all(self) -> None:
        expected = {"text_extraction", "metadata_extraction", "table_extraction",
                     "image_extraction", "attachment_detection", "ocr"}
        assert {c.value for c in DocumentCapability} == expected


class TestDocumentCapabilitySet:
    def test_add_and_check(self) -> None:
        cs = DocumentCapabilitySet()
        cs.add(DocumentCapability.TEXT_EXTRACTION)
        assert cs.has(DocumentCapability.TEXT_EXTRACTION) is True


class TestDocumentMetadata:
    def test_default(self) -> None:
        m = DocumentMetadata()
        assert m.file_type == DocumentType.TXT
        assert m.encoding == "utf-8"


class TestDocumentRequest:
    def test_default(self) -> None:
        r = DocumentRequest()
        assert r.is_valid is False

    def test_valid(self) -> None:
        r = DocumentRequest(file_path="/path/to/doc.pdf",
                             file_type=DocumentType.PDF)
        assert r.is_valid is True


class TestDocumentResponse:
    def test_with_text(self) -> None:
        r = DocumentResponse(text="content")
        assert r.text == "content"


class TestDocumentResult:
    def test_ok(self) -> None:
        r = DocumentResult.ok(text="parsed content", records=5)
        assert r.success is True
        assert bool(r) is True
        assert r.records_count == 5

    def test_failed(self) -> None:
        r = DocumentResult.failed("parse error")
        assert r.success is False


class TestBaseDocumentPlugin:
    def test_concrete_plugin(self) -> None:
        class PDFPlugin(BaseDocumentPlugin):
            name = "pdf_plugin"
            supported_types = [DocumentType.PDF]
            capabilities = DocumentCapabilitySet({DocumentCapability.TEXT_EXTRACTION})

            async def load(self, request):
                return DocumentResult.ok(text=f"parsed {request.file_path}")

        p = PDFPlugin()
        assert p.name == "pdf_plugin"
        assert p.supports_type(DocumentType.PDF) is True
        assert p.supports_type(DocumentType.DOCX) is False
        assert p.has_capability("text_extraction") is True
        assert p.has_capability("ocr") is False

        result = asyncio.run(p.load(DocumentRequest(file_path="test.pdf")))
        assert result.text == "parsed test.pdf"

    def test_validate(self) -> None:
        class P(BaseDocumentPlugin):
            name = "test"
            async def load(self, request):
                return DocumentResult.ok()

        p = P()
        assert asyncio.run(p.validate(DocumentRequest(file_path="test.pdf"))) is True
        assert asyncio.run(p.validate(DocumentRequest())) is False


class TestDocumentRegistry:
    def test_register(self) -> None:
        class P(BaseDocumentPlugin):
            name = "pdf_reader"
            supported_types = [DocumentType.PDF]
            async def load(self, request):
                return DocumentResult.ok()

        r = DocumentRegistry()
        r.register(P)
        assert r.count == 1
        assert r.has("pdf_reader") is True

    def test_list_by_type(self) -> None:
        class PDFP(BaseDocumentPlugin):
            name = "pdf_reader"
            supported_types = [DocumentType.PDF]
            async def load(self, request):
                return DocumentResult.ok()
        class CSVP(BaseDocumentPlugin):
            name = "csv_reader"
            supported_types = [DocumentType.CSV]
            async def load(self, request):
                return DocumentResult.ok()

        r = DocumentRegistry()
        r.register(PDFP)
        r.register(CSVP)
        assert len(r.list_by_type(DocumentType.PDF)) == 1
        assert len(r.list_by_type(DocumentType.XLSX)) == 0


class TestDocumentValidator:
    def test_valid(self) -> None:
        v = DocumentValidator()
        r = DocumentRequest(file_path="test.pdf", file_type=DocumentType.PDF)
        assert v.validate(r).is_valid is True

    def test_missing_path(self) -> None:
        v = DocumentValidator()
        assert v.validate(DocumentRequest()).is_valid is False
