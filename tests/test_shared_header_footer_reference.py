from io import BytesIO

import pytest

from docx import Document
from docx.enum.section import WD_HEADER_FOOTER, WD_SECTION


@pytest.mark.parametrize("kind", ["header", "footer"])
def it_preserves_the_remaining_shared_section_reference(kind):
    doc = Document()
    getattr(doc.sections[0], kind).paragraphs[0].text = "Shared content"
    doc.add_section(WD_SECTION.NEW_PAGE)
    first, second = doc.sections
    primary = WD_HEADER_FOOTER.PRIMARY
    reference = getattr(first._sectPr, f"get_{kind}Reference")(primary)
    assert reference is not None
    rid = reference.rId
    getattr(second._sectPr, f"add_{kind}Reference")(primary, rid)

    getattr(second, kind).is_linked_to_previous = True

    assert getattr(first, kind).paragraphs[0].text == "Shared content"
    assert getattr(second, kind).paragraphs[0].text == "Shared content"
    stream = BytesIO()
    doc.save(stream)
    stream.seek(0)
    reopened = Document(stream)
    assert getattr(reopened.sections[0], kind).paragraphs[0].text == "Shared content"
    assert getattr(reopened.sections[1], kind).is_linked_to_previous

    getattr(first, kind).is_linked_to_previous = True
    assert rid not in doc.part.rels
