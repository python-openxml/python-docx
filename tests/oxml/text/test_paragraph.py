"""Test suite for the docx.oxml.text.paragraph module."""

from __future__ import annotations

from typing import cast

import pytest

from docx.oxml.text.paragraph import CT_P

from ...unitutil.cxml import element


class DescribeCT_P:
    """Unit-test suite for the `docx.oxml.text.paragraph.CT_P` (`w:p`) element."""

    @pytest.mark.parametrize(
        ("p_cxml", "expected_value"),
        [
            ("w:p", True),
            ("w:p/w:pPr", True),
            ("w:p/w:pPr/w:pStyle{w:val=Heading1}", True),
            ("w:p/w:r", False),
            ('w:p/w:r/w:t"a"', False),
            ('w:p/w:hyperlink{r:id=rId1}/w:r/w:t"a"', False),
            ('w:p/w:ins{w:id=1,w:author=x}/w:r/w:t"a"', False),
            ('w:p/w:del{w:id=1,w:author=x}/w:r/w:delText"a"', False),
            ('w:p/w:sdt/w:sdtContent/w:r/w:t"a"', False),
            ("w:p/(w:bookmarkStart{w:id=0,w:name=x},w:bookmarkEnd{w:id=0})", False),
            ("w:p/w:commentRangeStart{w:id=0}", False),
            # -- paragraph properties that carry meaning make the paragraph non-empty --
            ("w:p/w:pPr/w:jc{w:val=center}", True),
            ("w:p/w:pPr/w:numPr/(w:ilvl{w:val=0},w:numId{w:val=1})", False),
            ("w:p/w:pPr/w:sectPr", False),
            ("w:p/w:pPr/w:pPrChange{w:id=1,w:author=x}/w:pPr", False),
            ("w:p/w:pPr/w:rPr/w:ins{w:id=1,w:author=x}", False),
            ("w:p/w:pPr/w:rPr/w:del{w:id=1,w:author=x}", False),
            ("w:p/w:pPr/w:rPr/w:b", True),
            ("w:p/w:pPr/w:pageBreakBefore", False),
            ("w:p/w:pPr/w:rPr/w:rPrChange{w:id=1,w:author=x}/w:rPr", False),
            # -- known limitation: numbering inherited from a style is not resolved --
            ("w:p/w:pPr/w:pStyle{w:val=ListNumber}", True),
        ],
    )
    def it_knows_whether_it_is_empty(self, p_cxml: str, expected_value: bool):
        p = cast(CT_P, element(p_cxml))

        assert p.is_empty is expected_value
