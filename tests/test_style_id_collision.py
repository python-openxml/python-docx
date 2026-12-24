from io import BytesIO

from docx import Document
from docx.enum.style import WD_STYLE_TYPE


def it_adds_style_keeps_distinct_references_after_space_normalization():
    doc = Document()
    first = doc.styles.add_style("Blue Ink", WD_STYLE_TYPE.PARAGRAPH)
    first.font.bold = True
    suffix = doc.styles.add_style("BlueInk1", WD_STYLE_TYPE.PARAGRAPH)
    second = doc.styles.add_style("BlueInk", WD_STYLE_TYPE.PARAGRAPH)
    second.font.italic = True

    assert first.style_id == "BlueInk"
    assert suffix.style_id == "BlueInk1"
    assert len({first.style_id, suffix.style_id, second.style_id}) == 3

    doc.add_paragraph("first", style=first)
    doc.add_paragraph("second", style=second)
    stream = BytesIO()
    doc.save(stream)
    stream.seek(0)
    loaded = Document(stream)

    assert [p.style.name for p in loaded.paragraphs] == ["Blue Ink", "BlueInk"]
    assert loaded.paragraphs[0].style.font.bold is True
    assert loaded.paragraphs[1].style.font.italic is True
