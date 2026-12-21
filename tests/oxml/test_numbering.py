# pyright: reportPrivateUsage=false

"""Unit-test suite for `docx.oxml.numbering` module."""

from __future__ import annotations

from typing import cast

import pytest

from docx.oxml.numbering import CT_Numbering

from ..unitutil.cxml import element


class DescribeCT_Numbering:
    """Unit-test suite for `docx.oxml.numbering.CT_Numbering`."""

    @pytest.mark.parametrize(
        ("cxml", "expected_value"),
        [
            ("w:numbering", 1),
            ("w:numbering/w:num{w:numId=2}", 1),
            ("w:numbering/(w:num{w:numId=1},w:num{w:numId=2})", 3),
            ("w:numbering/(w:num{w:numId=3},w:num{w:numId=1})", 2),
            ("w:numbering/(w:num{w:numId=1},w:num{w:numId=2147483647})", 2),
        ],
    )
    def it_finds_the_first_unused_positive_numId(self, cxml: str, expected_value: int):
        numbering = cast(CT_Numbering, element(cxml))
        assert numbering._next_numId == expected_value
