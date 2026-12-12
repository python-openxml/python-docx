# pyright: reportPrivateUsage=false

"""Custom element classes related to paragraphs (CT_P)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Callable, Iterator, List, cast

from docx.oxml.ns import qn
from docx.oxml.parser import OxmlElement
from docx.oxml.xmlchemy import BaseOxmlElement, ZeroOrMore, ZeroOrOne

if TYPE_CHECKING:
    from docx.enum.text import WD_PARAGRAPH_ALIGNMENT
    from docx.oxml.section import CT_SectPr
    from docx.oxml.text.hyperlink import CT_Hyperlink
    from docx.oxml.text.pagebreak import CT_LastRenderedPageBreak
    from docx.oxml.text.parfmt import CT_PPr
    from docx.oxml.text.run import CT_R


# -- content Word's Final view of tracked changes does not show --
_HIDDEN_CONTENT_TAGS = frozenset(
    qn(f"w:{name}") for name in ("del", "moveFrom", "moveFromRangeStart", "moveFromRangeEnd")
)
# -- elements that can hold both shown and hidden content --
_CONTAINER_TAGS = frozenset(qn(f"w:{name}") for name in ("ins", "moveTo", "hyperlink"))
# -- elements that can appear between two paragraphs without separating them --
_RANGE_MARKER_TAGS = frozenset(
    qn(f"w:{name}")
    for name in (
        "bookmarkStart",
        "bookmarkEnd",
        "commentRangeStart",
        "commentRangeEnd",
        "moveFromRangeStart",
        "moveFromRangeEnd",
        "moveToRangeStart",
        "moveToRangeEnd",
        "permStart",
        "permEnd",
        "proofErr",
    )
)


def _remove_visible_content(element: BaseOxmlElement, keep: tuple[str, ...] = ()) -> bool:
    """Remove the children of `element` that Word shows in its Final view.

    Hidden content (tracked deletions and moved-away content) is kept, and so is any
    insertion, move destination or hyperlink that still holds some once its visible
    content is gone. Returns True when anything hidden remains in `element`.
    """
    hidden = False
    for child in list(element):
        if child.tag in keep:
            continue
        keeps_hidden = child.tag in _HIDDEN_CONTENT_TAGS or (
            child.tag in _CONTAINER_TAGS and _remove_visible_content(cast(BaseOxmlElement, child))
        )
        if keeps_hidden:
            hidden = True
        else:
            element.remove(child)
    return hidden


class CT_P(BaseOxmlElement):
    """`<w:p>` element, containing the properties and text for a paragraph."""

    add_r: Callable[[], CT_R]
    get_or_add_pPr: Callable[[], CT_PPr]
    hyperlink_lst: List[CT_Hyperlink]
    r_lst: List[CT_R]

    pPr: CT_PPr | None = ZeroOrOne("w:pPr")  # pyright: ignore[reportAssignmentType]
    hyperlink = ZeroOrMore("w:hyperlink")
    r = ZeroOrMore("w:r")

    def add_p_before(self) -> CT_P:
        """Return a new `<w:p>` element inserted directly prior to this one."""
        new_p = cast(CT_P, OxmlElement("w:p"))
        self.addprevious(new_p)
        return new_p

    @property
    def alignment(self) -> WD_PARAGRAPH_ALIGNMENT | None:
        """The value of the `<w:jc>` grandchild element or |None| if not present."""
        pPr = self.pPr
        if pPr is None:
            return None
        return pPr.jc_val

    @alignment.setter
    def alignment(self, value: WD_PARAGRAPH_ALIGNMENT):
        pPr = self.get_or_add_pPr()
        pPr.jc_val = value

    def clear_content(self):
        """Remove all child elements, except the `<w:pPr>` element if present."""
        for child in self.xpath("./*[not(self::w:pPr)]"):
            self.remove(child)

    def clear_visible_content(self):
        """Remove the content Word shows in its Final view, keeping hidden revisions.

        Deleted and moved-away content (`w:del` and `w:moveFrom`, with their move-range
        markers) is kept, as is `w:pPr`, so a deleted or moved paragraph mark remains in
        place. Such content can also sit inside an insertion, a move destination or a
        hyperlink: the container is then kept with only that content in it. Everything
        else is removed.
        """
        _remove_visible_content(self, keep=(qn("w:pPr"),))

    @property
    def has_tracked_changes(self) -> bool:
        """True when this paragraph holds a pending insertion, deletion or move.

        That includes such a change inside a hyperlink or another revision, and a tracked
        change to this paragraph's mark. Formatting changes don't count.
        """
        return bool(self.xpath(".//w:ins | .//w:del | .//w:moveFrom | .//w:moveTo"))

    @property
    def inner_content_elements(self) -> List[CT_R | CT_Hyperlink]:
        """Run and hyperlink children of the `w:p` element, in document order."""
        return self.xpath("./w:r | ./w:hyperlink")

    @property
    def is_joined_to_next(self) -> bool:
        """True when Word's Final view joins this paragraph to the paragraph after it.

        That is the case when this paragraph's mark is a tracked deletion or move-away and
        the next block content is a paragraph. Range markers such as `w:bookmarkEnd` between
        the two don't separate them. A removed mark before a table or at the end of the
        story joins nothing.
        """
        # -- runs for every paragraph of a story, so avoid the cost of an XPath query --
        pPr = self.pPr
        rPr = None if pPr is None else pPr.find(qn("w:rPr"))
        if rPr is None:
            return False
        if rPr.find(qn("w:del")) is None and rPr.find(qn("w:moveFrom")) is None:
            return False
        return isinstance(next(self._iter_block_siblings(), None), CT_P)

    @property
    def joined_p_lst(self) -> List[CT_P]:
        """The `w:p` elements Word's Final view shows as one paragraph with this one.

        In document order: each paragraph directly before this one that is joined to the
        next, this paragraph, then each paragraph after it for as long as the one before
        is joined to the next. The last of them is the one whose mark Word keeps. The list
        is worked out from the XML each time, so it follows later edits, like a paragraph
        added after a last paragraph whose mark was deleted.
        """
        p_lst: List[CT_P] = [self]
        for sibling in self._iter_block_siblings(preceding=True):
            if not isinstance(sibling, CT_P) or not sibling.is_joined_to_next:
                break
            p_lst.insert(0, sibling)
        p = self
        while p.is_joined_to_next:
            p = cast(CT_P, next(p._iter_block_siblings()))
            p_lst.append(p)
        return p_lst

    @property
    def visible_content_elements(self) -> List[CT_R | CT_Hyperlink]:
        """Runs and hyperlinks shown in Word's Final view, in document order.

        Includes runs and hyperlinks in tracked insertions (`w:ins`) and at the
        destination of a move (`w:moveTo`). Content in tracked deletions (`w:del`) or at
        the source of a move (`w:moveFrom`) is left out.
        """
        return self.xpath(
            "./w:r | ./w:hyperlink"
            " | ./w:ins/w:r | ./w:ins/w:hyperlink"
            " | ./w:moveTo/w:r | ./w:moveTo/w:hyperlink"
        )

    @property
    def visible_r_lst(self) -> List[CT_R]:
        """Runs shown in Word's Final view, not counting runs inside hyperlinks."""
        return self.xpath("./w:r | ./w:ins/w:r | ./w:moveTo/w:r")

    @property
    def lastRenderedPageBreaks(self) -> List[CT_LastRenderedPageBreak]:
        """All `w:lastRenderedPageBreak` descendants of this paragraph.

        Rendered page-breaks commonly occur in a run but can also occur in a run inside
        a hyperlink. This returns both.
        """
        return self.xpath(
            "./w:r/w:lastRenderedPageBreak | ./w:hyperlink/w:r/w:lastRenderedPageBreak"
            " | ./w:ins/w:r/w:lastRenderedPageBreak"
            " | ./w:moveTo/w:r/w:lastRenderedPageBreak"
            " | ./w:hyperlink/w:ins/w:r/w:lastRenderedPageBreak"
            " | ./w:hyperlink/w:moveTo/w:r/w:lastRenderedPageBreak"
        )

    def set_sectPr(self, sectPr: CT_SectPr):
        """Unconditionally replace or add `sectPr` as grandchild in correct sequence."""
        pPr = self.get_or_add_pPr()
        pPr._remove_sectPr()
        pPr._insert_sectPr(sectPr)

    @property
    def style(self) -> str | None:
        """String contained in `w:val` attribute of `./w:pPr/w:pStyle` grandchild.

        |None| if not present.
        """
        pPr = self.pPr
        if pPr is None:
            return None
        return pPr.style

    @style.setter
    def style(self, style: str | None):
        pPr = self.get_or_add_pPr()
        pPr.style = style

    @property
    def text(self):  # pyright: ignore[reportIncompatibleMethodOverride]
        """The textual content of this paragraph.

        Inner-content child elements like `w:r` and `w:hyperlink` are translated to
        their text equivalent. Only content shown in Word's Final view is included, so
        inserted text is included and deleted text is not.
        """
        return "".join(e.text for e in self.visible_content_elements)

    def _iter_block_siblings(self, preceding: bool = False) -> Iterator[BaseOxmlElement]:
        """Generate the sibling block content after this paragraph, or before it.

        Range markers such as `w:bookmarkEnd` can appear between paragraphs and are skipped.
        """
        for sibling in self.itersiblings(preceding=preceding):
            if sibling.tag not in _RANGE_MARKER_TAGS:
                yield cast(BaseOxmlElement, sibling)

    def _insert_pPr(self, pPr: CT_PPr) -> CT_PPr:
        self.insert(0, pPr)
        return pPr
