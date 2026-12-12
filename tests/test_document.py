# pyright: reportPrivateUsage=false
# pyright: reportUnknownMemberType=false

"""Unit test suite for the docx.document module."""

from __future__ import annotations

import io
from typing import cast

import pytest

import docx
from docx.comments import Comment, Comments
from docx.document import Document, _Body
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_BREAK
from docx.opc.coreprops import CoreProperties
from docx.oxml.document import CT_Body, CT_Document
from docx.oxml.ns import qn
from docx.parts.document import DocumentPart
from docx.section import Section, Sections
from docx.settings import Settings
from docx.shape import InlineShape, InlineShapes
from docx.shared import Inches, Length
from docx.styles.styles import Styles
from docx.table import Table
from docx.text.paragraph import Paragraph
from docx.text.run import Run

from .unitutil.cxml import element, xml
from .unitutil.mock import (
    FixtureRequest,
    Mock,
    class_mock,
    instance_mock,
    method_mock,
    property_mock,
)

P, C, T, L = (
    WD_STYLE_TYPE.PARAGRAPH,
    WD_STYLE_TYPE.CHARACTER,
    WD_STYLE_TYPE.TABLE,
    WD_STYLE_TYPE.LIST,
)


def _document_with_styles(*styles: tuple[str, WD_STYLE_TYPE]) -> Document:
    """A document from the default template with custom styles `(name, type)` added."""
    document = docx.Document()
    for name, style_type in styles:
        document.styles.add_style(name, style_type)
    return document


def _reopened(document: Document) -> Document:
    """`document` after a save-and-load round trip."""
    stream = io.BytesIO()
    document.save(stream)
    stream.seek(0)
    return docx.Document(stream)


class DescribeDocument:
    """Unit-test suite for `docx.document.Document`."""

    def it_can_add_a_comment(
        self,
        document_part_: Mock,
        comments_prop_: Mock,
        comments_: Mock,
        comment_: Mock,
        run_mark_comment_range_: Mock,
    ):
        comment_.comment_id = 42
        comments_.add_comment.return_value = comment_
        comments_prop_.return_value = comments_
        document = Document(cast(CT_Document, element("w:document/w:body/w:p/w:r")), document_part_)
        run = document.paragraphs[0].runs[0]

        comment = document.add_comment(run, "Comment text.")

        comments_.add_comment.assert_called_once_with("Comment text.", "", "")
        run_mark_comment_range_.assert_called_once_with(run, run, 42)
        assert comment is comment_

    @pytest.mark.parametrize(
        ("level", "style"), [(0, "Title"), (1, "Heading 1"), (2, "Heading 2"), (9, "Heading 9")]
    )
    def it_can_add_a_heading(
        self, level: int, style: str, document: Document, add_paragraph_: Mock, paragraph_: Mock
    ):
        add_paragraph_.return_value = paragraph_

        paragraph = document.add_heading("Spam vs. Bacon", level)

        add_paragraph_.assert_called_once_with(document, "Spam vs. Bacon", style)
        assert paragraph is paragraph_

    def it_raises_on_heading_level_out_of_range(self, document: Document):
        with pytest.raises(ValueError, match="level must be in range 0-9, got -1"):
            document.add_heading(level=-1)
        with pytest.raises(ValueError, match="level must be in range 0-9, got 10"):
            document.add_heading(level=10)

    def it_can_add_a_page_break(
        self, document: Document, add_paragraph_: Mock, paragraph_: Mock, run_: Mock
    ):
        add_paragraph_.return_value = paragraph_
        paragraph_.add_run.return_value = run_

        paragraph = document.add_page_break()

        add_paragraph_.assert_called_once_with(document)
        paragraph_.add_run.assert_called_once_with()
        run_.add_break.assert_called_once_with(WD_BREAK.PAGE)
        assert paragraph is paragraph_

    @pytest.mark.parametrize(
        ("text", "style"), [("", None), ("", "Heading 1"), ("foo\rbar", "Body Text")]
    )
    def it_can_add_a_paragraph(
        self,
        text: str,
        style: str | None,
        document: Document,
        body_: Mock,
        body_prop_: Mock,
        paragraph_: Mock,
    ):
        body_prop_.return_value = body_
        body_.add_paragraph.return_value = paragraph_

        paragraph = document.add_paragraph(text, style)

        body_.add_paragraph.assert_called_once_with(text, style)
        assert paragraph is paragraph_

    def it_can_add_a_picture(
        self, document: Document, add_paragraph_: Mock, run_: Mock, picture_: Mock
    ):
        path, width, height = "foobar.png", 100, 200
        add_paragraph_.return_value.add_run.return_value = run_
        run_.add_picture.return_value = picture_

        picture = document.add_picture(path, width, height)

        run_.add_picture.assert_called_once_with(path, width, height)
        assert picture is picture_

    @pytest.mark.parametrize(
        ("sentinel_cxml", "start_type", "new_sentinel_cxml"),
        [
            ("w:sectPr", WD_SECTION.EVEN_PAGE, "w:sectPr/w:type{w:val=evenPage}"),
            (
                "w:sectPr/w:type{w:val=evenPage}",
                WD_SECTION.ODD_PAGE,
                "w:sectPr/w:type{w:val=oddPage}",
            ),
            ("w:sectPr/w:type{w:val=oddPage}", WD_SECTION.NEW_PAGE, "w:sectPr"),
        ],
    )
    def it_can_add_a_section(
        self,
        sentinel_cxml: str,
        start_type: WD_SECTION,
        new_sentinel_cxml: str,
        Section_: Mock,
        section_: Mock,
        document_part_: Mock,
    ):
        Section_.return_value = section_
        document = Document(
            cast(CT_Document, element("w:document/w:body/(w:p,%s)" % sentinel_cxml)),
            document_part_,
        )

        section = document.add_section(start_type)

        assert document.element.xml == xml(
            "w:document/w:body/(w:p,w:p/w:pPr/%s,%s)" % (sentinel_cxml, new_sentinel_cxml)
        )
        sectPr = document.element.xpath("w:body/w:sectPr")[0]
        Section_.assert_called_once_with(sectPr, document_part_)
        assert section is section_

    def it_can_add_a_table(
        self,
        document: Document,
        _block_width_prop_: Mock,
        body_prop_: Mock,
        body_: Mock,
        table_: Mock,
    ):
        rows, cols, style = 4, 2, "Light Shading Accent 1"
        body_prop_.return_value = body_
        body_.add_table.return_value = table_
        _block_width_prop_.return_value = width = 42

        table = document.add_table(rows, cols, style)

        body_.add_table.assert_called_once_with(rows, cols, width)
        assert table == table_
        assert table.style == style

    def it_can_save_the_document_to_a_file(self, document_part_: Mock):
        document = Document(cast(CT_Document, element("w:document")), document_part_)

        document.save("foobar.docx")

        document_part_.save.assert_called_once_with("foobar.docx")

    def it_provides_access_to_the_comments(self, document_part_: Mock, comments_: Mock):
        document_part_.comments = comments_
        document = Document(cast(CT_Document, element("w:document")), document_part_)

        assert document.comments is comments_

    def it_provides_access_to_its_core_properties(
        self, document_part_: Mock, core_properties_: Mock
    ):
        document_part_.core_properties = core_properties_
        document = Document(cast(CT_Document, element("w:document")), document_part_)

        core_properties = document.core_properties

        assert core_properties is core_properties_

    def it_provides_access_to_its_inline_shapes(self, document_part_: Mock, inline_shapes_: Mock):
        document_part_.inline_shapes = inline_shapes_
        document = Document(cast(CT_Document, element("w:document")), document_part_)

        assert document.inline_shapes is inline_shapes_

    def it_can_iterate_the_inner_content_of_the_document(
        self, body_prop_: Mock, body_: Mock, document_part_: Mock
    ):
        body_prop_.return_value = body_
        body_.iter_inner_content.return_value = iter((1, 2, 3))
        document = Document(cast(CT_Document, element("w:document")), document_part_)

        assert list(document.iter_inner_content()) == [1, 2, 3]

    def it_provides_access_to_its_paragraphs(
        self, document: Document, body_prop_: Mock, body_: Mock, paragraphs_: Mock
    ):
        body_prop_.return_value = body_
        body_.paragraphs = paragraphs_
        paragraphs = document.paragraphs
        assert paragraphs is paragraphs_

    def it_provides_access_to_its_sections(
        self, document_part_: Mock, Sections_: Mock, sections_: Mock
    ):
        document_elm = cast(CT_Document, element("w:document"))
        Sections_.return_value = sections_
        document = Document(document_elm, document_part_)

        sections = document.sections

        Sections_.assert_called_once_with(document_elm, document_part_)
        assert sections is sections_

    def it_provides_access_to_its_settings(self, document_part_: Mock, settings_: Mock):
        document_part_.settings = settings_
        document = Document(cast(CT_Document, element("w:document")), document_part_)

        assert document.settings is settings_

    def it_provides_access_to_its_styles(self, document_part_: Mock, styles_: Mock):
        document_part_.styles = styles_
        document = Document(cast(CT_Document, element("w:document")), document_part_)

        assert document.styles is styles_

    def it_provides_the_styles_it_uses(self, document_part_: Mock):
        document_part_.used_style_ids = {"Normal", "Heading1"}
        document_part_.styles_in_use.return_value = ["style_1_", "style_2_"]
        document = Document(cast(CT_Document, element("w:document")), document_part_)

        used_styles = document.used_styles

        document_part_.styles_in_use.assert_called_once_with({"Normal", "Heading1"})
        assert used_styles == ["style_1_", "style_2_"]

    def it_provides_access_to_its_tables(
        self, document: Document, body_prop_: Mock, body_: Mock, tables_: Mock
    ):
        body_prop_.return_value = body_
        body_.tables = tables_

        assert document.tables is tables_

    def it_provides_access_to_the_document_part(self, document_part_: Mock):
        document = Document(cast(CT_Document, element("w:document")), document_part_)
        assert document.part is document_part_

    def it_provides_access_to_the_document_body(
        self, _Body_: Mock, body_: Mock, document_part_: Mock
    ):
        _Body_.return_value = body_
        document_elm = cast(CT_Document, element("w:document/w:body"))
        body_elm = document_elm[0]
        document = Document(document_elm, document_part_)

        body = document._body

        _Body_.assert_called_once_with(body_elm, document)
        assert body is body_

    def it_determines_block_width_to_help(
        self, document: Document, sections_prop_: Mock, section_: Mock
    ):
        sections_prop_.return_value = [None, section_]
        section_.page_width = 6000
        section_.left_margin = 1500
        section_.right_margin = 1000

        width = document._block_width

        assert isinstance(width, Length)
        assert width == 3500

    # -- fixtures --------------------------------------------------------------------------------

    @pytest.fixture
    def add_paragraph_(self, request: FixtureRequest):
        return method_mock(request, Document, "add_paragraph")

    @pytest.fixture
    def _Body_(self, request: FixtureRequest):
        return class_mock(request, "docx.document._Body")

    @pytest.fixture
    def body_(self, request: FixtureRequest):
        return instance_mock(request, _Body)

    @pytest.fixture
    def _block_width_prop_(self, request: FixtureRequest):
        return property_mock(request, Document, "_block_width")

    @pytest.fixture
    def body_prop_(self, request: FixtureRequest):
        return property_mock(request, Document, "_body")

    @pytest.fixture
    def comment_(self, request: FixtureRequest):
        return instance_mock(request, Comment)

    @pytest.fixture
    def comments_(self, request: FixtureRequest):
        return instance_mock(request, Comments)

    @pytest.fixture
    def comments_prop_(self, request: FixtureRequest):
        return property_mock(request, Document, "comments")

    @pytest.fixture
    def core_properties_(self, request: FixtureRequest):
        return instance_mock(request, CoreProperties)

    @pytest.fixture
    def document(self, document_part_: Mock) -> Document:
        document_elm = cast(CT_Document, element("w:document"))
        return Document(document_elm, document_part_)

    @pytest.fixture
    def document_part_(self, request: FixtureRequest):
        return instance_mock(request, DocumentPart)

    @pytest.fixture
    def inline_shapes_(self, request: FixtureRequest):
        return instance_mock(request, InlineShapes)

    @pytest.fixture
    def paragraph_(self, request: FixtureRequest):
        return instance_mock(request, Paragraph)

    @pytest.fixture
    def paragraphs_(self, request: FixtureRequest):
        return instance_mock(request, list)

    @pytest.fixture
    def picture_(self, request: FixtureRequest):
        return instance_mock(request, InlineShape)

    @pytest.fixture
    def run_(self, request: FixtureRequest):
        return instance_mock(request, Run)

    @pytest.fixture
    def run_mark_comment_range_(self, request: FixtureRequest):
        return method_mock(request, Run, "mark_comment_range")

    @pytest.fixture
    def Section_(self, request: FixtureRequest):
        return class_mock(request, "docx.document.Section")

    @pytest.fixture
    def section_(self, request: FixtureRequest):
        return instance_mock(request, Section)

    @pytest.fixture
    def Sections_(self, request: FixtureRequest):
        return class_mock(request, "docx.document.Sections")

    @pytest.fixture
    def sections_(self, request: FixtureRequest):
        return instance_mock(request, Sections)

    @pytest.fixture
    def sections_prop_(self, request: FixtureRequest):
        return property_mock(request, Document, "sections")

    @pytest.fixture
    def settings_(self, request: FixtureRequest):
        return instance_mock(request, Settings)

    @pytest.fixture
    def styles_(self, request: FixtureRequest):
        return instance_mock(request, Styles)

    @pytest.fixture
    def table_(self, request: FixtureRequest):
        return instance_mock(request, Table)

    @pytest.fixture
    def tables_(self, request: FixtureRequest):
        return instance_mock(request, list)


class DescribeDocument_UsedStyles:
    """Integration-test suite for `Document.used_styles` and `.remove_unused_styles()`.

    Each test starts from the default template. That document applies no styles, so the
    styles it uses are the default style of each type and the list styles its numbering
    definitions name. It also has custom "... Char" styles that built-in styles link to.
    """

    def it_uses_only_default_and_numbering_styles_when_empty(self):
        document = docx.Document()

        used_styles = document.used_styles

        assert [s.name for s in used_styles] == [
            "Normal",
            "Default Paragraph Font",
            "Normal Table",
            "No List",
            "List Bullet",
            "List Bullet 2",
            "List Bullet 3",
            "List Number",
            "List Number 2",
            "List Number 3",
        ]

    def it_lists_the_styles_applied_in_the_body_in_styles_order(self):
        document = _document_with_styles(
            ("Old Letterhead", P), ("Body", P), ("Cell", P), ("Amount", C), ("Grid", T)
        )
        document.add_heading("Report", level=1)
        document.add_paragraph("Total ", style="Body").add_run("1,200", style="Amount")
        table = document.add_table(rows=1, cols=1, style="Grid")
        table.cell(0, 0).paragraphs[0].style = document.styles["Cell"]

        for doc in (document, _reopened(document)):
            used_styles = doc.used_styles

            assert all(s == doc.styles[s.name] for s in used_styles)
            assert all(type(s) is type(doc.styles[s.name]) for s in used_styles)
            names = [s.name for s in used_styles]
            assert names == [s.name for s in doc.styles if s.name in names]
            # -- "Heading 1 Char" is there because "Heading 1" links to it --
            assert {"Heading 1", "Heading 1 Char", "Body", "Cell", "Amount", "Grid"} <= set(names)
            assert "Old Letterhead" not in names
            assert "Title" not in names

    def it_counts_styles_applied_in_headers_footers_and_comments(self):
        document = _document_with_styles(
            ("Header Para", P),
            ("First Header", P),
            ("Even Footer Char", C),
            ("Footer Grid", T),
            ("Comment Para", P),
            ("Comment Char", C),
            ("Not Used", P),
        )
        document.settings.odd_and_even_pages_header_footer = True
        section = document.sections[0]
        section.different_first_page_header_footer = True
        section.header.paragraphs[0].style = document.styles["Header Para"]
        section.first_page_header.add_paragraph("Cover", style="First Header")
        section_2 = document.add_section()
        section_2.even_page_footer.is_linked_to_previous = False
        section_2.even_page_footer.paragraphs[0].add_run("Page", style="Even Footer Char")
        section_2.footer.is_linked_to_previous = False
        section_2.footer.add_table(1, 1, Inches(3)).style = document.styles["Footer Grid"]
        run = document.add_paragraph("Reviewed").runs[0]
        comment = document.add_comment(run, text="", author="Reviewer")
        comment.paragraphs[0].style = document.styles["Comment Para"]
        comment.paragraphs[0].add_run("see note", style="Comment Char")

        for doc in (document, _reopened(document)):
            names = [s.name for s in doc.used_styles]

            assert {
                "Header Para",
                "First Header",
                "Even Footer Char",
                "Footer Grid",
                "Comment Para",
                "Comment Char",
            } <= set(names)
            assert "Not Used" not in names

    def it_counts_styles_named_by_numbering_definitions(self):
        document = _document_with_styles(("Clause", P), ("Legal", L), ("Outline", L), ("Old", L))
        first_num = document.part.numbering_part.element.xpath("./w:num")[0]
        first_num.addprevious(
            element(
                "w:abstractNum{w:abstractNumId=90}/(w:styleLink{w:val=Legal}"
                ",w:lvl{w:ilvl=0}/w:pStyle{w:val=Clause})"
            )
        )
        first_num.addprevious(
            element("w:abstractNum{w:abstractNumId=91}/w:numStyleLink{w:val=Outline}")
        )

        for doc in (document, _reopened(document)):
            names = [s.name for s in doc.used_styles]

            assert {"Clause", "Legal", "Outline"} <= set(names)
            assert "Old" not in names

    def it_counts_the_default_style_of_each_type(self):
        document = _document_with_styles(("House Normal", P), ("Spare", P))
        document.styles["Normal"].element.attrib.pop(qn("w:default"))
        document.styles["House Normal"].element.set(qn("w:default"), "1")
        document.add_paragraph("Text in the default paragraph style")

        names = [s.name for s in document.used_styles]

        assert "House Normal" in names
        assert "Spare" not in names
        assert document.remove_unused_styles() == ["Spare"]

    def it_counts_the_styles_a_used_style_depends_on(self):
        document = _document_with_styles(
            ("Root", P),
            ("Base", P),
            ("Chapter", P),
            ("After", P),
            ("Chapter Char", C),
            ("Char Base", C),
            ("Lonely Base", P),
            ("Lonely", P),
        )
        styles = document.styles
        styles["Base"].base_style = styles["Root"]
        styles["Chapter"].base_style = styles["Base"]
        styles["Chapter"].next_paragraph_style = styles["After"]
        styles["Chapter"].element.get_or_add_link().val = styles["Chapter Char"].style_id
        styles["Chapter Char"].element.get_or_add_link().val = styles["Chapter"].style_id
        styles["Chapter Char"].base_style = styles["Char Base"]
        styles["Lonely"].base_style = styles["Lonely Base"]
        document.add_paragraph("Chapter one", style="Chapter")

        for doc in (document, _reopened(document)):
            names = [s.name for s in doc.used_styles]

            assert {"Root", "Base", "Chapter", "After", "Chapter Char", "Char Base"} <= set(names)
            assert "Lonely" not in names
            assert "Lonely Base" not in names

    def it_ignores_style_ids_the_document_does_not_define(self):
        document = _document_with_styles(("Real", P), ("Spare", P))
        document.styles["Real"].element.get_or_add_basedOn().val = "MissingBase"
        document.add_paragraph("real", style="Real")
        sectPr = document.element.body[-1]
        sectPr.addprevious(
            element("w:p/(w:pPr/w:pStyle{w:val=GhostPara},w:r/w:rPr/w:rStyle{w:val=GhostChar})")
        )
        sectPr.addprevious(element("w:tbl/w:tblPr/w:tblStyle{w:val=GhostTable}"))

        names = [s.name for s in document.used_styles]

        assert "Real" in names
        assert "Spare" not in names
        assert document.remove_unused_styles() == ["Spare"]

    def it_can_remove_the_custom_styles_it_does_not_use(self):
        document = _document_with_styles(
            ("Old Letterhead", P), ("Body", P), ("Pasted", C), ("Merged Grid", T), ("Old List", L)
        )
        document.add_paragraph("Text", style="Body")
        style_count = len(document.styles)

        removed = document.remove_unused_styles()

        assert removed == ["Old Letterhead", "Pasted", "Merged Grid", "Old List"]
        assert len(document.styles) == style_count - 4
        assert all(name not in document.styles for name in removed)
        assert "Body" in document.styles
        # -- a second call finds nothing more to remove --
        assert document.remove_unused_styles() == []
        assert _reopened(document).remove_unused_styles() == []

    def but_it_keeps_built_in_styles_and_the_custom_styles_they_depend_on(self):
        document = _document_with_styles(("Brand Root", P), ("Brand Base", P), ("Spare", P))
        styles = document.styles
        styles["Brand Base"].base_style = styles["Brand Root"]
        styles["Title"].base_style = styles["Brand Base"]

        removed = document.remove_unused_styles()

        assert removed == ["Spare"]
        # -- "Title Char" is a custom style in the default template, linked from "Title" --
        assert all(n in styles for n in ("Title", "Title Char", "Brand Base", "Brand Root"))
        # -- kept, but still not in use --
        names = [s.name for s in document.used_styles]
        assert all(n not in names for n in ("Title", "Title Char", "Brand Base", "Brand Root"))

    def and_it_removes_nothing_from_the_default_template(self):
        document = docx.Document()
        style_count = len(document.styles)

        assert document.remove_unused_styles() == []
        assert len(document.styles) == style_count

    def and_content_keeps_its_styles_after_unused_styles_are_removed(self):
        document = _document_with_styles(
            ("Spare", P), ("Body", P), ("Amount", C), ("Grid", T), ("Derived Spare", P)
        )
        document.styles["Derived Spare"].base_style = document.styles["Body"]
        document.add_heading("Summary", level=2)
        document.add_paragraph("Total ", style="Body").add_run("42", style="Amount")
        table = document.add_table(rows=1, cols=1, style="Grid")
        table.cell(0, 0).paragraphs[0].add_run("cell", style="Amount")

        def applied_styles(doc: Document):
            return (
                [(p.style.name, [r.style.name for r in p.runs]) for p in doc.paragraphs],
                [t.style.name for t in doc.tables],
                [[r.style.name for r in p.runs] for p in doc.tables[0].cell(0, 0).paragraphs],
            )

        before = applied_styles(document)

        assert document.remove_unused_styles() == ["Spare", "Derived Spare"]

        assert applied_styles(document) == before
        reopened = _reopened(document)
        assert applied_styles(reopened) == before
        # -- style lookup and deletion work as before --
        style_count = len(reopened.styles)
        reopened.styles["Grid"].delete()
        assert len(reopened.styles) == style_count - 1
        assert "Grid" not in reopened.styles


class DescribeStory_UsedStyles:
    """Integration-test suite for `.used_styles` on a header, footer or comment."""

    def it_lists_the_styles_used_in_one_header_footer_or_comment(self):
        document = _document_with_styles(
            ("Header Base", P),
            ("Header Para", P),
            ("Page Char", C),
            ("Comment Para", P),
            ("Comment Char", C),
            ("Body Only", P),
        )
        styles = document.styles
        styles["Header Para"].base_style = styles["Header Base"]
        document.add_paragraph("Body", style="Body Only")
        section = document.sections[0]
        section.header.paragraphs[0].style = styles["Header Para"]
        section.footer.paragraphs[0].add_run("Page", style="Page Char")
        run = document.add_paragraph("Reviewed").runs[0]
        comment = document.add_comment(run, text="", author="Reviewer")
        comment.paragraphs[0].style = styles["Comment Para"]
        comment.paragraphs[0].add_run("see note", style="Comment Char")
        comment_id = comment.comment_id

        for doc in (document, _reopened(document)):
            header, footer = doc.sections[0].header, doc.sections[0].footer
            comment = doc.comments.get(comment_id)
            assert comment is not None

            assert [s.name for s in header.used_styles] == ["Header Base", "Header Para"]
            # -- a new footer paragraph has built-in style "Footer", which is based on
            # -- "Normal" and linked to "Footer Char", itself based on the default font
            assert [s.name for s in footer.used_styles] == [
                "Normal",
                "Footer",
                "Footer Char",
                "Default Paragraph Font",
                "Page Char",
            ]
            assert [s.name for s in comment.used_styles] == ["Comment Para", "Comment Char"]
            assert all(s == doc.styles[s.name] for s in header.used_styles)

    def it_reports_the_styles_of_the_inherited_definition_for_a_linked_header(self):
        document = _document_with_styles(("Header Para", P))
        document.sections[0].header.paragraphs[0].style = document.styles["Header Para"]
        section_2 = document.add_section()

        used_styles = section_2.header.used_styles

        assert section_2.header.is_linked_to_previous is True
        assert "Header Para" in [s.name for s in used_styles]

    def but_it_reports_none_and_adds_no_definition_when_there_is_no_header(self):
        document = docx.Document()
        header = document.sections[0].header

        assert header.used_styles == []
        assert header.is_linked_to_previous is True


class Describe_Body:
    """Unit-test suite for `docx.document._Body`."""

    @pytest.mark.parametrize(
        ("cxml", "expected_cxml"),
        [
            ("w:body", "w:body"),
            ("w:body/w:p", "w:body"),
            ("w:body/w:sectPr", "w:body/w:sectPr"),
            ("w:body/(w:p, w:sectPr)", "w:body/w:sectPr"),
        ],
    )
    def it_can_clear_itself_of_all_content_it_holds(
        self, cxml: str, expected_cxml: str, document_: Mock
    ):
        body = _Body(cast(CT_Body, element(cxml)), document_)

        _body = body.clear_content()

        assert body._body.xml == xml(expected_cxml)
        assert _body is body

    # -- fixtures --------------------------------------------------------------------------------

    @pytest.fixture
    def document_(self, request: FixtureRequest):
        return instance_mock(request, Document)
