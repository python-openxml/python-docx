"""Unit-test suite for `docx.oxml.document` module."""

from __future__ import annotations

from typing import cast

import pytest
from lxml import etree

from docx.oxml.document import CT_Body
from docx.oxml.table import CT_Tbl
from docx.oxml.text.paragraph import CT_P

from ..unitutil.cxml import element, xml
from ..unitutil.mock import FixtureRequest, method_mock


class DescribeCT_Body:
    """Unit-test suite for selected units of `docx.oxml.document.CT_Body`."""

    def it_inserts_blocks_before_the_final_section_without_searching_the_body(
        self, request: FixtureRequest
    ):
        body = cast(CT_Body, element("w:body/(w:tbl, w:p, w:sectPr)"))
        find = method_mock(request, CT_Body, "find", autospec=False, wraps=body.find)

        p = body.add_p()
        tbl = body.add_tbl()
        sectPr = body.add_section_break()

        assert body[2] is p
        assert body[3] is tbl
        assert body[-1] is sectPr
        assert body.xml == xml("w:body/(w:tbl, w:p, w:p, w:tbl, w:p/w:pPr/w:sectPr, w:sectPr)")
        find.assert_not_called()

    @pytest.mark.parametrize(
        ("before", "after"),
        [
            ("w:body", "w:body/w:p"),
            ("w:body/w:tbl", "w:body/(w:tbl, w:p)"),
            ("w:body/(w:sectPr, w:tbl)", "w:body/(w:p, w:sectPr, w:tbl)"),
        ],
    )
    def it_places_a_paragraph_when_sectPr_is_missing_or_out_of_order(self, before: str, after: str):
        body = cast(CT_Body, element(before))
        body.add_p()
        assert body.xml == xml(after)

    def it_skips_trailing_comments_and_processing_instructions(self, request: FixtureRequest):
        body = cast(CT_Body, element("w:body/w:sectPr"))
        sectPr = body.sectPr
        comment = etree.Comment("trailer")
        instruction = etree.ProcessingInstruction("example", "text")
        body.append(comment)
        body.append(instruction)
        find = method_mock(request, CT_Body, "find", autospec=False, wraps=body.find)

        p = body.add_p()

        assert list(body) == [p, sectPr, comment, instruction]
        find.assert_not_called()

    def it_knows_its_inner_content_block_item_elements(self):
        body = cast(CT_Body, element("w:body/(w:tbl, w:p,w:p)"))
        assert [type(e) for e in body.inner_content_elements] == [CT_Tbl, CT_P, CT_P]
