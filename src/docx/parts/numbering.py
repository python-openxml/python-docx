"""|NumberingPart| and closely related objects."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ..opc.constants import CONTENT_TYPE as CT
from ..opc.packuri import PackURI
from ..opc.part import XmlPart
from ..oxml import parse_xml
from ..oxml.ns import nsdecls
from ..shared import lazyproperty

if TYPE_CHECKING:
    from ..opc.package import OpcPackage


class NumberingPart(XmlPart):
    """Proxy for the numbering.xml part containing numbering definitions for a document
    or glossary."""

    @classmethod
    def new(cls, package: OpcPackage) -> NumberingPart:
        """Newly created numbering part, containing only the root ``<w:numbering>`` element."""
        partname = PackURI("/word/numbering.xml")
        if any(part.partname == partname for part in package.iter_parts()):
            partname = package.next_partname("/word/numbering%d.xml")
        element = parse_xml(f"<w:numbering {nsdecls('w')}/>")
        return cls(partname, CT.WML_NUMBERING, element, package)

    @lazyproperty
    def numbering_definitions(self) -> _NumberingDefinitions:
        """The |_NumberingDefinitions| instance containing the numbering definitions
        (<w:num> element proxies) for this numbering part."""
        return _NumberingDefinitions(self._element)


class _NumberingDefinitions:
    """Collection of |_NumberingDefinition| instances corresponding to the ``<w:num>``
    elements in a numbering part."""

    def __init__(self, numbering_elm):
        super(_NumberingDefinitions, self).__init__()
        self._numbering = numbering_elm

    def __len__(self):
        return len(self._numbering.num_lst)
