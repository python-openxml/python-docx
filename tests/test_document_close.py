"""Opt-in lifecycle tests for issue 1646."""

import gc
import sys
from io import BytesIO
from unittest import TestCase, skipUnless
from weakref import ref

from docx import Document


class TestDocumentClose(TestCase):
    def test_close_prevents_saving_an_incomplete_package(self):
        document = Document()
        other = document.part.document
        document.close()
        document.close()
        for proxy in (document, other):
            with self.assertRaises(ValueError):
                proxy.save(BytesIO())

    def test_context_preserves_caller_stream_and_saved_content(self):
        stream = BytesIO()
        with Document() as document:
            document.add_paragraph("saved")
            document.save(stream)
        self.assertFalse(stream.closed)
        with Document(stream) as reopened:
            self.assertEqual(reopened.paragraphs[0].text, "saved")
        self.assertFalse(stream.closed)

    def test_exception_propagates_and_closes_package(self):
        with self.assertRaisesRegex(RuntimeError, "stop"):
            with Document() as document:
                raise RuntimeError("stop")
        with self.assertRaises(ValueError):
            document.save(BytesIO())

    @skipUnless(sys.implementation.name == "cpython", "requires reference counting")
    def test_release_without_cycle_collection(self):
        def build():
            with Document() as document:
                document.add_paragraph("body")
                document.sections[0].header.paragraphs[0].text = "header"
                self.assertEqual(len(document.inline_shapes), 0)
                package = document.part.package
                return [ref(obj) for obj in [document, package, *package.parts]]

        was_enabled = gc.isenabled()
        gc.disable()
        try:
            refs = build()
            self.assertEqual([r() for r in refs if r() is not None], [])
        finally:
            if was_enabled:
                gc.enable()

    def test_close_is_local_to_one_document(self):
        first, second = Document(), Document()
        first.close()
        with self.assertRaises(ValueError):
            with first:
                self.fail("closed document was reopened")
        second.add_paragraph("independent")
        data = BytesIO()
        second.save(data)
        self.assertEqual(Document(data).paragraphs[0].text, "independent")

    def test_clear_handles_cycles_and_external_links(self):
        document = Document()
        part = document.part
        part.relate_to(part, "urn:test:cycle")
        part.relate_to("https://example.org", "urn:test:link", is_external=True)
        relationships = part.rels
        document.close()
        self.assertFalse(relationships)
        self.assertFalse(relationships.related_parts)
