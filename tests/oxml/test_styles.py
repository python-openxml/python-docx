"""Test suite for the docx.oxml.styles module."""

from __future__ import annotations

from typing import cast

import pytest

from docx.enum.style import WD_STYLE_TYPE
from docx.oxml.styles import CT_Style, CT_Styles

from ..unitutil.cxml import element, xml


class DescribeCT_Style:
    """Unit-test suite for the CT_Style (<w:style>) element."""

    @pytest.mark.parametrize(
        ("style_cxml", "expected_value"),
        [
            ("w:style", []),
            ("w:style/w:name{w:val=Foo}", []),
            ("w:style/w:basedOn{w:val=Base}", ["Base"]),
            ("w:style/w:next{w:val=Next}", ["Next"]),
            ("w:style/w:link{w:val=Linked}", ["Linked"]),
            (
                "w:style/(w:name{w:val=Foo},w:basedOn{w:val=Base},w:next{w:val=Next}"
                ",w:link{w:val=Linked},w:qFormat)",
                ["Base", "Next", "Linked"],
            ),
        ],
    )
    def it_knows_the_ids_of_the_styles_it_depends_on(
        self, style_cxml: str, expected_value: list[str]
    ):
        style = cast(CT_Style, element(style_cxml))
        assert style.depends_on_ids == expected_value


class DescribeCT_Styles:
    def it_can_add_a_style_of_type(self, add_fixture):
        styles, name, style_type, builtin, expected_xml = add_fixture
        style = styles.add_style_of_type(name, style_type, builtin)
        assert styles.xml == expected_xml
        assert style is styles[-1]

    @pytest.mark.parametrize(
        ("styles_cxml", "expected_value"),
        [
            ("w:styles", set()),
            ("w:styles/w:style{w:type=paragraph,w:styleId=Foo}", set()),
            ("w:styles/w:style{w:type=paragraph,w:styleId=Normal,w:default=1}", {"Normal"}),
            (
                "w:styles/(w:style{w:type=paragraph,w:styleId=Normal,w:default=1}"
                ",w:style{w:type=character,w:styleId=Font,w:default=1}"
                ",w:style{w:type=table,w:styleId=Tbl,w:default=1}"
                ",w:style{w:type=numbering,w:styleId=NoList,w:default=1}"
                ",w:style{w:type=paragraph,w:styleId=Other})",
                {"Normal", "Font", "Tbl", "NoList"},
            ),
            # -- the last default in document order is the one that counts --
            (
                "w:styles/(w:style{w:type=paragraph,w:styleId=First,w:default=1}"
                ",w:style{w:type=paragraph,w:styleId=Last,w:default=1})",
                {"Last"},
            ),
        ],
    )
    def it_knows_the_ids_of_the_default_style_of_each_type(
        self, styles_cxml: str, expected_value: set[str]
    ):
        styles = cast(CT_Styles, element(styles_cxml))
        assert styles.default_style_ids == expected_value

    @pytest.mark.parametrize(
        ("style_ids", "expected_value"),
        [
            ([], set()),
            (["Plain"], {"Plain"}),
            (["Child"], {"Child", "Base", "Root"}),
            (["Base"], {"Base", "Root"}),
            (["Heading"], {"Heading", "After", "HeadingChar", "Root"}),
            # -- styles that link to each other don't cause endless recursion --
            (["HeadingChar"], {"HeadingChar", "Heading", "After", "Root"}),
            # -- an id naming no style is kept but has nothing to follow --
            (["Missing", "Orphan"], {"Missing", "Orphan", "Gone"}),
        ],
    )
    def it_can_add_the_styles_a_set_of_styles_depends_on(
        self, style_ids: list[str], expected_value: set[str]
    ):
        styles = cast(
            CT_Styles,
            element(
                "w:styles/(w:style{w:styleId=Root}"
                ",w:style{w:styleId=Base}/w:basedOn{w:val=Root}"
                ",w:style{w:styleId=Child}/w:basedOn{w:val=Base}"
                ",w:style{w:styleId=Plain}"
                ",w:style{w:styleId=After}"
                ",w:style{w:styleId=Heading}/(w:basedOn{w:val=Root},w:next{w:val=After}"
                ",w:link{w:val=HeadingChar})"
                ",w:style{w:styleId=HeadingChar}/w:link{w:val=Heading}"
                ",w:style{w:styleId=Orphan}/w:basedOn{w:val=Gone})"
            ),
        )
        assert styles.with_dependencies(style_ids) == expected_value

    # fixtures -------------------------------------------------------

    @pytest.fixture(
        params=[
            (
                "w:styles",
                "Foo Bar",
                WD_STYLE_TYPE.LIST,
                False,
                "w:styles/w:style{w:type=numbering,w:customStyle=1,w:styleId=FooBar"
                "}/w:name{w:val=Foo Bar}",
            ),
            (
                "w:styles",
                "heading 1",
                WD_STYLE_TYPE.PARAGRAPH,
                True,
                "w:styles/w:style{w:type=paragraph,w:styleId=Heading1}/w:name{w:val=heading 1}",
            ),
        ]
    )
    def add_fixture(self, request):
        styles_cxml, name, style_type, builtin, expected_cxml = request.param
        styles = element(styles_cxml)
        expected_xml = xml(expected_cxml)
        return styles, name, style_type, builtin, expected_xml
