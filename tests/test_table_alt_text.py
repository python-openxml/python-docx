"""Tests for table alternative-text metadata."""

from io import BytesIO

import pytest

from docx import Document
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.oxml.shared import CT_String


@pytest.mark.parametrize(
    ("property_name", "tag"), [("title", "tblCaption"), ("description", "tblDescription")]
)
def it_reads_table_alternative_text(property_name, tag):
    table = Document().add_table(rows=1, cols=1)
    assert getattr(table, property_name) is None
    child = parse_xml(f'<w:{tag} {nsdecls("w")} w:val="Existing &amp; text"/>')
    table._tbl.tblPr.append(child)
    assert isinstance(child, CT_String)
    assert getattr(table, property_name) == "Existing & text"


@pytest.mark.parametrize(
    ("property_name", "tag"), [("title", "tblCaption"), ("description", "tblDescription")]
)
def it_sets_updates_and_removes_table_alternative_text(property_name, tag):
    table = Document().add_table(rows=1, cols=1)
    for value in ("First", "Updated <value> & \u00e9", ""):
        setattr(table, property_name, value)
        assert getattr(table, property_name) == value
        assert len(table._tbl.tblPr.findall(qn(f"w:{tag}"))) == 1
    setattr(table, property_name, None)
    assert getattr(table, property_name) is None
    assert table._tbl.tblPr.find(qn(f"w:{tag}")) is None
    setattr(table, property_name, None)


@pytest.mark.parametrize("property_name", ["title", "description"])
@pytest.mark.parametrize("value", [1, True, b"bytes", []])
def it_rejects_non_string_alternative_text_without_changing_xml(property_name, value):
    table = Document().add_table(rows=1, cols=1)
    before = table._tbl.xml
    with pytest.raises(TypeError):
        setattr(table, property_name, value)
    assert table._tbl.xml == before
    setattr(table, property_name, "Existing")
    before = table._tbl.xml
    with pytest.raises(TypeError):
        setattr(table, property_name, value)
    assert table._tbl.xml == before


def it_inserts_alternative_text_in_schema_order():
    table = Document().add_table(rows=1, cols=1)
    table._tbl.tblPr.append(parse_xml(f'<w:tblPrChange {nsdecls("w")} w:id="1"/>'))
    table.description = "Long description"
    table.title = "Short title"
    tags = [child.tag for child in table._tbl.tblPr]
    assert tags[-3:] == [qn("w:tblCaption"), qn("w:tblDescription"), qn("w:tblPrChange")]


def it_round_trips_table_alternative_text_without_changing_content():
    document = Document()
    table = document.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "Original content"
    table.cell(0, 0).paragraphs[0].runs[0].bold = True
    table.style = "Table Grid"
    table.title = "Sales & costs"
    table.description = "Quarterly totals, including \u00e9xports <2026>."
    other = document.add_table(rows=1, cols=1)
    other.title = ""
    stream = BytesIO()
    document.save(stream)
    stream.seek(0)
    reopened = Document(stream)
    saved, second = reopened.tables
    assert saved.title == table.title
    assert saved.description == table.description
    assert saved.cell(0, 0).text == "Original content"
    assert saved.cell(0, 0).paragraphs[0].runs[0].bold is True
    assert saved.style.name == "Table Grid"
    assert len(saved.rows) == 2
    assert len(saved.columns) == 2
    assert second.title == ""
    assert second.description is None
    saved.title = None
    saved.description = None
    stream = BytesIO()
    reopened.save(stream)
    stream.seek(0)
    assert Document(stream).tables[0].title is None
    stream.seek(0)
    assert Document(stream).tables[0].description is None
