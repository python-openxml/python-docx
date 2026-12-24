from io import BytesIO

from docx import Document
from docx.shared import Inches


def it_keeps_existing_section_handles_on_their_original_sections():
    doc = Document()
    first = doc.sections[0]
    second = doc.add_section()
    third = doc.add_section()
    first.left_margin = Inches(1)
    second.left_margin = Inches(2)
    third.left_margin = Inches(3)

    assert [section.left_margin for section in doc.sections] == [
        Inches(1),
        Inches(2),
        Inches(3),
    ]
    stream = BytesIO()
    doc.save(stream)
    stream.seek(0)
    reopened = Document(stream)
    assert [section.left_margin for section in reopened.sections] == [
        Inches(1),
        Inches(2),
        Inches(3),
    ]
